import re
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "Scripts"
SETTINGS = SCRIPTS / "Game" / "KEM_Settings.c"
HANDLER = SCRIPTS / "Game" / "KEM_CharacterCommandHandler.c"
TUNING = {
    "PICKUP_TIMEOUT_S": r"float PICKUP_TIMEOUT_S = \d+(\.\d+)?",
    "COMBAT_RELOAD_ENABLED": r"bool COMBAT_RELOAD_ENABLED = (true|false)",
    "COMBAT_RELOAD_ACTION": r'string COMBAT_RELOAD_ACTION = "KEM_\w+"',
    "COMBAT_RELOAD_CONTEXT": r'string COMBAT_RELOAD_CONTEXT = "KEM_\w+"',
}
INPUT_CONF = ROOT / "Configs" / "System" / "chimeraInputCommon.conf"
MENU_CONF = ROOT / "Configs" / "System" / "keyBindingMenu.conf"


def setting(name):
    return re.search(rf'static const string {name} = "(\w+)";', SETTINGS.read_text()).group(1)


def addon_files():
    for path in ROOT.rglob("*"):
        if path.is_file() and path.relative_to(ROOT).parts[0] != ".git":
            yield path


class KeepEmptyMagsContractTests(unittest.TestCase):
    def test_depends_only_on_base_game(self):
        project = (ROOT / "addon.gproj").read_text()
        block = re.search(r"Dependencies \{(.*?)\}", project, re.S).group(1)
        self.assertEqual(re.findall(r'"(\w+)"', block), ["58D0FB3206B6F859"])

    def test_no_vanilla_copies_inside_addon(self):
        # Workbench packs the whole addon folder on publish, so vanilla copies must live outside it.
        self.assertFalse((ROOT / "_vanilla_ref").exists())
        duplicates = [str(p.relative_to(ROOT)) for p in addon_files() if "_DUPE" in p.name]
        self.assertEqual(duplicates, [])

    def test_tuning_values_are_defined_once_in_settings(self):
        settings = SETTINGS.read_text()
        for name, declaration in TUNING.items():
            self.assertRegex(settings, rf"static const {declaration};")
        for path in SCRIPTS.rglob("*.c"):
            if path == SETTINGS:
                continue
            text = path.read_text()
            for name in TUNING:
                self.assertNotRegex(text, rf"\b{name}\s*=", f"{name} redefined in {path.name}")
        for path in SCRIPTS.rglob("*.c"):
            self.assertNotIn('"KEM_CombatReload"', "" if path == SETTINGS else path.read_text(),
                             f"use KEM_Settings.COMBAT_RELOAD_ACTION in {path.name}")

    def test_reload_override_always_runs_the_vanilla_reload(self):
        # Spike finding: skipping HandleWeaponReloadingDefault blocks every reload and detach.
        text = HANDLER.read_text()
        body = re.search(r"override bool HandleWeaponReloading\(.*?\n\t\}", text, re.S).group(0)
        returns = re.findall(r"return ([^;]+);", body)
        self.assertTrue(returns)
        for value in returns:
            self.assertTrue(value.startswith("HandleWeaponReloadingDefault("), value)
        self.assertNotIn("SetReloadWeapon", text)

    def test_input_override_adds_named_entries_only(self):
        # A plain string list in an override would replace vanilla's list, so only named
        # Action and ActionContext entries may appear.
        text = INPUT_CONF.read_text()
        action = setting("COMBAT_RELOAD_ACTION")
        context = setting("COMBAT_RELOAD_CONTEXT")
        self.assertEqual(re.findall(r"^\s*Action (\w+) \{", text, re.M), [action])
        self.assertEqual(re.findall(r"^\s*ActionContext (\w+) \{", text, re.M), [context])
        refs = re.search(rf"ActionContext {context} \{{.*?ActionRefs \{{(.*?)\}}", text, re.S).group(1)
        self.assertEqual(re.findall(r'"(\w+)"', refs), [action])
        ids = re.findall(r'"\{([0-9A-F]{16})\}"', text)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertIn('Input "keyboard:KC_R"', text)
        self.assertIn('Input "gamepad0:x"', text)
        self.assertEqual(text.count("Filter InputFilterDoubleClick"), 2)

    def test_controls_menu_lists_the_combat_reload_in_its_own_category(self):
        # Reusing a vanilla category ID adds a second, nameless category instead of merging into it.
        text = MENU_CONF.read_text()
        categories = re.findall(r'SCR_KeyBindingCategory "\{([0-9A-F]{16})\}" \{\s*m_sName "(\w+)"', text)
        self.assertEqual(len(categories), 1)
        self.assertNotEqual(categories[0][0], "6B02FB1C73CB4D61")
        self.assertEqual(re.findall(r'm_sActionName "(\w+)"', text), [setting("COMBAT_RELOAD_ACTION")])

    def test_drop_notification_is_declared_and_configured(self):
        notifications = ROOT / "Configs" / "Notifications" / "Notifications.conf"
        enum = re.search(r"modded enum ENotification\s*\{(.*?)\}", (SCRIPTS / "Game" / "KEM_Notifications.c").read_text(), re.S).group(1)
        values = re.findall(r"\b(KEM_\w+)\b", enum)
        self.assertEqual(values, ["KEM_MAGAZINE_DROPPED_EMPTY", "KEM_MAGAZINE_DROPPED_PARTIAL", "KEM_MAGAZINE_DROPPED_FULL"])
        conf = notifications.read_text()
        self.assertEqual(re.findall(r"m_NotificationKey (\w+)", conf), values)
        self.assertEqual(conf.count("SCR_NotificationInventoryItemName"), 3)
        for name in re.findall(r'^\s*Name "([^"]*)"', conf, re.M):
            self.assertTrue(name.startswith("#KEM-"), name)
        self.assertIn('Name "{7134157CA6B1FA8E}Configs/Notifications/Notifications.conf"',
                      Path(str(notifications) + ".meta").read_text())
        handler = HANDLER.read_text()
        for value in values:
            self.assertIn(f"ENotification.{value}", handler)

    def test_player_facing_text_is_translated_into_every_language(self):
        sys.path.insert(0, str(ROOT / "Tools"))
        import export_string_table as export
        items = dict(export.read_items(export.SOURCE.read_text(encoding="utf-8")))
        used = set()
        for conf in (ROOT / "Configs").rglob("*.conf"):
            text = conf.read_text(encoding="utf-8")
            used.update(re.findall(r'"#(KEM-\w+)"', text))
            self.assertNotRegex(text, re.compile(r'(m_sDisplayName|^\s*Name) "[^#{]', re.M), f"untranslated text in {conf.name}")
        self.assertTrue(used)
        self.assertEqual(used, set(items))
        for item_id, targets in items.items():
            self.assertEqual(sorted(targets), sorted(export.LANGUAGES), item_id)
            for language, text in targets.items():
                self.assertTrue(text.strip(), f"{item_id} {language}")
                if "Notification" in item_id:
                    self.assertEqual(text.count("%1"), 1, f"{item_id} {language}")
        stale = subprocess.run([sys.executable, str(ROOT / "Tools" / "export_string_table.py"), "--check"],
                               capture_output=True, text=True)
        self.assertEqual(stale.returncode, 0, stale.stdout)
        gproj = (ROOT / "addon.gproj").read_text(encoding="utf-8")
        for path in [export.SOURCE] + [ROOT / "Language" / f"KEM_localization.{l}.conf" for l in export.LANGUAGES]:
            meta_name = re.search(r'Name "(\{[0-9A-F]{16}\}[^"]+)"', Path(str(path) + ".meta").read_text()).group(1)
            self.assertIn(f'"{meta_name}"', gproj)

    def test_scripts_use_kem_prefix(self):
        for path in SCRIPTS.rglob("*.c"):
            self.assertTrue(path.name.startswith("KEM_"), path.name)
            for name in re.findall(r"^\s*class (\w+)", path.read_text(), re.M):
                self.assertTrue(name.startswith("KEM_"), f"{name} in {path.name}")


if __name__ == "__main__":
    unittest.main()
