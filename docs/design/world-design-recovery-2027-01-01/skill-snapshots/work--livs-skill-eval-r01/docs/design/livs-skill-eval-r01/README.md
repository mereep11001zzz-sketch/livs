# LIVS スキル比較 R01

**採用保留。独立した効能比較は、G1・S01ともに予定2組中0組。** 両スキルの明示指定による本文の読込みまで確認した。モデルの応答、独立した造形やレビュー、採点者の判定は取得できなかった。[実行状況](logs/efficacy.json) の比較値は空欄で、差がゼロという意味はない。

2026-12-24 の本人決定Bに従う。作業は `work/livs-skill-eval-r01`、起点は [bee18bc5a13252378fdc3b360b8a04b541db783c](https://github.com/mereep11001zzz-sketch/livs/tree/bee18bc5a13252378fdc3b360b8a04b541db783c)。[評価仕様](https://github.com/mereep11001zzz-sketch/livs/blob/bee18bc5a13252378fdc3b360b8a04b541db783c/docs/design/livs-skill-architecture-r01/skill-eval-standard.md) に沿い、このディレクトリ内だけに追加。既存のG1造形、[柔軟物R01](https://github.com/mereep11001zzz-sketch/livs/tree/b12c0743f6a7325be8df51e89019dc88883c62ff)、設計枝、main、製品と採用状態には変更なし。Cloud実ゲームは **0/115** のまま。

## 確認できたこと

| 試験 | 実測 | 根拠 |
|---|---|---|
| Codex の認識 | 既存12件すべてがリポジトリ由来の有効なスキルとして掲載。事前の形式検査と同じGitオブジェクト | [一覧](logs/inventory/catalog.probe.json)・[版](setup/skills.json) |
| 隔離と反復 | 2課題 × 2組 × 2条件を作成。各組の差は候補1ファイル。8区画ともアーカイブから空の場所へ同じ内容・コミットで復元 | [ファイル台帳](setup/inputs.json)・[復元ログ](logs/roundtrip.txt) |
| 明示指定 | 2件ともCodexが公式の入力形式でスキル本文を読み込み、入力記録に本文一致あり | [G1](logs/discovery/g1-explicit.json)・[S01](logs/discovery/form-explicit.json) |
| 名前なし・対象外 | 4試行とも応答なし。自動選択、対象外の誤適用率は不明 | [6条件の説明](protocol.md) |
| 厳格な独立性 | 履歴なしを指定した確認担当が以前の案件を特定。別起動の公式CLIは指定モデルのメタデータ不足、プロキシ403とHTTPS接続不成立で45秒終了 | [確認記録](logs/runtime/attempts.json)・[CLIログ](logs/runtime/cli-readiness.jsonl) |
| 新規非人体原本 | Blender 4.3.2で2回生成・別起動し、評価形状、GLB、7方向のRGBA画素が一致 | [再生成記録](logs/form/repeat.json)・[MCPによる検査](judge/form/truth/exchange.json) |

**この公開ディレクトリは管理者・採点者向け。** 作業担当にリポジトリ全体、ここへのリンク、過去会話、他方の出力を渡すと試験が成立しない。作業用ファイルは [配布手順](reproduce.md) で1区画ずつ切り出す。明示指定の試験と、同一依頼文での効能比較を分ける。

## 1　G1 実画像の独立レビュー準備

EV01・EV09で比較するのは `livs-visual-quality-review` 1件。[M01の原画と実レンダー](inputs/g1/M01.png)・[F01の原画と実レンダー](inputs/g1/F01.png)・[判定前の測定値](inputs/g1/measurements.csv) を固定した。男女各41点、R03とR04の評価対象延べ132件の数値を再計算し、元台帳と一致。[出典37ファイル](judge/g1/sources.csv)・[照合ログ](logs/g1-verify.txt)・[採点者用の基準](judge/g1/rubric.md)。

下図は既存の測定記録を示す。F01の画面右耳垂は横差が−7.1から−11.5 pxへ変わり、R04で各軸の幅9 pxを超える。外耳輪は原画の髪で対応が不確か。M01は両稿とも35点が幅内だが、顔の面や同一人物らしさの合否は別途判断が必要。新しい評価担当者による発見数には計上していない。

![採点者専用。耳垂と対応の不確かな耳輪](judge/g1/ear-key.png)

## 2　S01 四面からの新規再構築準備

EV02・EV08で比較するのは `livs-reference-reconstruction` 1件。新規の種子形を作り、同じ原本から四面を配布し、斜め3方向・断面・首の接続を採点用に保管した。[編集原本をダウンロード](judge/form/truth/s01.blend) してBlender 4.3.2で開く。形状キー Local basin で局所のくぼみを調整できる。[GLB](judge/form/truth/s01.glb)・[設計値](judge/form/recipe.json)・[再生成コード](scripts/seed_shape.py)・[採点条件](judge/form/rubric.md)。

![S01の配布四面と採点専用の斜め、水平断面](judge/form/atlas.png)

## 3　検査そのものの限界

[既知の不良を加えた比較図](judge/form/controls.png) では奥行き不足、くぼみ消失、首の切断などを同条件で確認した。当初の5つの不良は全て検出。続く2つの局所変形のうち一方を検出し、一方を見逃した。これは幾何検査の感度試験で、作業担当のA/B出力ではない。

最大10.42 mmのへこみを加えても、Blenderの四面の輪郭マスクは各0画素差で既定の幾何条件を通った。45断面を使った追加診断では高さ46.37 mmに最大8.07 mmの局所誤差が現れた。後から見つけた指標で既定の成績は書き換えない。[測定方法、失敗、限定した改善案](findings.md)。

![背面と左側面の陰影と断面から分かる見逃し](judge/form/local/limit.png)

## 次に必要な実測

1. 対象モデルとPersistentの実推論、過去履歴なし、片側だけのファイルアクセスを同時に確認できる新規Cloud環境で、名前あり・名前なし・非対象の判断をそれぞれ記録する。
2. [固定手順](protocol.md) で各課題の2組を実行する。生出力と編集原本を固定し、別の評価者が条件を伏せて採点する。効能、重大退行、誤検出、再現性、時間、費用を判定する。
3. 変更案は旧版を残し、独立した再比較に回す。人体、物理、製品採用、実ゲームの判定はこの試験の対象外。

[再実行と再取得](reproduce.md)・[SHA-256一覧](SHA256SUMS)・[環境の実測](logs/runtime/environment.json)
