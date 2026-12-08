# kanade-dm-skills — Play First のDM対応スキルの正本

Play First（Instagram tcg_shop_kanade／Facebookページ Tcgshop-kanade）のDM対応で使うスキルの、ただ1つの正本。**ここの main に入っているものだけが正式な版。** 各自のパソコンやMuseの中で直しただけのものは、下書きとして扱う。

## 入っているもの

| フォルダ・ファイル | 何をするか | 使う人 | 今の版 |
|---|---|---|---|
| `kanade-dm-reply/` | 届いたDMに返信案を作り、送ったあとDM対応表に記録する | DM担当者（Claude Code） | v0.18 |
| `kanade-alert-daily/` `kanade-alert-quote7/` `kanade-alert-monthly/` | 未返信・見積の追いかけ・休眠のお客様を知らせる | DM担当者のMuse | v1.5 |
| `kanade-suzuki-daily/` | 鈴木さんの確認待ちを知らせ、鈴木さんの対応を表に書く | 鈴木さんのMuse | v1.2 |
| `kanade-alert-README.md` `kanade-alert-START_HERE.md` `kanade-suzuki-README.md` | Museに入れるときの使い方 | 入れる人 | — |
| `tools/build_zip.py` | Museなどに渡すZIPを作る | マージする人 | — |
| `docs/instagram-export-import.md` `tools/find_deleted_accounts.py` | InstagramのDM履歴（書き出し）をDM対応表に取り込む手順と、削除・停止されたアカウントを洗い出す道具 | 取り込む人 | — |

版の番号は `VERSIONS.json`、変更の記録は `CHANGELOG.md`。

## 役割

- **マージする人（mainに入れる人）：塚脇だけ**
- **直したい人：** 自分の枝（ブランチ）で直して、プルリクエストを出す。mainには直接入れない

## 直したいとき（Claude Codeに頼む言い方）

1. 最新を取り込む：「kanade-dm-skills を最新にして」
2. 直す：「DM返信スキルの○○を、△△に直して」
3. 出す：「この変更をプルリクエストにして。説明欄は用意された形に沿って書いて」
4. グループには、プルリクエストのリンクと一言だけ流す

決まり：

- プルリクエストは1件1テーマ（別のテーマは別に出す）
- マージされるまでは正式な版ではない。**Museに入れるのは、マージ済みの版だけ**
- 急ぎの文面は、先にグループで決めて使い、反映はあとからでよい

## 最新版を使うとき

- **Claude Codeで使う人：** 「kanade-dm-skills を最新にして、DM返信スキルを入れ直して」と頼む。使う人の名前（`settings.local.md`）は自分のパソコンに残る
- **Museに入れるとき：** Driveに置いたZIPを渡す。設定（`config.json`）と定期実行は今のまま残すよう伝える

## マージする人の手順

1. プルリクエストの中身を読む（説明欄・変更・試した結果）
2. 問題なければマージする
3. `VERSIONS.json` の番号を上げ、`CHANGELOG.md` と、そのスキルの使い方の「版」に1行足す
4. `python tools/build_zip.py` でZIPを作る（`dist/` にできる）
5. ZIPをDriveのフォルダに置き、古い版を片づける
6. グループに「v○○を正本にしました。変更はこの○点」と流す

## 入れてはいけないもの

- お客様の名前、会社名、住所、電話、メール
- DMの本文や書き出しデータ（`dm.json` など）
- 価格表の数字そのもの（スキルは、使うたびに価格表を読む）
- パスワード、鍵、連携の合言葉
- 自分の名前の設定（`settings.local.md`）

`kanade-dm-reply/knowledge/examples.md` には、店の過去の返信が、相手の情報を伏せた形で入っている（口調の手本）。足すときは、同じように伏せる。

## 設定の置き場所

| 設定 | 置き場所 | 共有するか |
|---|---|---|
| DM対応表のURL、価格表のURL、鈴木さんに確認が取れた決まり | `kanade-dm-reply/knowledge/settings.md` | する |
| 使う人の名前（堤・高江） | `kanade-dm-reply/knowledge/settings.local.md` | しない（自分のパソコンだけ） |
| Museの知らせ先・時刻 | 各スキルの `config.json` | ここには空のひな形を置く。知らせ先はMuseの中で設定する |
