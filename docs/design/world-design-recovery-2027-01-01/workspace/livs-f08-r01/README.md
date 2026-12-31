# LIVS｜F08 行為・操作・自律意思 共通実行契約 R01
2026-12-31 JST。設計具体化・製品未実装/未検証。

基準：[F07](../world-execution-contract-f07-r01/README.md) 固定 d5da3be2e43ff3bc4bdb7817921d5306996704b4、[F05/F06/F10](../world-execution-contract-f05-f06-f10-r01/README.md)、[F04](../world-execution-contract-f04-r01/README.md)、[F03/F09](../world-execution-contract-f03-f09-r01/README.md)、[F01/F02](../world-execution-contract-f01-f02-r01/README.md)、[18基盤](../world-experience-foundations-r01/README.md)、[32章詳細度](../world-player-experience-depth-r01/README.md)。依存順S07。

## 統一した行為の契約
直接操作、目的指定、自律・委任、表示省略は世界・身体・物理・知識・権利・供給による同じ行為の成立経路。プレイヤーの入力、本人能力・意思、実物の性能は別々に扱う。未知名でも同機能物を利用可能な構造、失敗後の代替、結果と経験、現位置・状態からの操作切替、ログアウト時の自律と重大意思保留を具体化。入力応答と実際の身体成立を分離し、能力差を意図的不自然な遅れで表さない。プレイヤーが選んだ設定言語の音声はF07、身体治療はF05、車両はF13に従う。
 
## 成果
28要求・62将来製品受入候補＋10基盤横断ケース、12中核補足型。29章・253詳細度、WCF54一件とGAP二件を既存から抽出。32章280詳細度・311範囲の採用/ゲートは維持。原本6 schemaのGit blob一致。形状36・限定局所意味45、計81/81期待判定一致。検査は人工fixtureであり、実ゲームの入力応答、自律AI品質、人体動作、相互レコード権限/確定・ネット競合・保存実機、Win64/FPS等の合格ではない。製品テスト0件、実装AUTH未変更。既存115人体受入項目やW142の不合格を閉じない。

- [共通行為契約](contract.md)：四つの操作経路、原語と計画、身体/物理、結果、制御権、本人意思、自律。
- [補足レコード](records.md)：12型と不変条件。
- [横断ケース](integration-cases.md)：料理、倉庫、家具、車両、約束、自律、ログアウト、医療、供給、競合。
- requirements.tsv / acceptance-cases.tsv：すべて将来製品検査。
- supplement.schema.json / build-and-verify.py / fixtures/（型ごとの人工fixture） / verification.json：中核型の限定形状・単一レコード意味試験。参照原本を改変しない。
- chapter/depth/WCF/GAP-routing.tsv：現行窓口抽出、採用・合格の再判定ではない。
 
## 次段
S08 F11（施設・建築・インフラ）、F14（関係・社会・法・文化）、F17（UI・表示・入力・音声・モデル取込）。独立な設計を並行してよいが、F08行為・F07知識・F09権利・F10有限資源との境界が重なるため接続条件を統合する。W130の22ゲートとAUTHは維持。
