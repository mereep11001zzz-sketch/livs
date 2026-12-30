# 既存契約・物体技術との互換性監査

| 取得した原本 | 判定の範囲 | 今回の扱い |
|---|---|---|
| WCF01–09等（world-common-foundation-r01.md、blob5f2857b6…）、OBJ01–19（03-things-and-places.md、afda6568…） | 実物/設計・部品/物性・接触・損傷・制作・収納の方向 | 元決定を維持しデータ/物理条件と依存を具体化 |
| WORLD101 (a87c3b55...), F01/F02 (c5a718f7...), F03/F09 (9a672f6d...) | 既存閉形式スキーマと設計検査 | 種類の追加は別補足型、旧型/12行動レコードを置換しない |
| WORLD131 assets (README a231a5e5..., validation 4813d759...) | FX01–FX15の設計候補153/153名目幾何・容量条件と拒否例。棚15kg等は候補 | 15対象の仕様を維持。実強度・3D・人体との接触/開閉・供給は未検証。 |
| W141 (b44a18ec...) | FX01同型別ID、実GLB厚みと台帳不一致→別R03で照合、限定技術認定3種 | 2.02m/2.05mの別規定、45mm/40mmの異なる定義を保存。汎用物理/実機合格ではない。 |
| W142 (f1b4791a...、固定3fadb6a...) | 独自C++限定FX01、実GLB SHA55405bf5...、入力・スイープ接触・保存復元、author45/45、独立90PASS/3UNKNOWN、sweep42PASS、SQLite部分10/10 | 同じ原本での限定診断を回帰に使用し、他物体/全身接触/動的応答/実ゲーム/実FPSへ昇格しない。 |
| SA15 (12e8f589...), transfer R01 (5cd2d5e7...), style guide (18b8aa3c...), 店舗 (4578b93f...) | 一着ずつのID/型紙/布物性、12GLB形状試験、共通作風、実店舗在庫と一覧 | 身体と衣服、原本/表示/物理、実在庫と商品一覧を分離。布・人体・多形式実ゲーム未合格。 |

## 型・意味・物理の違い
F04は別の候補URN `urn:livs:f04:design-supplement:0.1.0`。既存WORLD101 (18トップレベル、35定義)、F01/F02 9種、F03/F09 15種の原本を外部参照し、そのインナーデータを置換しない。形状検証は必須列や型・列挙/数値範囲を確認する。例えば体積密度の単位・合計質量・部品の同一スロット・容量・一次所在・物理的可否・実行結果は単独スキーマの合格では保証できない。今回の一部ローカル意味検査と算術例は符号、区分、配列等の限定検査であり、他の実体参照やゲーム物理の正しさの実証ではない。
- MaterialDefinition、ObjectDesignBinding、MassBreakdown: 既存DesignRef/EntityState.payload_refを参照。材料物性と設計/表示資産/実物・派生質量。
- ComponentSlot、PartInstallation、ArticulationState: 実体ID、接続・可動と現在状態。民生品対象。実世界に使える危険な装備や武器内部の機能設計は範囲外。
- ContactAssessment、StorageAssessment、ContentState、ObjectCondition: 実幾何/位置/材質・量・接触/表面/構造/機能を接続し、旧Location/Inventory/LedgerPosting/SpatialPlacementの正本を複製しない。
- AffordanceBoundary、SupplyPort、ObjectOperationManifest: 意味と実使用条件、供給と機能、旧Command/Receipt/CommitBundleへの索引。予約や状態表示を成果確定にしない。
- 旧スキーマにunknownの新列を勝手に追加せず、補足型が必須の保存を旧readerが解釈せず更新する場合は拒否/隔離。

## 保留の具体化
材料別データ・対象別原画/図・製品カタログ・実寸と材料/接合許容差、形状/接触/材質の精度・衝突ソルバー・柔軟物/人体・破断/腐食/摩耗/環境関数・応答/性能、設計原本の実GLBと資産転送、実際の街区・ゲーム/Windows・120FPS目標は未決/未検証。特にW141/W142の限定診断を実強度や安全な実製品の製作方法の認定へ転用しない。数値は人工の比較用に限定、対象別の正しい資料と独立検証で決定する。現段階では製品受入れ44件は全件未実施。
F01/F02/F03/F09の既存設計候補と制作AUTHを維持。次はF05/F06/F10への接続で、自律・身体/自然・有限資源の設計を詰める。

固定参照：ecd3760632a7a477cdd3df983a230b6ac87e3b8d（F03/F09）、18bf602a235e64089a7b40ee8e20cda51c2e7a21（F01/F02）、W142固定3fadb6a0b528159322c16410ca8af8971d62d94c、既存docs/design/world-common-foundation-r01.md、03-things-and-places.md、world-district-country-conditions-r01/w131-assets/README.md, validation.json、world-original-production-skill-r01/README.md、world-playable-foundation-r01/w142-engine/README.md、human-liv-transfer-contract-r01/README.md、human-liv-cloth-quant-r02/README.md、livs-store-service-r01/README.md、livs-style-guide.md。今回読取・既存状態照合のみ。
