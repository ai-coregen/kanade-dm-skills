"""Build the hand-over ZIPs from this repository into dist/.

Usage: python tools/build_zip.py
Reads version numbers from VERSIONS.json. Never includes settings.local.md.
"""
import datetime
import json
import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")
SKIP_FILES = {"settings.local.md"}
SKIP_DIRS = {"__pycache__"}


def zip_skill(name, dest):
    src = os.path.join(ROOT, name)
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        if name == "kanade-dm-reply":
            # Only ship the shared files. Local settings and backups stay on the device.
            for rel in ("README.md", "SKILL.md", "knowledge/examples.md",
                        "knowledge/rules.md", "knowledge/settings.local.example.md",
                        "knowledge/settings.md", "knowledge/sheet.md", "knowledge/types.md"):
                path = os.path.join(src, rel)
                if os.path.islink(path) or os.path.realpath(path) != os.path.abspath(path):
                    raise ValueError(f"Unexpected link in {name}/{rel}")
                z.write(path, f"{name}/{rel}")
            return dest
        for d, dirs, files in os.walk(src):
            dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS)
            for f in sorted(files):
                if f in SKIP_FILES:
                    continue
                p = os.path.join(d, f)
                z.write(p, os.path.relpath(p, ROOT).replace(os.sep, "/"))
    return dest


def main():
    with open(os.path.join(ROOT, "VERSIONS.json"), encoding="utf-8") as fh:
        v = json.load(fh)
    os.makedirs(DIST, exist_ok=True)
    inner = os.path.join(DIST, "_inner")
    os.makedirs(inner, exist_ok=True)
    day = datetime.date.today().isoformat()

    reply = zip_skill("kanade-dm-reply", os.path.join(inner, "kanade-dm-reply_v%s.zip" % v["kanade-dm-reply"]))
    alerts = [
        zip_skill(n, os.path.join(inner, "%s_v%s.zip" % (n, v["kanade-alert"])))
        for n in ("kanade-alert-daily", "kanade-alert-quote7", "kanade-alert-monthly")
    ]
    suzuki = zip_skill("kanade-suzuki-daily", os.path.join(inner, "kanade-suzuki-daily_v%s.zip" % v["kanade-suzuki-daily"]))

    outs = []
    p = os.path.join(DIST, "%s_DM担当者用_DM返信スキル_v%s.zip" % (day, v["kanade-dm-reply"]))
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(reply, os.path.basename(reply))
        z.write(os.path.join(ROOT, "kanade-dm-reply", "README.md"), "使い方.md")
    outs.append(p)

    p = os.path.join(DIST, "%s_Muse用_通知スキル3つ_v%s.zip" % (day, v["kanade-alert"]))
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(os.path.join(ROOT, "kanade-alert-START_HERE.md"), "START_HERE.md")
        for a in alerts:
            z.write(a, os.path.basename(a))
        z.write(os.path.join(ROOT, "kanade-alert-README.md"), "使い方.md")
    outs.append(p)

    p = os.path.join(DIST, "%s_鈴木さんのMuse用_確認待ちと転記スキル_v%s.zip" % (day, v["kanade-suzuki-daily"]))
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(suzuki, os.path.basename(suzuki))
        z.write(os.path.join(ROOT, "kanade-suzuki-README.md"), "使い方.md")
    outs.append(p)

    for o in outs:
        print("[OK]", os.path.basename(o), zipfile.ZipFile(o).namelist())


if __name__ == "__main__":
    main()
