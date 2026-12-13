# 東京科学大学 TSUBAME 4.0 での Job Manager 利用ガイド

[English version](ISCT-TSUBAME.md)

東京科学大学（ISCT）のスーパーコンピュータ [TSUBAME 4.0](https://www.t4.cii.isct.ac.jp/) はジョブスケジューラとして **Altair Grid Engine (UGE / AGE 2023.1.1 / 8.8.1)**（`qsub` / `qstat` / `qdel`）を採用しています。Job Manager の標準 **SGE / UGE** スケジューラでそのまま利用できますが、TSUBAME 固有の資源指定および共有ログインノード・AI 利用ポリシーに合わせた設定が必要です。

> **確認状況（2026-12-13 現在）:** TSUBAME 4.0（`AGE 2023.1.1 (8.8.1)`）上で、無料のお試し実行ジョブ（`-g` なし、`#$ -l cpu_4=1`、`h_rt=0:02:00`、`echo hello`）による End-to-End 動作（`qsub` 投入・ジョブ ID 取得・`qstat -u "$USER"` ポーリング・`.moleditpy_rc` による `DONE` / `rc=0` 判定・`tail_log` でのログ取得）まで確認済みです。課金グループ指定（`-g <group>`）や大規模・GPU ジョブは未検証のため、本番投入前には **Script preview** タブで内容を確認してください。

## 1. SSH 設定

TSUBAME 4.0 公式「利用の手引き」に従い、`~/.ssh/config` に公開鍵認証の設定を行って `ssh tsubame` でパスワード入力なしに接続できる状態にしてください。

## 2. Host プロファイル設定

テンプレート [docs/examples/isct-tsubame.pmejhst](examples/isct-tsubame.pmejhst) を **Extensions → Job Manager → Job Monitor → Hosts... → Import...** から読み込むと、`TSUBAME group` の入力ダイアログ 1 回でホストと初期プリセットをまとめて登録できます。手動で設定する場合は以下を入力してください：

| 項目 | 推奨設定 | 補足 |
|---|---|---|
| Backend | **OpenSSH** | `~/.ssh/config` と SSH エージェントをそのまま利用 |
| Hostname | `tsubame` | `~/.ssh/config` に定義した `Host` エイリアス |
| Username | *（空欄）* | `~/.ssh/config` の設定を使用 |
| Scheduler | **SGE / UGE** | `qsub`、`qstat -u "$USER"`、`qdel`、`#$ -hold_jid` を使用 |
| Remote root | `~/work` または `/gs/bs/<グループ名>/<ユーザー名>/moleditpy_jobs` | ホームディレクトリは容量制限が小さいため、`~/work`（`/work/...` へのリンク）やグループディスク利用を推奨 |
| Load login profile | **ON** | 計算ノード上での `module` や環境初期化を有効化 |
| Submit options | `-g <TSUBAMEグループ名>` | 本番の課金実行で必須（`qsub -g <group> <script>`）。無料のお試し実行（`h_rt <= 0:03:00`）のみ空欄 |
| Sample load and memory in the Host Monitor | **OFF** | **重要:** 共有ログインノードへの定期的な負荷取得を停止します（グローバルの Host Monitor 間隔を数秒にしている場合は特に必須）。OFF でもジョブ一覧は表示されます |
| Poll jobs every | `180`〜`300 s` | **重要:** グローバルのポーリング間隔を `120 s` 未満にしている場合、`global setting`（`0`）のままにせずホスト個別に `180`〜`300 s` を明示設定してください |

設定後、**Test Connection** で接続を確認します。

## 3. ジョブ投入（Preset / Resources）設定

**New Job...**（および TSUBAME 用プリセット）では以下のように設定します。

| 項目 | 推奨設定 | 理由 |
|---|---|---|
| Extra directives | `#$ -l cpu_4=1`（`cpu_8=1`, `node_q=1`, `node_f=1` 等） | **必須**（**Submit options** に `-l ...` を書く場合を除く）。TSUBAME 4.0 では資源タイプ指定で CPU / GPU を割り当てるため |
| Walltime | 例: `00:01:00`（お試し） / `1:00:00`（本番） | **必須**（**Submit options** に `-l h_rt=...` を書く場合を除く）。`#$ -l h_rt=...` が自動生成されます。未指定だと `Job is rejected. h_rt must be specified.` でエラーになります（お試し実行は最大 3 分、通常キュー最大 24 時間） |
| Memory | *（空欄）* | **重要:** 値を入力すると `#$ -l h_vmem=...` が出力され、TSUBAME の資源タイプ指定と衝突・エラーの原因になります。入力ファイルからの CPU/Memory 自動取得チェックも OFF にしておくことを推奨します |
| Account | *（空欄）* | **重要:** 値を入力すると `#$ -A ...` が出力されます。TSUBAME のグループ指定は **Submit options** の `-g` を使います |
| Queue | *（通常は空欄）* | 資源タイプ（`-l ...`）で自動的に割り当てられます |
| Modules / Pre-commands | 例: `module load ...` | 計算コマンド実行前に計算ノード側で読み込まれます |

### 資源タイプと実行時間（`h_rt`）の 2 通りの指定方法

TSUBAME 4.0 では**資源タイプ**（`-l cpu_4=1` 等）と **`h_rt`** の両方が必須です。以下のどちらの書き方でも動作します。

- **方法 A（各欄に分けて指定）**: **Walltime**（例: `1:00:00`）、**Extra directives**（例: `#$ -l cpu_4=1`）、**Submit options**（本番は `-g tga-example`、お試し実行は空欄）をそれぞれ入力
- **方法 B（`Submit options` にまとめて指定）**: **Walltime** と **Extra directives** は空欄のまま、**Submit options** に `-g tga-example -l cpu_4=1 -l h_rt=01:00:00`（無料のお試し実行なら `-l cpu_4=1 -l h_rt=00:01:00`）とまとめて入力

### 生成される投入コマンド・スクリプトの例（方法 A）

`Submit options` に `-g tga-example`、`Walltime` に `1:00:00`、`Extra directives` に `#$ -l cpu_4=1` を設定した場合、実行コマンドは以下になります。

```bash
qsub -g tga-example job.sh
```

ジョブスクリプト先頭には以下のようなディレクティブが生成されます。

```bash
#!/bin/bash
#$ -N my_job
#$ -o my_job.log
#$ -j y
#$ -cwd
#$ -S /bin/bash
#$ -l h_rt=1:00:00
#$ -l cpu_4=1
```

投入前に必ず **Script preview** タブで内容を確認してください。

## 4. ログインノード負荷・AI エージェント利用ポリシーに関する注意

TSUBAME 4.0 では、自動処理や AI エージェントからの利用に関する公式ポリシーが定められています。

- [TSUBAME 4.0 利用の手引き — 8. AIエージェントによるTSUBAMEの利用 (日本語)](https://www.t4.cii.isct.ac.jp/docs/handbook.ja/ai_policy/)
- [TSUBAME 4.0 User's Guide — 8. Use of TSUBAME by AI Agents (English)](https://www.t4.cii.isct.ac.jp/docs/handbook.en/)

Job Manager（特に [Local API](API.md) 経由での AI エージェント連携）を利用する際は、以下を徹底してください。

1. **Host Monitor の負荷サンプリングを OFF にする**（`Sample load and memory in the Host Monitor` = **OFF**）。
2. **ポーリング間隔を短くしない**: 数秒〜数十秒間隔での高頻度な `qstat` 実行は禁止・制限対象のため、**Poll jobs every** は **120 秒以上** を維持してください（アクティブなジョブがない間はポーリング自体が自動停止します）。
3. **後続ジョブの待機には `After`（依存関係）を使う**: ポーリングループではなくスケジューラの依存機能を使ってください（`SGE / UGE` では `#$ -hold_jid <id>` が自動出力されます）。
4. **課金・資源指定の確認**: 意図しない大量投入や過剰な資源タイプ指定を防ぐため、自動投入前にグループ・資源タイプ・実行時間上限を確認してください。
5. **最新ポリシーの遵守**: AI エージェントに TSUBAME を操作させる場合は、最新の公式ポリシーを事前に確認・提示して遵守させてください。

## バグ報告・トラブルシューティング

TSUBAME 4.0 上での実機確認は最小限の無料お試し実行ジョブのみのため、本番の課金グループ指定や複雑なジョブ等でバグや予期しない挙動（ジョブ ID の取得失敗、`qstat` の状態判定、生成スクリプトの問題など）を見つけた場合は、個人情報やグループ名等を伏せた **Script preview** やエラー出力を添えて [HiroYokoyama/moleditpy_job_manager/issues](https://github.com/HiroYokoyama/moleditpy_job_manager/issues) まで Issue を立ててください。

## 関連ドキュメント

- [Scheduling and monitoring](SCHEDULING.md)
- [Standard workflow](WORKFLOW.md)
- [Local API](API.md)
