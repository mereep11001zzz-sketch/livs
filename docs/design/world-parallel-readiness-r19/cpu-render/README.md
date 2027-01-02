# R19-E2｜二人のリヴ・同型別個体のCPU描画と同一画面/別権限の実証

## 今回の範囲
R18凍結版の二物体から、実Jolt R19の二つの物理カプセル Aya/Ren を描画に接続した。既存背景箱2、Aya（body2）、物体A/B（body3/4）、Ren（body5）の6永続ID。物体A/Bは同型設計・半寸法250/400/250mmだが別個体。両リヴをカプセルに描画し、同一個体の旧球を二重描画しない。RenはBの後、役者球の前の安定した三角形順位。R19ヘッダ `src/r19_render.hpp` SHA9951e949... はD実ネイティブと一致。旧R18は新マクロなし、既存挙動維持。色は識別診断用。ゲーム本編の最終美術・HUDではない。

## 実画面・別権限
`comparison.png`（日本語）および `results/authority-comparator.json`。
- A-main19: Aya→物体101 token1 receipt190031 / Ren→物体102 token2 receipt190032。
- A-contention19: 同じ枠への競合後にRenが別個体へ。Aya101 receipt190031、Ren102 receipt190033、後継Ren101 token3はreceiptなし。
- 共通271物理状態の6体姿勢、時計・識別ID等のledger全列が一致。最終contentionは1tick多い（272状態）。初/終端PPMのバイト・SHA一致。権限状態、receipt、履歴は別。画面が同じでも予約・権限・効果完了の判断をしてはいけない。
- 正式A-mainの物理端点移動 A1055.186mm/B1055.186mm、Aya2146.059mm/Ren2146.058mm。R19 native12プロファイルについて2993 ledger行、3095 trace行、実両リヴ・物体の6ID/姿勢・時計を独立検算。`results/motion-audit.json`。
- native検証9プロファイル合計2181フレームRGB/深度/旧直接描画照合差0。cadence0/1/2は2/271/541枚、因果ファイル66照合一致（カメラ・材質差は描画だけ）。
- 観測はDの限定仕様：2D距離1200mm以下の可視cue、見えている対象の他者600mm以下近接cue。実姿勢から独立29回再計算一致、可視14/不可視15、他者近接可視の正例0。真正の遮蔽LOS、経路知識・隠れた保持者認識の検証ではない。

## 独立幾何オラクル
`src/actual_bench.cpp`は同じ実コミットledgerを読取り、画面のみ除外→復元する診断を行う。A/Bは別実装のクォータニオン行列・逆正射影レイとOBB slabで最前深度を照合。Aya/Renは独立した理想カプセルの投影supportと、画面深度逆投影点がビーム軸±550mm・半径150mmの包絡内部にあることを検査。球面を近似する三角形の深度と理想球面が厳密同値とは主張しない。
- 正式main（同一SHAの初期修正後ledgerを再利用）：固定/短期切替/連続の3視点×271状態×4体＝3252領域確認。全四体各813可視。A507189/B508593/Aya227566/Ren128577差分画素。投影外、レイ不交差、深度逆転、深度/包絡不合格0。
- 9表示シナリオ×3ポリシーで6,675 RGB/IEEE生深度比較差0。固定/短期/連続、材質/照明/詳細、動的材質、連続2回、zoomストレス、初終端のみ、5tick間隔。旧直接描画との固定271枚差0。
- 7状態の物体A/B姿勢交換・Aya/Ren姿勢交換（表示診断のみ）：各7 visually distinct、比較差0、元の状態へ戻すキャッシュも一致。7 malformed ledger（Ren alias Aya、Renフラグ0、A/B ID交換、B alias、非有限/無効回転、時計飛び）描画前拒否。
- 旧R18 A-mainで新peer枠なし：28,569生RGB/深度比較差0、6966領域検査差0。
- ネイティブ実ループと別に、native mainの幾何/Sceneプレフィックス+combined.hpp（保存原本を切り出し、独立したrouting/physicsコードを再構成しない）から投影のみバイナリを別構築。6,675差0。実状態はDのledger、架空の物理・権限結果を作成しない。

## CPU性能
ネイティブ実ループ非検証固定視点（物理tickのみ）：duplicate CPU0.434ms、rank0.523ms、full1.305ms。描画0.389/0.431/1.239ms。非advance権限命令の時間は別集計、描画なしの命令を物理tick平均に混ぜない。隔離描画2反復中央値：固定 adaptive/rank/duplicate 0.315/0.328/0.389ms；短期0.495/0.783/0.577ms；連続0.565/0.565/1.005ms；5tick間隔0.548/0.511/0.504ms。明示rankが短期で悪化し、adaptiveが5tick間隔で悪化する例を保持。全条件最速とは言わない。製品FPS、Windows、GPU、非AVX2は未検証。

## 再現（アーカイブ復元後）
任意の作業ディレクトリから、アーカイブの `parallel-r19` が存在するルートへ移動して実行。

```bash
bash parallel-r19/cpu-render/replay-projection.sh parallel-r19/contract /tmp/r19-projection-check A-main19
python parallel-r19/cpu-render/summarize_isolated.py /tmp/r19-projection-check/result /tmp/r19-projection-summary.json
```

期待：`checks.json total_errors=0`、`region-summary.json checks=3252/errors=0`、`identity-summary.json states=7/errors=0`、集計 `raw_frame_comparisons=6675/errors=0`。CPUタイミングは実行環境で変動するのでSHA一致を要求しない。
`replay-actual.sh` は全native TUを別構築する同じ実ledger比較、`replay-native.sh` は実entry pointで12プロファイルを再実行、`negative-ledger.py` は入力破損拒否、`audit_motion.py` / `audit_cues.py` / `audit_profiles.py` は完成結果照合。全てCPUローカル、外部実行・Git書込なし。

## 最終独立再実行
アーカイブ相対経路の上記選択コマンドを正式A-main19で実行し、6,675 RGB/深度・3,252領域・7 identity全0差、全TU独立実行との5決定論的出力SHA一致（`results/recovered-verification.json`）。12 native profileの実エントリを独立O2ビルドで再実行、132原本の全比較一致。claims/consult/handoff分割・再開の69照合も一致。
実nativeの追加2反復×4方針は80状態/画面ファイル一致。物理tick CPU中央値 adaptive 1.004 / rank .502 / duplicate .464 / full 1.318ms、描画 .833/.415/.417/1.233ms、wall p95 2.655/.696/.626/1.632ms。適応方針が明示duplicateより悪化したため採用速度の主張なし。Dと独立両方の測定原本を保持。R19全系統や商用製品の120fps等の保証ではない。
