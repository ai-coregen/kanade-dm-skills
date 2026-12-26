"""Build three distribution packages from an explicit list of shared files."""
import datetime
import json
import re
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
REPLY = "kanade-dm-reply"
ALERTS = ("kanade-alert-daily", "kanade-alert-quote7", "kanade-alert-monthly")
SUZUKI = "kanade-suzuki-daily"
REPLY_FILES = ("README.md", "SKILL.md", "knowledge/examples.md", "knowledge/rules.md",
               "knowledge/settings.local.example.md", "knowledge/settings.md",
               "knowledge/sheet.md", "knowledge/types.md")
MUSE_FILES = ("SKILL.md", "config.json", "references/sheet.md")
# Public templates must remain unconfigured, including nested accounts.
EMPTY = {"sheet_url": "", "notify_to": "", "suzuki_customers": []}


def shared(root, name):
    path = root / name
    if path.resolve() != path or not path.is_file():
        raise ValueError(f"Missing file or link: {name}")
    data = path.read_bytes()
    text = data.decode("utf-8")
    if name == "update/update.py":
        # The only external locations needed by the distributed updater.
        text = text.replace("https://api.github.com/repos/{REPO}/releases/latest", "")
        text = text.replace("https://github.com/{REPO}/releases/download/{tag}/{asset}", "")
    if re.search(r"https?://|[\w.+-]+@[\w.-]+\.\w+|-----BEGIN .*PRIVATE KEY", text, re.I):
        raise ValueError(f"Review link or private data in {name}")
    if path.name == "config.json":
        config = json.loads(text)
        for obj in [config, *config["accounts"]]:
            if any(key in obj and obj[key] != blank for key, blank in EMPTY.items()):
                raise ValueError(f"Configured template: {name}")
    if path.name == "settings.local.example.md":
        values = [section.split("\n", 1)[1].strip() for section in text.split("\n## ")[1:]]
        if values != ["未設定", "未設定", "手動"] + ["未設定"] * 5:
            raise ValueError("Expected blank personal settings example")
    return data


def archive(entries):
    stream = BytesIO()
    with ZipFile(stream, "w", ZIP_DEFLATED) as z:
        for name, data in entries.items():
            z.writestr(name, data)
    with ZipFile(stream) as z:
        if z.namelist() != list(entries) or any(z.read(k) != v for k, v in entries.items()):
            raise ValueError("Package verification failed")
    return stream.getvalue()


def build(root=ROOT):
    versions = json.loads((root / "VERSIONS.json").read_text(encoding="utf-8"))
    dist = root / "dist"
    day = datetime.date.today().isoformat()
    updater = shared(root, "update/update.py")
    outputs = {}
    for key, skills, title, asset, guide in (
        (REPLY, [REPLY], "DM担当者用_DM返信スキル", "dm-reply", REPLY + "/README.md"),
        ("kanade-alert", ALERTS, "Muse用_通知スキル3つ", "alerts", "kanade-alert-README.md"),
        (SUZUKI, [SUZUKI], "鈴木さんのMuse用_確認待ちと転記スキル", "suzuki-daily", "kanade-suzuki-README.md"),
    ):
        version = versions[key]
        if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)+", version):
            raise ValueError(f"Invalid version for {key}")
        entries = {"使い方.md": shared(root, guide)}
        if skills == ALERTS:
            entries["START_HERE.md"] = shared(root, "kanade-alert-START_HERE.md")
        for skill in skills:
            files = REPLY_FILES if skill == REPLY else MUSE_FILES
            names = [f"{skill}/{rel}" for rel in files]
            filename = f"{skill}_v{version}.zip"
            payload = {name: shared(root, name) for name in names}
            payload[f"{skill}/update.py"] = updater
            entries[filename] = archive(payload)
            outputs[dist / "_inner" / filename] = entries[filename]
        package = archive(entries)
        outputs[dist / f"{day}_{title}_v{version}.zip"] = package
        outputs[dist / "release" / f"{asset}.zip"] = package
    for path in outputs:
        if path.resolve() != path:
            raise ValueError(f"Output link: {path}")
    for path, data in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    print("Verified 5 skills and 3 release ZIPs")


if __name__ == "__main__":
    build()
