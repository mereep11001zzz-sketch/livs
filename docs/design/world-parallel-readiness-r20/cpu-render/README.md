# R20-E2｜同型別個体・受け渡し・共同利用・ローカル回避のCPU描画

## 対象
R19凍結版のScene・CPUレンダラーを変えず、R20の実ネイティブ（D）から消費する。幾何main prefix、combined.hpp、raster.hpp、static_registry.hpp、r19_render.hppのR19/R20 SHAは完全一致（results/geometry-provenance.json）。同一Livのカプセルと旧球を二重描画せず、旧背景2・Aya・物体A/B・Renの6IDを個別に保持。表示色は検証補助で本番美術/HUDではない。

## 物体の受け渡し・共同作業（実台帳）
日本語図 `comparison.png` は実コミットledgerを独立CPU描画したPPM（tick240/661と共同tick240）を使用。
- 同じ物体101をAya token1 receipt190031→解放→Ren token3 receipt200031で使用。旧receipt拒否、新receiptのみ実効果。無駆動対照にはRenの新receiptなし。
- 共同利用：2人同意、双方開始、Aya寄与200041、結果確定拒否、Ren寄与200042、共同結果200050を1件確定。同じ物理tick240で姿勢が変化しないので全て同一画像。片方のみ・同意なし対照の共同結果0。
- 8本の実native traceに対し68件の同一tick姿勢一致。6体描画ledgerからreceiptや同意・権限を推定しない。results/authority-audit.jsonに実台帳と画像のSHAを分離保存。
- `route-comparison.png` は実物理カプセル中心軌跡、同じ座標・スケールで対照比較。自律ローカル回避最小中心間隔680.161mm、無制御対照300.000mm。表示用の線・円であり経路命令ではない。実経路・物理成立の独立審査はE1/E3/Dに属する。

## 誤差・遮蔽オラクル
実ledgerの固定/短期切替/連続視点×4対象で、除外→復元（表示だけ）を行う。A/Bは独立逆正射影レイと回転OBB slabで最前深度を検算。Aya/Renは理想カプセルの投影supportと逆投影点の包絡検査で、三角形球面近似を理想解析球面の厳密深度と同一視しない。
新規遮蔽分類は孤立メッシュの有限深度silhouetteを基準とし、対象+環境（固定幾何、ドア、背景箱）と全対象表示の深度を比較する。環境ですでに隠れる画素/他の能動bodyにより隠れる画素を分け、同深度色差tieも別分類。これは画像側の幾何可視性であり、リヴの知覚・LOS、識別/所有権限、効果完了の判定ではない。全画素のaccountingを検算。
- R19 frozen heldout 6,675生RGB/深度比較差0、3,252領域差0、1,612,747孤立silhouette、1,371,925可視、240,822遮蔽（環境101,965/他body138,857）、tie/error0。
- R20 正式A-coop20 271状態：6,675生RGB/深度、3,252領域、7姿勢swap/restore、差0。silhouette1,614,638、可視966,961、遮蔽647,677（環境500,338/他body147,339）、tie/error0。Bは813条件中736可視、他3体813可視、完全に見えていないフレームを欠落扱いしない。
- R20 正式A-handoff20 692状態：17,034生RGB/深度、8,304領域、差0。silhouette4,126,189、可視3,517,287、遮蔽608,902（環境151,929/他body456,973）、tie/error0。
- 正式A-auto-cross20 391状態：4,692領域（生比較の残り全9シナリオは未実施）、silhouette2,329,428、可視1,586,159、遮蔽743,269（環境721,815/他body21,454）、tie/error0。初回crossは正式とledger SHAが異なるため途中の領域結果のみ別保存し、中断を明記。
- 正式coop/handoffは初回ledgerとSHA完全一致、同幾何の独立投影ビルドで全比較。coopは別O2全TUビルドとも7決定論的出力一致。ID別名/交換、無効姿勢、非有限値、時計飛び等の7破損ledgerを描画前拒否。
- D native14プロファイル、11検証プロファイル合計3,799フレームRGB/深度/native差0。6IDと姿勢/時計の独立4,611 ledger+4,749 trace行一致、同一命令のcadence/カメラ/材質差73因果原本一致。cadence0/1/2=2/271/541枚。

## CPU実測
固定非検証nativeの物理tick平均CPU：duplicate .614 / rank .631 / full .847ms。描画 .543/.517/.810ms。非advance権限命令は別集計。独立実native追加2反復×4方針で80同一因果ファイル照合一致。物理tick CPU中央値 adaptive .688/rank .743/duplicate .563/full 1.336ms、描画 .569/.610/.503/1.252ms、wall p95 4.051/4.093/1.804/3.769ms。adaptiveとrankの遅い例保存。R19 geometry保持であり新しい普遍的速度改善ではない。Windows、GPU、非AVX2、本番FPS・最終美術未検証。実姿勢/権限系の画面内の成立と、全LIVSの製品性能を区別する。
- 独立O2ネイティブ14実プロファイル×12原本＝168byte一致、288入力SHA。
- handoff pre-drive/coop consent/coop pre-drive/first contributionに対応するR20の4分割再開（実命令分割）を独立実行、100照合一致。境界PPM、終端PPM、連結trace/ledgerも一致。

## アーカイブ復元後の選択再現コマンド
アーカイブの `parallel-r20` ディレクトリが存在するルートで：

```bash
bash parallel-r20/cpu-render/replay-projection.sh parallel-r20/contract /tmp/r20-projection-check A-coop20
python parallel-r20/cpu-render/summarize_isolated.py /tmp/r20-projection-check/result /tmp/r20-projection-summary.json
```

288入力SHA確認から、既存native幾何prefix+combined・R19 rendererを切り出してローカルCPUで独立ビルド。期待結果：6,675生RGB/depth frames errors0、region-summary checks3252/errors0、occlusion-summary silhouette_pixels1614638/occluded647677/errors0、identity-summary states7/errors0。タイミングは環境で変わるため決定論的報告のSHA対象外。
`replay-actual.sh` は全native TU（R20同じ実ledgerの隔離画素比較）、`replay-native.sh` は実エントリ14プロファイル再実行、`replay-cut.py` は分割復元、`paired-native.py` は非検証CPU比較。全てローカルCPU、Git書込なし。表示専用の除外・交換・zoom stressは実ゲーム内の受け渡し/効果を作らない。

正式A-coop20の選択コマンドを実際に再ビルド・再実行し、7決定論的原本が全TU独立buildとbyte一致（results/recovered-verification.json）。7原本のSHAは追試で照合可能。原本には元のPPM、タイミング、独立計算結果、対照失敗・途中中断記録を保持する。
