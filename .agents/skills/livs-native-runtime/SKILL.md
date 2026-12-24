---
name: livs-native-runtime
description: Develop or validate LIVS's own runtime in Codex Cloud, including asset loading, rendering and input, scene streaming, simulation scheduling and profiling, Windows packaging or the connection between Blender assets and the game. Use for engine implementation and integration; not for a standalone Blender sculpt or an unimplemented mockup.
---
# LIVS独自ランタイム開発

[独自エンジン方針](../../../docs/implementation/livs-native-engine.md)、[Cloud構成](../../../docs/implementation/livs-native-cloud-profile.md)、[技術選定](../../../docs/design/livs-skill-architecture-r01/runtime-action-state-r01.md)の対象部分を確認。LIVSが描画・入力・資産/状態/制御の責任を持つ。他ゲームエンジンを基盤にしない。現在のエンジンのコード/受理される資産/機能・回帰試験を先に実測し、既に存在する処理を作り直さない。

- 体験→要素→契約→試験の順に決める。ゲームの規則を描画やUIに直埋めしない。ゲームの状態・時刻・物理刻み・入力/イベント、資産のID/版/単位、GPUから独立した再現可能な試験を分ける。
- GLB/独自付属データの元と変換後、警告・拒否の条件を検証。[転送契約](../../../docs/design/human-liv-transfer-contract-r01/README.md)を利用。必要な機能を表示せずに無音/未対応フィールドを黙って捨てるのは不合格。原本修正で互換不良を隠さない。素材描画は [livs-material-shading](../livs-material-shading/SKILL.md)。
- OS/グラフィックスAPI・独立部品の候補は版、許諾、CPU/GPU、同時処理と性能、代替/交換可能性を比較。実機にGPUがない時はCPUの正しさと計測だけを実施し、GPUやWindowsの実行を推定しない。同期/資産寿命/スレッド境界・診断ログを明示。
- 近・遠LODとストリーミングを世界の状態/履歴から分離。遠くても世界は進み、再接近で消失/跳躍/二重処理がないことを検査。実フレームのCPU/GPU内訳・人数・メモリ・p95、シーン/解像度/入力固定の回帰と起動/終了/中断/再開の実証。960Hz小試料のような刻み単体時間をフレーム全体と混同しない。
- 成果はCloudのコマンドとログ、起動したビルド、実際の描画/操作画像・動画、Assetの固定SHA、自動試験、CPU/GPU/Windowsの実測範囲、未実施を保存。ユーザーのPCを制作前提にしない。実Windows .exe のビルド・ネイティブ起動、実試遊・正式採用は別々に確認。開発費・依存採否・本番変更の権限を拡大しない。
