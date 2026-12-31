# LIVS｜F11・F14・F17 共通実行契約 R01
2026-12-31 JST。S08設計具体化。製品未実装/未検証。

基準：[F08](../world-execution-contract-f08-r01/README.md) 固定 1ed293f60ac4434f5b42fa80beb0e8c48570f0f3、[F07](../world-execution-contract-f07-r01/README.md)、[F05/F06/F10](../world-execution-contract-f05-f06-f10-r01/README.md)、[F04](../world-execution-contract-f04-r01/README.md)、[F03/F09](../world-execution-contract-f03-f09-r01/README.md)、[F01/F02](../world-execution-contract-f01-f02-r01/README.md)、[共通18基盤](../world-experience-foundations-r01/README.md)、[32章詳細度](../world-player-experience-depth-r01/README.md)。
 
## 三基盤
- [F11：施設・建築・インフラ](f11-facility.md)：20要求40製品候補。全室実体・物理入場と権利/容量・稼働、自由設計→施工→運用/改修、有限供給。
- [F14：関係・社会・法・文化](f14-society.md)：24要求48製品候補。家系・感情・同意・組織・初期固定世界と因果変更・制度/法・架空事件/補償・継承。
- [F17：UI・入力・描画・音響・制作接続](f17-presentation.md)：24要求48製品候補。投影正本分離、操作/描画・音声・原本取込、作風・多方向・120FPS目標と実測。
- [統合](integration.md)：12横断製品候補、責務分界。

## 結果と検査
合計68要求、136将来製品ケース＋12横断＝148候補（全未実施）。元32章、280詳細度、311範囲は変更なし。既存窓口32章/280詳細度、WCF70中15、GAP99中16を抽出しただけで不足の解消ではない。
37データ型の候補のうち15中核型を限定補足schemaとして具体化。原本7 schemaのGit blob一致、形状45・限定局所意味57＝102/102期待判定一致（人工負例を含む）。全関係グラフ・空間連続性・実権/同意/支払/制度の横断解決・構造・温熱・入力/音声/描画・Windows・120 FPS等の実合格ではない。製品試験0件。W130 AUTHと既存ゲート、W141/W142限定証拠、人体115項目・外観/身体/世界/気候の未合格を維持。
 
## ファイル
3設計本文と統合、requirements.tsv / acceptance-cases.tsv、supplement.schema.json / build-and-verify.py / fixtures/（型別人工fixture） / verification.json、原本7 schema参照コピー、既存章/詳細度/WCF/GAPルーティング抽出表。
 
## 次へ
S09 F12（創作・試作・製造・修理）、F13（交通・乗り物）。F04物体、F08行為、F10供給、F11施設、F17原本の共通契約から、製作された実物と実際の移動を具体化する。次段の設計は製品制作AUTHではない。
