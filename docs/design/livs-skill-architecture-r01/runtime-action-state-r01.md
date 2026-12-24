# R08/T17/T19｜独自エンジン・自律行動・世界状態の専門候補 R01

2026-12-24 10:04 JST：LIVSの全開発スキル三層方針・対象別技術選定・自律改善とCloud比較条件に従う。既存実試験を活かし、本番システム/外部依存は未変更。動作制御や材質描画は既存候補を参照し、ゲームエンジン由来にはしない。

|一次資料／OSS候補|選定理由と用途|実装前の条件|
|---|---|---|
|[独自ランタイム仕様](../../implementation/livs-native-engine.md)、[転送検証](../human-liv-transfer-contract-r01/README.md)|現CPUローダー・検証環境・GLBの実仕様から描画/機能を伸ばす|既存12 GLB試験や非人体物理の成績を再利用、未対応機能は実装・表示・Windows/性能のゲートを分ける|
|[Khronos Vulkan 同期](https://docs.vulkan.org/guide/latest/synchronization.html)、[プロファイリング](https://docs.vulkan.org/guide/latest/profiling.html)|低レベル描画APIの同期、CPU/GPUの時間内訳、性能の検証手順|API選択は未採用。GPUなしCloudではGPU性能を測れない。同期検証を本番フレーム測定に直接比較しない。GPU依存を環境可否から判断|
|[GPGOAP](https://github.com/stolk/GPGOAP)、[BehaviorTree.CPP非同期](https://www.behaviortree.dev/docs/guides/asynchronous_nodes/)|実行前提/結果を明記する計画、実行中の中断と再判断|既存[行動契約](../human-liv-action-contract-r01/README.md)の検討を引き継ぎ、身体/個体/世界の連続量は独立。ライブラリ版・ライセンス/依存・実行順を確認して限定比較|
|[Recast Navigationの公式導入](https://github.com/recastnavigation/recastnavigation/blob/main/Docs/_1_Introduction.md)、[Zlib LICENSE](https://github.com/recastnavigation/recastnavigation/blob/main/License.txt)|動的形状/体格に応じた通行候補、多地域のナビメッシュ・問い合わせ|本体はZlib、元となる素材/依存は別。経路候補を実物の衝突や歩行姿勢とは別に扱う。LIVSの状態やエンジンを外部に委ねない|
|[SQLite原子的コミット](https://www.sqlite.org/atomiccommit.html)、[WAL](https://sqlite.org/wal.html)|保存、原子的変更、破損/途中停⽌、再開の原則|WALファイルを切り離したコピー・複数DBを一体の原子更新と仮定しない。実保存点と復帰、シード/時刻/権限を検証。外部サーバーへの送信/本番データ変更はしない|

## 新規候補
[livs-native-runtime](../../../.agents/skills/livs-native-runtime/SKILL.md)：独自エンジンの取込/入力/描画/進行/計測。R08、T14/T22/T23の接続（素材読み込み/材質は既存スキルを利用）。
[livs-autonomous-action](../../../.agents/skills/livs-autonomous-action/SKILL.md)：T17/R10、知覚と目的/意図、未知対象への対応、学習・記憶・身体制約。物理/リグはT13へ渡す。
[livs-persistent-world-state](../../../.agents/skills/livs-persistent-world-state/SKILL.md)：T19/R14、時刻/状態/履歴・保存・同期・権限。生活/個体/所有/制度の内容は各設計正本へ参照。

既存[動作の共通契約](../human-liv-action-contract-r01/README.md)で人工3個体・未知対象・予約・中断・保存の検査、[人生設計](../01-human-liv-life-foundations.md)の世界・相続・取引・複数人・症状・成長の各既決事項を使う。実ゲームでの独立試験・1/60秒当たりの性能は未達/未測定の区分を守る。候補のCloud発見・品質比較・導入・本番採用は未実施。
