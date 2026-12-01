"""Export Language/KEM_localization.st to the per-language runtime .conf files.

Does what Workbench String Editor's export does: one StringTableRuntime file per
language listed in addon.gproj, holding every Id that has a text in that language.
Run from the addon folder: python Tools/export_string_table.py [--check]
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "Language" / "KEM_localization.st"
LANGUAGES = ["cs_cz", "de_de", "en_us", "es_es", "fr_fr", "it_it", "ja_jp",
             "ko_kr", "pl_pl", "pt_br", "ru_ru", "uk_ua", "zh_cn"]


def read_items(text):
    items = []
    for block in re.findall(r'CustomStringTableItem "\{[0-9A-F]{16}\}" \{(.*?)\n  \}', text, re.S):
        item_id = re.search(r'^\s*Id "([^"]+)"', block, re.M).group(1)
        targets = dict(re.findall(r'^\s*Target_(\w+) "((?:[^"\\]|\\.)*)"', block, re.M))
        items.append((item_id, targets))
    return items


def runtime(items, language):
    rows = [(item_id, targets[language]) for item_id, targets in items if language in targets]
    ids = "".join(f'  "{item_id}"\n' for item_id, _ in rows)
    texts = "".join(f'  "{text}"\n' for _, text in rows)
    return f"StringTableRuntime {{\n Ids {{\n{ids} }}\n Texts {{\n{texts} }}\n}}\n"


def main():
    items = read_items(SOURCE.read_text(encoding="utf-8"))
    check = "--check" in sys.argv
    stale = []
    for language in LANGUAGES:
        path = ROOT / "Language" / f"KEM_localization.{language}.conf"
        content = runtime(items, language).replace("\n", "\r\n")
        if check:
            if not path.exists() or path.read_bytes().decode("utf-8") != content:
                stale.append(path.name)
        else:
            path.write_bytes(content.encode("utf-8"))
    if stale:
        print("Out of date, run Tools/export_string_table.py:", ", ".join(stale))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
