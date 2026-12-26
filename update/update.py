"""Update an existing Kanade installation from a verified GitHub Release."""
import argparse
import hashlib
import json
import re
import shutil
import stat
import tempfile
from io import BytesIO
from pathlib import Path
from urllib.request import Request, urlopen
from zipfile import ZipFile

REPO = "ai-coregen/kanade-dm-skills"
GROUPS = {
    "reply": ("dm-reply.zip", ("kanade-dm-reply",)),
    "alerts": ("alerts.zip", ("kanade-alert-daily", "kanade-alert-quote7", "kanade-alert-monthly")),
    "suzuki": ("suzuki-daily.zip", ("kanade-suzuki-daily",)),
}
REPLY = {"README.md", "SKILL.md", "knowledge/examples.md", "knowledge/rules.md",
         "knowledge/settings.local.example.md", "knowledge/settings.md",
         "knowledge/sheet.md", "knowledge/types.md"}
MUSE = {"SKILL.md", "config.json", "references/sheet.md"}
LIMIT = 8 * 1024 * 1024
VERSION = r"[0-9]+(?:\.[0-9]+){1,3}"


class UpdateError(ValueError):
    """A message safe to show without the installation path."""


def require(ok, reason):
    if not ok:
        raise UpdateError(reason)


def fetch(url):
    with urlopen(Request(url, headers={"User-Agent": "kanade-updater"}), timeout=30) as response:
        data = response.read(LIMIT + 1)
        require(len(data) <= LIMIT, "サイズ超過")
        return data


def latest(group):
    info = json.loads(fetch(f"https://api.github.com/repos/{REPO}/releases/latest"))
    tag = info["tag_name"]
    require(not info["draft"] and not info["prerelease"] and
            re.fullmatch(r"skills-[0-9a-f]{40}(?:-\d+-\d+)?", tag), "正式版を確認できません")
    asset = GROUPS[group][0]
    matches = [a for a in info["assets"] if a["name"] == asset]
    require(len(matches) == 1, "配布物を特定できません")
    data = fetch(f"https://github.com/{REPO}/releases/download/{tag}/{asset}")
    require(matches[0].get("digest") == "sha256:" + hashlib.sha256(data).hexdigest(),
            "配布物のSHA-256が未確認です")
    return data


def unpack(data):
    with ZipFile(BytesIO(data)) as z:
        items = z.infolist()
        require(len(items) <= 12 and sum(i.file_size for i in items) <= LIMIT, "ZIPサイズ超過")
        result = {}
        for item in items:
            name = item.filename
            require(name == item.orig_filename and name not in result and
                    stat.S_IFMT(item.external_attr >> 16) in (0, stat.S_IFREG), "ZIP項目不正")
            result[name] = z.read(item)
        return result


def version(name, data):
    text = data.decode("utf-8-sig").replace("\r\n", "\n")
    require(text.startswith(f"---\nname: {name}\n"), "スキル名が一致しません")
    pattern = rf"^# .* v({VERSION})$" if name == "kanade-dm-reply" else rf"^版：({VERSION})／"
    versions = re.findall(pattern, text, re.M)
    require(len(versions) == 1, "スキルの版を特定できません")
    return versions[0]


def parts(version_string):
    return tuple(map(int, version_string.split(".")))


def parse(group, data):
    outer = unpack(data)
    package = {}
    versions = set()
    for name in GROUPS[group][1]:
        keys = [key for key in outer if re.fullmatch(rf"{name}_v{VERSION}\.zip", key)]
        require(len(keys) == 1, "内側のZIPが不正です")
        inner = unpack(outer.pop(keys[0]))
        v = version(name, inner[name + "/SKILL.md"])
        files = REPLY if group == "reply" else MUSE
        legacy = {"reply": "0.23.5", "alerts": "1.6", "suzuki": "1.3"}[group]
        require(parts(v) >= parts(legacy), "配布版が古すぎます")
        if v != legacy:
            files = files | {"update.py"}
            require(inner.get(name + "/update.py"), "更新プログラムの同梱が必要です")
        require(set(inner) == {f"{name}/{f}" for f in files}, "配布ファイルの構成が違います")
        require(keys[0] == f"{name}_v{v}.zip", "ZIP名と内部の版が違います")
        versions.add(v)
        package[name] = {f: inner[f"{name}/{f}"] for f in files if f != "config.json"}
    require(len(versions) == 1 and set(outer) == ({"使い方.md", "START_HERE.md"}
            if group == "alerts" else {"使い方.md"}), "配布内容が一致しません")
    return versions.pop(), package


