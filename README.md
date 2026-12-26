# kanade-dm-skills — Play First のDM対応スキルの正本

Play First（Instagram tcg_shop_kanade／Facebookページ Tcgshop-kanade）のDM対応で使うスキルの、ただ1つの正本。**ここの main に入っているものだけが正式な版。** 各自のパソコンやMuseの中で直しただけのものは、下書きとして扱う。

## 入っているもの

| フォルダ・ファイル | 何をするか | 使う人 | 今の版 |
|---|---|---|---|
| `kanade-dm-reply/` | 届いたDMに返信案を作り、送ったあとDM対応表に記録する | DM担当者（Claude Code） | v0.23.6 |
| `kanade-alert-daily/` `kanade-alert-quote7/` `kanade-alert-monthly/` | 未返信・見積の状況・休眠の参考一覧を知らせる | DM担当者のMuse | v1.7 |
| `kanade-suzuki-daily/` | 鈴木さんの確認待ちを知らせ、鈴木さんの対応を表に書く | 鈴木さんのMuse | v1.4 |
| `kanade-alert-README.md` `kanade-alert-START_HERE.md` `kanade-suzuki-README.md` | Museに入れるときの使い方 | 入れる人 | — |
| `tools/build_zip.py` | Museなどに渡すZIPを作る | マージする人 | — |
| `docs/instagram-export-import.md` `tools/find_deleted_accounts.py` | InstagramのDM履歴（書き出し）をDM対応表に取り込む手順と、削除・停止されたアカウントを洗い出す道具 | 取り込む人 | — |

版の番号は `VERSIONS.json`、変更の記録は `CHANGELOG.md`。

## 役割

- **マージする人** は、マージ権限を持つメンバーです。下の「マージする人の手順」に沿ってプルリクエストを確認します。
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

既に新版の更新ツールを入れている人は、使っているアプリで自分の担当分だけを指定してください。

| 対象 | アプリに伝える一言 |
|---|---|
| DM返信 | DM返信スキルを最新版に更新して。個人設定は引き継いで。 |
| 通知3本 | DM通知スキル3本を最新版に更新して。設定と定期実行はそのままにして。 |
| 転記 | 鈴木さんの転記スキルを最新版に更新して。設定と定期実行はそのままにして。 |

初回や旧版からの切り替えは、下の役割別ZIPから導入します。Pythonやファイル操作を使えない環境では、ZIPで更新します。[更新と復元の手順](update/README.md)も確認してください。外部への報告は自動送信しません。更新結果は本人が確認し、必要な場合は `KANADE` で始まる1行だけを管理者に伝えます。公開のIssueやPRには書きません。

### 配布用ZIP

[最新版と対象コミットを確認](https://github.com/ai-coregen/kanade-dm-skills/releases/latest)。公開前は前回の版が表示されます。初回の公開まではリンクは使えません。

- [DM返信](https://github.com/ai-coregen/kanade-dm-skills/releases/latest/download/dm-reply.zip)
- [担当者用の通知3本](https://github.com/ai-coregen/kanade-dm-skills/releases/latest/download/alerts.zip)
- [鈴木さん用の確認待ちと転記](https://github.com/ai-coregen/kanade-dm-skills/releases/latest/download/suzuki-daily.zip)

外側のZIPを開き、同梱の使い方を読んで、版番号の付いた内側のZIPを使います。端末の更新は本人が依頼した場合だけ行います。更新前に個人設定を端末内で控え、更新後に接続先・通知先・定期実行を確認してください。確認が済むまで本番処理を開始しません。

### v0.23への切り替え時の注意

- 通知は社内の確認用です。旧通知の見積追いかけや購入実績別の休眠案内は使わず、[返信スキルの手順](kanade-dm-reply/README.md)を優先してください。
- 通知用の `config.json` の `sheet_url` は空欄です。導入先だけで管理者が確認した接続先を設定します。更新時は既存の端末設定を保持し、空欄のまま実行しません。設定済みファイルはGitHubに戻さないでください。

## マージする人の手順

1. [共通判断](policy/README.md)は `policy/rules.json` を直し、`python3 policy/sync.py` で一括反映します。生成した変更もPRに含めます。更新ツール本体は `update/update.py` だけを直し、全スキルの版を上げます。変更するスキルの版をPR内で更新し、`VERSIONS.json`、この一覧、使い方、`CHANGELOG.md` をそろえる。
2. 差分の個人情報と運用ルールを人が確認し、Actions の `validate` 成功後にマージする。検査は指定したルールとファイル構成を確認するもので、自由記述の個人情報や全ての矛盾は検出できません。
3. mainでは再検査してから3つのZIPをまとめてGitHub Releasesに公開する。配布前に最新リリースのコミットとmainが一致することを確認する。失敗時はActionsのログを確認し、修正後に再実行する。端末やDriveのファイルは自動更新されません。

手元ではリポジトリのルートで `python3 policy/sync.py --check`、`python3 tests/check_rules.py`、`python3 tools/build_zip.py`、`python3 tools/test_zip.py`、`python3 update/test_update.py`、`python3 tests/check_packages.py` を順に実行します。配布用は `dist/release/` の3点だけです。以前の版はReleasesの履歴から取得できます。

## 入れてはいけないもの

- お客様の名前、会社名、住所、電話、メール
- DMの本文や書き出しデータ（`dm.json` など）
- 価格表の数字そのもの（スキルは、使うたびに価格表を読む）
- パスワード、鍵、連携の合言葉
- 自分の名前の設定（`settings.local.md`）

`kanade-dm-reply/knowledge/examples.md` には、架空の判断例が入っている。実際のDMや顧客情報は使わない。

## 設定の置き場所

| 設定 | 置き場所 | 共有するか |
|---|---|---|
| 共通の運用ルール | `kanade-dm-reply/knowledge/settings.md` | する |
| 本人の記録名・担当区分・記録方法・各表のURL | `kanade-dm-reply/knowledge/settings.local.md` | しない（自分のパソコンだけ） |
| Museの知らせ先・時刻 | 各スキルの `config.json` | ここには空のひな形を置く。知らせ先はMuseの中で設定する |
