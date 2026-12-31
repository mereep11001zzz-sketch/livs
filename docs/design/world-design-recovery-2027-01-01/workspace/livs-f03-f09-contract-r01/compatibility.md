# 既存契約との接続・未確定条件

## 確認した原本
| 原本 | 固定情報・判定 | 今回 |
|---|---|---|
| WORLD101 world-contract.schema.json | blob a87c3b55caf084c3c4673dfc04279b43cf854605、18トップレベル/35定義 | 旧型変更なし、形状検査に固定原本を参照 |
| F01/F02 supplement.schema.json | 18bf602a235e64089a7b40ee8e20cda51c2e7a21、9補足型、29要求、52製品受入れ未実施、人工43/43一致 | 新補足型が旧CommitBundleManifest等を参照する。旧Readerで無視した上書き禁止 |
| WORLD130/131 | 177国基準とW108数値namespace、実寸200×160m候補、EX01、人工/静的座標照合、W131 162マーカー・201件 | 版と候補状態保持、局所座標/接続/姿勢を具体化。実ゲーム・建設・正式地理・実供給の認定なし |
| WORLD89 | blob d76e1a03748af1b1999da2a8832346267ac61bdd、172比較プロファイル、31仮条件、土地分筆1000→600+400m²、400000リン売買トレース | 地籍と権利共通化。旧候補面積/国モデルを確定しない |
| WORLD75/76/77 | 通貨138の旧172候補、MNRの額面感、世界経済/購買力比較と人工FX | 通貨別整数・口座/現金/資産負債・見積/履歴を継承。現実の通貨・価格・為替と別 |
| WORLD80/82 | 各国の統治方向、管轄・予算・税・財政候補 | 架空制度の権限/承認/実支出。国別法・税率・政治制度の具体値は不採用ではなく未確定 |

## 旧型との差分（追加提案）
旧スキーマはadditionalProperties=falseなので、旧レコードに列を勝手に追加しない。9補足型を含むF01/F02と同様に、外側の15補足レコードを別設計スキーマへ。これらは本番API名・DBスキーマの確定ではない。
| 旧型 | 足りない意味 | 補足型（候補） |
|---|---|---|
| FrameRef/Location | 動的親の並進と適用時刻・一次所在の意味、惑星版 | PlanetGeometry/FramePose/SpatialPlacement |
| DesignRef/EntityState/Location | 空間レイヤー・地籍変更・入口接続と版 | BoundaryLayer/ParcelChange/SpatialEdge |
| Rights | 共有持分量、根拠/親許可/範囲・地役や保護の関係 | RightTerms |
| EntityState/FactRef/Command | 組織の役職・同意/決定と契約版 | OrgRoleGrant/AuthorityDecision/ContractRevision |
| LedgerPosting/PostingLine/Reservation | 通貨定義、口座/保留/見積・決済索引 | CurrencyDefinition/AccountBalanceView/FundsHold/FXQuote/SettlementManifest |
| F01/F02 CommitBundle/Receipt | 空間・権利・金銭の確定を同一結果へ接続 | SettlementManifestの親確定参照 |

補足は旧EntityState.location/旧Rights/旧LedgerPostingの複製正本を作るものではない。参照した正本データと補足の版の一致を意味検査する。PlanetGeometry/FramePoseの座標の向き・直交・det/根拠、地籍の実幾何と重複、同一世界の親循環、共有持分の全件和、当事者別同意、実権、法域、資金・残高・拘束・仕訳の跨ぎ、原子性はスキーマshapeだけで検証できない。今回の人工例は限定的なローカル意味検査と算術確認、製品54ケースは未実施。
未確定：正式地理原本・177国別行政境界と地籍、候補半径の最終値、数値/物理精度の製品許容差、地形タイル/フレームの実装方式、国別法・持分/承認/管轄/通貨発行・精度・税率/為替・実経済調整・利率/商品、具体DB/認証/分散同期・物理実ゲーム・Windows・FPS。既存BODY/気候/実施設の未合格を閉じない。次の設計F04/F05/F06/F10へ接続し、実装AUTHを別に確認。

## 保存済み出典
- 18bf602a235e64089a7b40ee8e20cda51c2e7a21, 14cc36980356b5760657fc4a51b561cb4dbf3d3c（前提2固定コミット）
- docs/design/world-data-contract-r01/world-contract.schema.json（a87c3b55...）, README.md、world-production-inputs-r01/w130-contract/README.md（c5973934...）、world-district-country-conditions-r01/README.md（7d0d78b0...）
- 02-land.md（0a61ef81...）、03-things-and-places.md（afda6568...）、05-society.md（0b34bfae...）、world-land-rights-r01/README.md（d76e1a03...）、world-currencies-r01/README.md（484d86cf...）、world-economy-r01/README.md（2ab422ab...）、world-governance-r01/README.md（127356f4...）、world-fiscal-r01/README.md（b3cdbd5f...）
- 既存開発枝または固定版から正本を取得。原本Git blobを控え、今回の比較候補をより古い世界データに上書きしない。
