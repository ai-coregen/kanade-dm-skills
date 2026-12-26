"""Test the deliverables and rejection of unsafe input using isolated copies."""
import json
import shutil
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from build_zip import ROOT, build


class PackageTest(unittest.TestCase):
    def test_contents(self):
        packages = {
            "dm-reply": ["kanade-dm-reply"],
            "alerts": ["kanade-alert-daily", "kanade-alert-monthly", "kanade-alert-quote7"],
            "suzuki-daily": ["kanade-suzuki-daily"],
        }
        versions = json.loads((ROOT / "VERSIONS.json").read_text())
        for asset, skills in packages.items():
            with ZipFile(ROOT / "dist/release" / (asset + ".zip")) as outer:
                expected = ["使い方.md"]
                if asset == "alerts":
                    expected.append("START_HERE.md")
                for skill in skills:
                    version = versions["kanade-alert" if asset == "alerts" else skill]
                    name = f"{skill}_v{version}.zip"
                    expected.append(name)
                    with ZipFile(BytesIO(outer.read(name))) as z:
                        self.assertEqual(len(z.namelist()), 9 if asset == "dm-reply" else 4)
                        for path in z.namelist():
                            self.assertTrue(path.startswith(skill + "/"))
                            self.assertNotIn("..", Path(path).parts)
                            self.assertNotIn("settings.local.md", path)
                            source = "update/update.py" if path == skill + "/update.py" else path
                            self.assertEqual(z.read(path), (ROOT / source).read_bytes())
                self.assertCountEqual(outer.namelist(), expected)

    def test_untrusted_files(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "dist") as tmp:
            root = Path(tmp)
            # Only stage the shared inputs. Never copy a user's local settings.
            from build_zip import REPLY_FILES, MUSE_FILES, REPLY, ALERTS, SUZUKI
            files = ["update/update.py", "VERSIONS.json", "kanade-alert-README.md", "kanade-alert-START_HERE.md",
                     "kanade-suzuki-README.md"]
            files.extend(f"{REPLY}/{name}" for name in REPLY_FILES)
            files.extend(f"{skill}/{name}" for skill in (*ALERTS, SUZUKI) for name in MUSE_FILES)
            for name in files:
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, root / name)
            (root / SUZUKI / "backup.txt").write_text("dummy")
            (root / REPLY / "knowledge/settings.local.md").write_text("dummy")
            build(root)
            for path in (root / "dist/_inner").glob("*.zip"):
                with ZipFile(path) as z:
                    self.assertFalse(any(n.endswith(("backup.txt", "settings.local.md")) for n in z.namelist()))
            config = root / SUZUKI / "config.json"
            original = config.read_text()
            for change in ({"sheet_url": "dummy"}, {"suzuki_customers": ["dummy"]},
                           {"accounts": [{"notify_to": "dummy"}]}):
                config.write_text(json.dumps({**json.loads(original), **change}))
                with self.assertRaises(ValueError):
                    build(root)
            config.write_text(original)
            guide = root / "kanade-suzuki-README.md"
            guide.write_text("https://example.invalid")
            with self.assertRaises(ValueError):
                build(root)
            guide.rename(root / "other.md")
            guide.symlink_to("other.md")
            with self.assertRaises(ValueError):
                build(root)


if __name__ == "__main__":
    unittest.main()
