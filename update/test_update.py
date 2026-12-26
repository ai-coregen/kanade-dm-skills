"""Offline tests. All settings, installed folders and releases are synthetic."""
import hashlib
import json
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile, ZipInfo

import update as u


def zip_bytes(files):
    buf = BytesIO()
    with ZipFile(buf, "w") as z:
        for name, data in files.items():
            z.writestr(name, data)
    return buf.getvalue()


def release(group, v, extra=None):
    outer = {"使い方.md": "test"}
    if group == "alerts":
        outer["START_HERE.md"] = "test"
    for name in u.GROUPS[group][1]:
        files = {f"{name}/{path}": "test" for path in (u.REPLY if group == "reply" else u.MUSE)}
        marker = f"# test v{v}" if group == "reply" else f"版：{v}／test"
        files[name + "/SKILL.md"] = f"---\nname: {name}\n---\n{marker}\n"
        if v not in ("0.23.5", "1.6", "1.3"):
            files[name + "/update.py"] = "test"
        files.update(extra or {})
        outer[f"{name}_v{v}.zip"] = zip_bytes(files)
    return zip_bytes(outer)


class UpdateTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "skills"
        self.root.mkdir()
        fake = patch.object(u, "fetch", side_effect=AssertionError("unexpected request"))
        fake.start()
        self.addCleanup(fake.stop)

    def seed(self, group, v):
        for name, files in u.parse(group, release(group, v))[1].items():
            setting = "knowledge/settings.local.md" if group == "reply" else "config.json"
            for path, data in {**files, setting: b"local"}.items():
                p = self.root / name / path
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(data)

    def snapshot(self):
        return {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

    def test_upgrade(self):
        for group, old, new in [("reply", "0.23.5", "0.23.6"), ("alerts", "1.6", "1.7"),
                                ("suzuki", "1.3", "1.4")]:
            self.seed(group, old)
            before = self.snapshot()
            with patch.object(u, "latest", return_value=release(group, new)):
                self.assertEqual(u.install(self.root, group), (new, "available"))
                self.assertEqual(before, self.snapshot())
                self.assertEqual(u.install(self.root, group, True), (new, "updated"))
                self.assertEqual(u.install(self.root, group, True), (new, "current"))
            for path, data in before.items():
                if data == b"local":
                    self.assertEqual((self.root / path).read_bytes(), data)
            with patch.object(u, "latest", return_value=release(group, old)):
                with self.assertRaises(u.UpdateError):
                    u.install(self.root, group, True)
        backups = list(self.root.parent.glob("kanade-backup-*"))
        self.assertEqual(len(backups), 3)
        for backup in backups:
            self.assertEqual((backup / ".gitignore").read_text(), "*\n")

    def test_rollback(self):
        self.seed("alerts", "1.6")
        before = self.snapshot()
        with patch.object(u, "latest", return_value=release("alerts", "1.7")), \
                patch.object(u, "matches", side_effect=[False, False, False, True, False]):
            with self.assertRaises(u.UpdateError):
                u.install(self.root, "alerts", True)
        self.assertEqual(before, self.snapshot())

    def test_digest(self):
        data = release("reply", "0.23.6")
        asset = {"name": "dm-reply.zip"}
        for digest in (None, "bad", "sha256:" + hashlib.sha256(data).hexdigest()):
            asset["digest"] = digest
            meta = {"tag_name": "skills-" + "a" * 40, "draft": False,
                    "prerelease": False, "assets": [asset]}
            with patch.object(u, "fetch", side_effect=[json.dumps(meta), data]):
                if digest and digest.startswith("sha256:"):
                    self.assertEqual(u.latest("reply"), data)
                else:
                    with self.assertRaises(u.UpdateError):
                        u.latest("reply")

    def test_reject(self):
        link = ZipInfo("link")
        link.external_attr = 0o120777 << 16
        for extra in ({"../bad": "test"}, {link: "test"}, {"kanade-dm-reply/SKILL.md": "bad"}):
            with self.assertRaises(u.UpdateError):
                u.parse("reply", release("reply", "0.23.6", extra))
        with patch.object(u, "latest", return_value=release("reply", "0.23.6")):
            with self.assertRaises(u.UpdateError):
                u.install(self.root, "reply", True)
            self.seed("reply", "0.23.5")
            try:
                (self.root / "kanade-dm-reply/link").symlink_to("SKILL.md")
            except OSError:
                self.skipTest("Creating symlinks requires permission on Windows")
            with self.assertRaises(u.UpdateError):
                u.install(self.root, "reply", True)


if __name__ == "__main__":
    unittest.main()
