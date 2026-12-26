"""Check shared DM instructions and exercise negative cases without editing files."""
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
DM = "kanade-dm-reply"
ALERT = "kanade-alert"
OWNER = "kanade-suzuki-daily"
ALERTS = [f"{ALERT}-{name}" for name in ("daily", "quote7", "monthly")]
ENTRY = f"{DM}/SKILL.md"
TYPES = f"{DM}/knowledge/types.md"
ROUTING = "顧客カードの C 列に番号あり（2を含む）、または G 国が色付きなら鈴木さん担当。"


def check(docs, versions):
    errors = []

    def require(path, *phrases):
        for phrase in phrases:
            if phrase not in docs[path]:
                errors.append(f"{path}: 必須の記述がありません «{phrase}»")

    for name in [DM, OWNER, *ALERTS]:
        version = versions[ALERT if name in ALERTS else name]
        skill = f"{name}/SKILL.md"
        sheet = f"{name}/{'knowledge' if name == DM else 'references'}/sheet.md"
        require(sheet, ROUTING, "担当確認", "担当履歴との矛盾", "前回担当が対応する", "前回担当が不明")
        if name not in ALERTS:
            require(skill, ROUTING, "担当確認")
        else:
            require(skill, "references/sheet.md")
        row = f"`{name}/`"
        if not any(row in line and line.endswith(f"| v{version} |")
                   for line in docs["README.md"].splitlines()):
            errors.append(f"README.md: {name} の版は v{version} のはずです")
        marker = rf"^# .* v{re.escape(version)}$" if name == DM else rf"^版：{re.escape(version)}／"
        if not re.search(marker, docs[skill], re.M):
            errors.append(f"{skill}: VERSIONS.json と版が異なります")
    if not docs[f"{DM}/README.md"].splitlines()[0].endswith(f" v{versions[DM]}"):
        errors.append(f"{DM}/README.md: 版が一致しません")

    # These assertions are independent of policy/sync.py. A synchronized
    # regression must still fail even when every generated copy agrees.
    for path in (ENTRY, TYPES, f"{DM}/knowledge/rules.md", f"{ALERT}-quote7/SKILL.md"):
        require(path, "価格表を実際に送ってから72時間以上", "実送付日時や履歴が不明なら判定保留",
                "7日後の初回（F-1）は保留", "14日後の2回目（F-2）は廃止済み。",
                "作成せず、過去の記録をそのまま残す。")
    for path in (ENTRY, TYPES, f"{ALERT}-monthly/SKILL.md"):
        require(path, "①〜③のみ", "国名が不明なら①か②に限る",
                "④は候補・下書き・送信に使わない", "過去の④は記録と集計に残す。")
    order = (r"^1\. \*\*店側が未返信のDM\*\*.*\n"
             r"2\. \*\*価格表の追いかけ（F-6）\*\*.*実際に送ってから72時間以上.*\n"
             r"3\. \*\*休眠DM（F-5）\*\*.*①〜③")
    if not re.search(order, docs[ENTRY], re.M):
        errors.append(f"{ENTRY}: 未返信 → F-6（実送付から72時間）→ F-5 の順を確認")

    # Inspect operative instructions only. Retain historical counts and late replies.
    for path, text in docs.items():
        if path.endswith("README.md"):
            continue
        for number, line in enumerate(text.splitlines(), 1):
            for clause in line.replace("`", "").split("。"):
                if re.search(r"過去に送った|過去の④|記録用|旧版では|集計する", clause):
                    continue
                if re.search(r"印の列[ 、は]*読まない|読まない・書かない|"
                             r"(?:背景色|色付き|色)(?:の相手|のお客様)?(?:だけ|のみ)(?:で判断|で判定|.{0,10}鈴木)|"
                             r"suzuki_customers.{0,30}(?:使う|利用する|代用する|参照する)", clause):
                    errors.append(f"{path}:{number}: 番号を無視する旧手順が併記されています")
                if re.search(r"C ?列.{0,18}(?:読まない|自動判定に使わない)|"
                             r"C ?列.{0,12}[「『]?2[」』]?(?:はこちら|は常連でこちら|だけは例外)", clause):
                    errors.append(f"{path}:{number}: 顧客カードの番号を無視する旧指示を確認")
                if re.search(r"①[〜～]④|④興味のある商品|2回追いかけて|"
                             r"(?:F-2|④)[^。]{0,40}(?:送る|送信する|選ぶ|使う|作成する|使用する|再開|推奨)", clause):
                    errors.append(f"{path}:{number}: 廃止した追いかけや休眠④の使用指示を確認")
    return errors


def main():
    paths = ["README.md", ENTRY, f"{DM}/README.md"]
    paths += [f"{DM}/knowledge/{name}.md" for name in ("sheet", "types", "rules", "examples")]
    paths += [f"{name}/{file}" for name in [OWNER, *ALERTS] for file in ("SKILL.md", "references/sheet.md")]
    docs = {p: (ROOT / p).read_text(encoding="utf-8") for p in paths}
    versions = json.loads((ROOT / "VERSIONS.json").read_text(encoding="utf-8"))
    errors = check(docs, versions)
    if errors:
        raise SystemExit("\n".join(errors))

    history = "過去の④は記録と集計に残す。旧版では F-2 を使う。"
    if check({**docs, ENTRY: docs[ENTRY] + "\n" + history}, versions):
        raise SystemExit("履歴の参照を現行の使用指示と誤認しました")
    mutations = [
        (f"{ALERT}-monthly/SKILL.md", None, "顧客カードの C 列は読まない。"),
        (f"{OWNER}/SKILL.md", None, "顧客カードの国が色付きの相手だけが鈴木さん担当。"),
        (f"{OWNER}/SKILL.md", None, "色が読めないときは suzuki_customers を使う。"),
        (f"{OWNER}/references/sheet.md", None, "人が付ける印の列。読まない・書かない"),
        (f"{OWNER}/SKILL.md", None, "国の色だけで判断する。"),
        (f"{OWNER}/SKILL.md", ROUTING, "国の色だけで判断する。"),
        (f"{ALERT}-daily/references/sheet.md", "2を含む", "2を除く"),
        (ENTRY, "1. **店側が未返信", "3. **店側が未返信"),
        (TYPES, "72時間", "48時間"),
        (ENTRY, None, "休眠④を送る。"),
        (f"{ALERT}-quote7/SKILL.md", None, "F-2 を使う。"),
        ("README.md", f"v{versions[DM]} |", "v0.0 |"),
    ]
    for path, before, after in mutations:
        changed = docs[path].replace(before, after) if before else docs[path] + "\n" + after
        if not check({**docs, path: changed}, versions):
            raise SystemExit(f"{path}: 負例を検出できませんでした ({after})")
    print(f"PASS: 共通の担当判定・送信条件・版番号、負例 {len(mutations)} 件")


if __name__ == "__main__":
    main()
