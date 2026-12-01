import re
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
}


def addon_files():
    for path in ROOT.rglob("*"):
        relative = path.relative_to(ROOT).parts
        if path.is_file() and relative[0] not in (".git", "_vanilla_ref"):
            yield path


class KeepEmptyMagsContractTests(unittest.TestCase):
    def test_depends_only_on_base_game(self):
        project = (ROOT / "addon.gproj").read_text()
        block = re.search(r"Dependencies \{(.*?)\}", project, re.S).group(1)
        self.assertEqual(re.findall(r'"(\w+)"', block), ["58D0FB3206B6F859"])

    def test_no_workbench_duplicates_inside_addon(self):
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

    def test_scripts_use_kem_prefix(self):
        for path in SCRIPTS.rglob("*.c"):
            self.assertTrue(path.name.startswith("KEM_"), path.name)
            for name in re.findall(r"^\s*class (\w+)", path.read_text(), re.M):
                self.assertTrue(name.startswith("KEM_"), f"{name} in {path.name}")


if __name__ == "__main__":
    unittest.main()