def inspect_tree(root):
    require(root.is_dir() and root.resolve() == root, "既存の実フォルダを指定してください")
    for entry in root.iterdir():
        mode = entry.lstat()
        require(not entry.is_symlink() and not getattr(mode, "st_file_attributes", 0) & 1024,
                "リンクを含むため保留します")
        if stat.S_ISDIR(mode.st_mode):
            inspect_tree(entry)
        else:
            require(stat.S_ISREG(mode.st_mode) and mode.st_nlink == 1, "特殊ファイルを含みます")


def matches(root, files):
    return all((root / f).is_file() and (root / f).read_bytes() == data for f, data in files.items())


def install(base, group, apply=False):
    base = base.expanduser().absolute()
    require(base.is_dir() and base != base.parent and base.resolve() == base,
            "スキル検索先の実フォルダを指定してください")
    require(not (base / ".git").exists() and not (base / "VERSIONS.json").exists(),
            "リポジトリではなく実際の導入先を指定してください")
    if not apply:
        return run(base, group, False)
    lock = base.parent / ".kanade-update.lock"
    lock.mkdir(mode=0o700)
    try:
        return run(base, group, True)
    finally:
        lock.rmdir()


def run(base, group, apply):
    target, package = parse(group, latest(group))
    setting = "knowledge/settings.local.md" if group == "reply" else "config.json"
    changed = []
    for name, files in package.items():
        live = base / name
        inspect_tree(live)
        require((live / setting).is_file(), "設定がないため初回導入手順を確認してください")
        old = version(name, (live / "SKILL.md").read_bytes())
        require(parts(old) <= parts(target),
                "導入版が配布版より新しいため保留します")
        if not matches(live, files):
            changed.append(name)
    if not changed or not apply:
        return target, "available" if changed else "current"

    # Staging and backups are siblings of the search directory, never in it.
    moved = []
    try:
        backup = Path(tempfile.mkdtemp(prefix="kanade-backup-", dir=base.parent))
        # Project-local skills may be inside a Git worktree. Ignore the entire
        # backup, including temporary staged copies, before copying settings.
        (backup / ".gitignore").write_text("*\n", encoding="ascii")
        for name in changed:
            stage = backup / ("new-" + name)
            shutil.copytree(base / name, stage)
            for key, value in package[name].items():
                (stage / key).parent.mkdir(exist_ok=True, parents=True)
                (stage / key).write_bytes(value)
        for name in changed:
            live = base / name
            live.rename(backup / name)
            moved.append(name)
            (backup / ("new-" + name)).rename(live)
            require(matches(live, package[name]) and
                    (live / setting).read_bytes() == (backup / name / setting).read_bytes(),
                    "更新後の照合に失敗しました")
    except BaseException:
        for name in reversed(moved):
            live = base / name
            if live.exists():
                live.rename(backup / ("failed-" + name))
            (backup / name).rename(live)
        raise
    print("旧版の控え（端末内のみ）", backup.name)
    return target, "updated"


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--skills-dir", required=True, type=Path)
    cli.add_argument("--group", required=True, choices=GROUPS)
    cli.add_argument("--apply", action="store_true")
    args = cli.parse_args()
    try:
        v, status = install(args.skills_dir, args.group, args.apply)
    except Exception as exc:
        # Never print local paths, config contents or network responses.
        reason = str(exc) if isinstance(exc, UpdateError) else type(exc).__name__
        cli.exit(1, f"更新保留（{reason}）。端末で旧版と控えを確認してください。\n")
    print(f"KANADE group={args.group} version={v} status={status}")
