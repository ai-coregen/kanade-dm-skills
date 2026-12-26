"""Render portable shared decisions in place. --check never writes files."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
# Explicit destinations prevent missing markers from silently removing a rule.
TARGETS = {
    "kanade-dm-reply/SKILL.md": "owner returning quote follow dormant",
    "kanade-dm-reply/README.md": "owner returning quote follow dormant",
    "kanade-dm-reply/knowledge/sheet.md": "owner returning",
    "kanade-dm-reply/knowledge/rules.md": "quote follow",
    "kanade-dm-reply/knowledge/types.md": "quote follow dormant returning",
    "kanade-suzuki-daily/SKILL.md": "owner",
    "kanade-suzuki-daily/references/sheet.md": "owner returning",
    "kanade-suzuki-README.md": "owner",
    "kanade-alert-README.md": "owner",
    "kanade-alert-START_HERE.md": "owner",
    "kanade-alert-quote7/SKILL.md": "quote follow",
    "kanade-alert-monthly/SKILL.md": "dormant",
    **{f"kanade-alert-{name}/references/sheet.md": "owner returning"
       for name in ("daily", "monthly", "quote7")},
}
for entry in ("dm-reply", "suzuki-daily", "alert-daily", "alert-monthly", "alert-quote7"):
    path = f"kanade-{entry}/SKILL.md"
    TARGETS[path] = (TARGETS.get(path, "") + " update verify").strip()
BLOCK = re.compile(r"<!-- policy:([a-z]+) -->(?:(?!<!--)[^\n])*?<!-- /policy -->")


def render(text, keys, rules):
    found = BLOCK.findall(text)
    if (Counter(found) != Counter(keys.split()) or text.count("<!-- policy:") != len(found)
            or text.count("<!-- /policy") != len(found)):
        raise ValueError(f"共通ルールの印が不足・重複・破損しています。必要な印は {keys}")
    return BLOCK.sub(lambda m: f"<!-- policy:{m[1]} -->{rules[m[1]]}<!-- /policy -->", text)


def sync(root, check):
    rules = json.loads((root / "policy/rules.json").read_text(encoding="utf-8"))
    if set(rules) != set(" ".join(TARGETS.values()).split()) or not all(
        isinstance(v, str) and v.strip() and len(v.splitlines()) == 1
        and "\n" not in v and "\r" not in v and "<!--" not in v for v in rules.values()
    ):
        raise ValueError("rules.json の項目と各項目の空行・改行・コメントを確認してください")
    changes = {}
    for name, keys in TARGETS.items():
        path = root / name
        if path.resolve() != path:
            raise ValueError(f"{name} はリンクです")
        source = path.read_text(encoding="utf-8")
        try:
            result = render(source, keys, rules)
        except ValueError as error:
            raise ValueError(f"{name}: {error}") from error
        if source != result:
            changes[path] = result
    if changes and check:
        raise SystemExit("python3 policy/sync.py で再生成してください\n" +
                         "\n".join(str(p.relative_to(root)) for p in changes))
    for path, result in changes.items():
        path.write_text(result, encoding="utf-8")
    print(f"PASS: 共通判断 {len(rules)} 項目、照合 {len(TARGETS)} ファイル、更新 {len(changes)} ファイル")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    sync(ROOT, parser.parse_args().check)
