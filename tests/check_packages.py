"""Exercise the actual built packages on isolated installations without networking."""
import runpy
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "update"))
import update


def check(group, asset, names):
    data = (ROOT / "dist/release" / asset).read_bytes()
    target, package = update.parse(group, data)
    with TemporaryDirectory(dir=ROOT / "dist") as tmp, patch.object(update, "latest", return_value=data):
        base = Path(tmp) / "skills"
        setting = "knowledge/settings.local.md" if group == "reply" else "config.json"
        for name in names:
            live = base / name
            (live / setting).parent.mkdir(parents=True)
            (live / setting).write_bytes(b'{"fixture": true}')
            (live / "SKILL.md").write_bytes(package[name]["SKILL.md"].replace(
                target.encode(), b"0.0", 1))
        if update.install(base, group) != (target, "available"):
            raise ValueError("Expected preview")
        if update.install(base, group, True) != (target, "updated"):
            raise ValueError("Missing update")
        if update.install(base, group, True) != (target, "current"):
            raise ValueError("Update not idempotent")
        for name in names:
            live = base / name
            if (live / setting).read_bytes() != b'{"fixture": true}':
                raise ValueError("Settings changed")
            if (live / "update.py").read_bytes() != (ROOT / "update/update.py").read_bytes():
                raise ValueError("Updater drift")
            if f"--group {group}" not in (live / "SKILL.md").read_text(encoding="utf-8"):
                raise ValueError("Missing update instructions")
        print("PASS", group, target)


if __name__ == "__main__":
    for key, (filename, folders) in update.GROUPS.items():
        check(key, filename, folders)
    runpy.run_path(str(ROOT / "tests/check_daily.py"))
