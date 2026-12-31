# LIVS｜F07 知覚・認識・会話・情報・声 共通実行契約 R01
2026-12-31 JST。設計具体化・製品未実装/未検証。

基準 [S05 F05/F06/F10](../world-execution-contract-f05-f06-f10-r01/README.md) 固定 c9f5850c94222ce95547edfb46a434f43b511fa4、[F04](../world-execution-contract-f04-r01/README.md)、[F03/F09](../world-execution-contract-f03-f09-r01/README.md)、[F01/F02](../world-execution-contract-f01-f02-r01/README.md)、[18基盤](../world-experience-foundations-r01/README.md)、[32章詳細度](../world-player-experience-depth-r01/README.md)。依存順S06。W130既存ゲートとAUTH、旧資料・原本を改変しない。

## 確定採用済みの音声方針を実行契約へ
プレイヤーに届く全言語音声を本人設定言語の音声にする（DEP31-06）。操作リヴ自身の台詞、周囲のリヴ、独り言、電話、放送、ニュース、案内を含む。声の個性、感情、話し方、発言IDを維持。本人のリヴが理解したか、学習したかとは別。聞こえない/権限外の情報を明かさない。字幕だけでは目標合格ではない。実プレイヤー音声翻訳は同意が前提。
 
## 成果
26要求・56将来製品受入ケース＋10横断ケース、12補足Core型。20章/172詳細度ブロック/4 WCF/4 GAP参照窓口を既存表から抽出（全章の体験範囲は変更なし）。原本5スキーマ Git blob一致、形状36・限定局所意味43＝79/79期待判定一致（人工負例含む）。製品試験0件。実音声、発話自然さ、翻訳品質/言語網羅、実認知、権利の横断解決、マルチの情報漏洩なし、音響・描画、Win/FPS等は未検証。音声/情報の本実装・プロバイダー・数値の採用は行っていない。

- [共通契約](contract.md)：世界事実、観測、信念、記憶、発話、本人理解、多言語投影、媒体、ゲーム内識別。
- [レコード](records.md)：12補足型と境界、不変条件。
- [横断例](integration-cases.md)：共有世界での音声、店、旅行、通信断、個人情報、保存等。
- requirements.tsv / acceptance-cases.tsv：すべて将来製品検査。
- supplement.schema.json / build-and-verify.py / design-fixtures.json / verification.json：人工形状・単一レコードの意味検査。参照スキーマは改変不可。
- 章/詳細度/WCF/GAPルーティング表：従前の参照抽出、完了判定とは別。

## 次へ
S07 F08 行為・操作・自律意思。本人が知る世界、行為の候補、プレイヤー直接操作、リヴ自律・委任、実際の成立・部分成功・失敗を一つの実行経路で接続する。F07の採用方針を維持し、F08で事実の結果を確定する。
