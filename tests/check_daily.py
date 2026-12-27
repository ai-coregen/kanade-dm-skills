"""Offline checks against the packaged instructions, not a simulation of Muse."""
import json
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
version = json.loads((ROOT / "VERSIONS.json").read_text())["kanade-alert"]
with ZipFile(ROOT / "dist/release/alerts.zip") as outer:
    assert outer.testzip() is None
    with ZipFile(BytesIO(outer.read(f"kanade-alert-daily_v{version}.zip"))) as inner:
        assert inner.testzip() is None
        skill = inner.read("kanade-alert-daily/SKILL.md").decode()
    for name in ("使い方.md", "START_HERE.md"):
        guide = outer.read(name).decode()
        for term in ("DM点検", "72時間", "今日の休眠DM"):
            assert term in guide, (name, term)

sections = skill.split("## ")
for heading, terms in [
    ("どちら", ("コメントを省き", "コメントも点検")),
    ("1. ", ("手動も日次も節1〜3", "実務担当＝DM記録D列", "節3は未確定", "受信時刻", "既読", "社内照会", "実返信", "見積の残り", "12時間")),
    ("2. ", ("実送付のA＋72時間", "追送", "担当外", "除外一覧", "判定保留", "個別見積", "候補通知のみ")),
    ("3. ", ("当日00:00", "F-5①", "F-5②", "F-5③", "④は停止", "初回の型", "30−n", "40−n", "返信あり人数÷n", "見積実送付")),
    ("4. ", ("comment_days", "DMで続きを話す")),
    ("5. ", ("表外は未確認", "未取得を0件と扱わない", "見積依頼・実送付")),
]:
    block, = [part for part in sections if part.startswith(heading)]
    for term in terms:
        assert term in block, (heading, term)
daily, = [part for part in sections if part.startswith("3. ")]
for number, purpose in zip("①②③④", ("挨拶", "取引状況", "現地市況", "商品提案")):
    assert f"「{number}」「F-5{number}」＝{purpose}" in daily, number
for term in (
    'H「案内（休眠）」', "Dの送信者が節1の実務担当と一致", "Fの本文", "初回案内の実送信",
    "D「相手」は受信", "送信に数えない", "通常返信は含めない", "送信者別",
    "媒体＋ID", "初回の型にだけ計上", "別枠で警告", "日付のみ", "スレッドIDなし",
    "同分で送受の順序不明なら返信を保留", "本文との不一致", "別件は除き",
    "前日以前の送信", "当日送信の分母・分子に含めない", "元の送信日と観測時刻",
):
    assert term in daily, term
print(f"PASS daily v{version} packaged guides and instructions")
