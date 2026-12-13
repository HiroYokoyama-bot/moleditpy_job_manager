# 東京科学大学 TSUBAME 4.0 での Job Manager 利用ガイド

[English version](ISCT-TSUBAME.md)

東京科学大学（ISCT）のスーパーコンピュータ [TSUBAME 4.0](https://www.t4.cii.isct.ac.jp/) はジョブスケジューラとして **Altair Grid Engine (UGE / AGE 2023.1.1 / 8.8.1)**（`qsub` / `qstat` / `qdel`）を採用しています。Job Manager の標準 **SGE / UGE** スケジューラでそのまま利用できますが、TSUBAME 固有の資源指定および共有ログインノード・AI 利用ポリシーに合わせた設定が必要です。

> **確認状況（2026-12-13 現在）:** TSUBAME 4.0 ログインノード上でのスケジューラ（`AGE 2023.1.1 (8.8.1)`）、標準 `PATH` 上の `qsub` / `qstat` / `qdel`、`/bin/bash`、および読み取り専用の `qstat -u "$USER"` の動作を確認済みです。初回の実ジョブ投入時は **Script preview** タブで生成スクリプトを確認し、短時間のテストジョブで動作を確かめてください。

## 1. SSH 設定

TSUBAME 4.0 公式「利用の手引き」に従い、`~/.ssh/config` に公開鍵認証の設定を行って `ssh tsubame` でパスワード入力なしに接続できる状態にしてください。

## 2. Host プロファイル設定

**Extensions → Job Manager → Job Monitor → Hosts...** から TSUBAME 用のホストを追加します。

| 項目 | 推奨設定 | 補足 |
|---|---|---|
| Backend | **OpenSSH** | `~/.ssh/config` と SSH エージェントをそのまま利用 |
| Hostname | `tsubame` | `~/.ssh/config` に定義した `Host` エイリアス |
| Username | *（空欄）* | `~/.ssh/config` の設定を使用 |
| Scheduler | **SGE / UGE** | `qsub`、`qstat -u "$USER"`、`qdel`、`#$ -hold_jid` を使用 |
| Remote root | `/gs/bs/<グループ名>/<ユーザー名>/moleditpy_jobs` | ホームディレクトリは容量制限が小さいため、グループディスク利用を推奨 |
| Load login profile | **ON** | 計算ノード上での `module` や環境初期化を有効化 |
| Submit options | `-g <TSUBAMEグループ名>` | TSUBAME 4.0 で必須のグループ指定（`qsub -g <group> <script>` として実行） |
| Sample load and memory in the Host Monitor | **OFF** | **重要:** 共有ログインノードへの定期的な負荷取得（数秒〜10秒間隔）を停止します。OFF でもジョブ一覧は表示されます |
| Poll jobs every | `0`（グローバル既定 `120 s`）または `180`〜`300 s` | 高頻度な `qstat` ポーリングを避けるため `120 s` 以上を維持してください |

設定後、**Test Connection** で接続を確認します。

## 3. ジョブ投入（Preset / Resources）設定

**New Job...**（および TSUBAME 用プリセット）では以下のように設定します。

| 項目 | 推奨設定 | 理由 |
|---|---|---|
| Extra directives | `#$ -l cpu_4=1`（`cpu_8=1`, `node_q=1`, `node_f=1` 等） | TSUBAME 4.0 では資源タイプ指定で CPU / GPU を割り当てるため |
| Walltime | 例: `1:00:00` | `#$ -l h_rt=1:00:00` が自動生成されます（通常キュー最大 24 時間） |
| Memory | *（空欄）* | **重要:** 値を入力すると `#$ -l h_vmem=...` が出力され、TSUBAME の資源タイプ指定と衝突・エラーの原因になります |
| Account | *（空欄）* | **重要:** 値を入力すると `#$ -A ...` が出力されます。TSUBAME のグループ指定は **Submit options** の `-g` を使います |
| Queue | *（通常は空欄）* | 資源タイプ（`-l ...`）で自動的に割り当てられます |
| Modules / Pre-commands | 例: `module load ...` | 計算コマンド実行前に計算ノード側で読み込まれます |

### 生成される投入コマンド・スクリプトの例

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

TSUBAME 4.0 上での実際のジョブ投入テストはまだ行っていないため、バグや予期しない挙動（ジョブ ID の取得失敗、`qstat` の状態判定、生成スクリプトの問題など）を見つけた場合は、個人情報やグループ名等を伏せた **Script preview** やエラー出力を添えて [HiroYokoyama/moleditpy_job_manager/issues](https://github.com/HiroYokoyama/moleditpy_job_manager/issues) まで Issue を立ててください。

## 関連ドキュメント

- [Scheduling and monitoring](SCHEDULING.md)
- [Standard workflow](WORKFLOW.md)
- [Local API](API.md)
