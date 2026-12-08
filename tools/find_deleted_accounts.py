"""Instagramの書き出しから、アカウントが削除・停止された相手を洗い出す。

使い方:
  python tools/find_deleted_accounts.py 書き出し.zip
  python tools/find_deleted_accounts.py 書き出し.zip --cards 顧客カード.csv --out 結果.csv

- 書き出し.zip：Instagramの「情報をダウンロード」で受け取ったZIP（HTML形式・JSON形式のどちらでもよい）。
  展開したフォルダを渡してもよい。
- 顧客カード.csv：DM対応表の「顧客カード」タブを、ファイル→ダウンロード→CSV で保存したもの。
  1行目の見出しで列を探すので、列の位置がずれていても動く。

削除・停止されたアカウントの会話は、書き出しの中でフォルダ名が
`instagramyuza_番号`（日本語の書き出し）か `instagramuser_番号`（英語の書き出し）になる。
番号（スレッドの番号）はアカウントが消えても変わらないので、顧客カードの「スレッドID」の
番号と突き合わせれば、どの相手が消えたかが分かる。

画面には件数だけを出す。お客様の名前は --out のCSVにだけ書く（CSVはリポジトリに入れない）。
書き込みはしない（DM対応表には触れない）。
"""
import argparse
import csv
import os
import re
import sys
import zipfile

DELETED_PREFIXES = ("instagramyuza", "instagramuser")
# フォルダ名は `ユーザー名_番号`。ユーザー名が記号・絵文字だけの相手は `番号` だけになる
THREAD_RE = re.compile(r"messages/inbox/(?:([^/]*)_)?(\d{6,})/")


def thread_folders(src):
    """書き出しの inbox にある会話フォルダを {番号: フォルダの名前部分} で返す。"""
    if os.path.isdir(src):
        names = []
        for d, _dirs, files in os.walk(src):
            for f in files:
                names.append(os.path.join(d, f).replace(os.sep, "/"))
    else:
        with zipfile.ZipFile(src) as z:
            names = z.namelist()
    found = {}
    for n in names:
        m = THREAD_RE.search(n)
        if m:
            found[m.group(2)] = m.group(1) or ""
    return found


def is_deleted(prefix):
    return prefix.lower().startswith(DELETED_PREFIXES)


def find_col(header, name):
    for i, h in enumerate(header):
        if h.strip() == name:
            return i
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("export", help="Instagramの書き出しZIP、または展開したフォルダ")
    ap.add_argument("--cards", help="顧客カードタブのCSV")
    ap.add_argument("--out", help="結果を書くCSV（--cards のときだけ）")
    a = ap.parse_args()

    folders = thread_folders(a.export)
    deleted = {k for k, v in folders.items() if is_deleted(v)}
    print(f"書き出しの会話：{len(folders)}件（うち削除・停止：{len(deleted)}件）")

    if not a.cards:
        return 0

    with open(a.cards, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    header = rows[0]
    c_pf = find_col(header, "プラットフォーム")
    c_name = find_col(header, "相手の名前（表示名）")
    c_tid = find_col(header, "スレッドID")
    if None in (c_pf, c_name, c_tid):
        print("顧客カードの見出しに「プラットフォーム」「相手の名前（表示名）」「スレッドID」が見つかりません", file=sys.stderr)
        return 1

    result = []
    counts = {"削除・停止": 0, "ユーザー名が変わった": 0, "あり": 0, "書き出しに無い": 0, "スレッドIDなし": 0}
    for i, r in enumerate(rows[1:], start=2):
        if len(r) <= max(c_pf, c_name, c_tid) or r[c_pf].strip() != "Instagram":
            continue
        tid = r[c_tid].strip()
        # 1人の相手にスレッドが2つ以上あると、スペース区切りで並んでいる。1つずつ見る
        ids = [re.fullmatch(r"(?:(.*)_)?(\d{6,})", x) for x in tid.split()]
        ids = [m for m in ids if m]
        if not ids:
            counts["スレッドIDなし"] += 1
            continue
        states = []
        for m in ids:
            num, name = m.group(2), m.group(1) or ""
            if num in deleted:
                states.append("削除・停止")
            elif num in folders:
                states.append("ユーザー名が変わった" if folders[num] != name else "あり")
            else:
                states.append("書き出しに無い")
        # どれか1つでも残っていれば「あり」側。全部が削除・停止なら「削除・停止」
        for state in ("あり", "ユーザー名が変わった", "削除・停止", "書き出しに無い"):
            if state in states:
                break
        num = ids[states.index(state)].group(2)
        counts[state] += 1
        if state in ("削除・停止", "ユーザー名が変わった"):
            result.append([i, r[c_name], tid, state, "" if state == "削除・停止" else folders[num]])

    for k, v in counts.items():
        print(f"顧客カード（Instagram）{k}：{v}件")

    if a.out:
        with open(a.out, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(["顧客カードの行", "相手の名前（表示名）", "スレッドID", "判定", "今のユーザー名"])
            w.writerows(result)
        print(f"一覧：{a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
