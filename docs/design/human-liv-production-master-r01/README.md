# LIVS｜ヒトリヴ設計資料集・統合正本 R01（制作準備版）

2026-12-24 JST。**この入口から全部をたどる。** 体験・身体・造形・図・技術・実行・合格について、散在する資料を18対象と115の人生仕様で結び直す。編集原本・動画・実機の未完成部分を図の枚数で補ったことにしない。この版は制作準備版であり、完成や正式採用、Codex Cloudの本制作開始を宣言しない。

固定根拠 `9772962d990e9795413408848a17121dc6cf2e77`。この版の [実ファイル台帳](input-file-manifest.csv) は元の固定コミットに対する取得記録。設計資料・リンク・参照資料を 312 ファイル取得した（UTF-8 231、PNG先頭 74、JPEG先頭 5、他バイナリ 2）。原画のGit blob SHAは `c9d777bff939f41ff35353ca043510a573b4aaa0`。ここでの取得はGitHub connectorの本文/バイナリと形式先頭の確認であり、新規画像検版、画像全画素の読み直し、Blender再実行ではない。台帳は履歴や不合格候補を含み、ファイルの存在が採用・再現の合格を意味しない。

## 1. 体験と作風、優先順位

- [序章の44項目](../01-experience.md)：一人のリヴとして生きる。既存世界、国/大陸/海、現代に近い架空世界、世界共通ルール。暦4か月×14日、現実約2時間で1日。自分で操作し、任せることもできる。人格・身体・経験・環境から結果と行動差が自然に出る。ゲーム内の時間と操作する時間を分ける。世界設定・複数人・引継ぎの既決事項を維持。
- [人生115項目・9領域](../human-liv-life-integration-r01/README.md) と [詳細決定正本](../01-human-liv-life-foundations.md)：UIレビュー案 F02–04 を最終形としない。[HD01–22](../01-human-liv.md) 、[HM01–06](../01-human-liv-measurement-spec.md) を一緒に用いる。
- [作風](../01-human-liv-style-guide.md)：Bの顔/身体/肌、Aの細い毛流れ・写実寄り、布はわずかに写実寄り。左側採用原画は変更禁止。原画が髪と衣服で隠している体表/頭皮、真横と背面/上下面は原画だけでは確定できない。髪なし図・独立生成四面は補完案。実物の同一投影とは別。
- 既存/第三者完成モデルの流用はしない。M01/F01は新しい空の制作原本、手作業の局所補正もノード・スクリプト・原本として保存。外部技術は必要に応じ、資料とコード/モデル/重みのライセンスを分けて利用可否を決める。過去の試作/CC0土台候補は制作入力ではない。
- [共通制作仕様](../production-standard.md)、[全18Vの図版対応](../human-liv-projection-contract-r01/visual-crosswalk.csv) と [合否台帳](../human-liv-integration-r01/completion-matrix.csv) を参照する。図・数値・技術・ゲーム要素の完成判定はこの4つを同じ入力版にひも付ける。

## 2. 18対象の図・データ・不足
画像は**採用原画のみ最終採用**。残りは旧/補完候補、一次資料の数値図、非人体/人工フィクスチャ、UIレビュー案。実3Dの図版が無いものは第3節G1〜G3で新規作る。ここでは既存の証拠を改変しない。

### SA01｜原画の固定（V-B01 / V-H01 / V-D01 / V-Q01）

- 現行証拠：原画のみ正式採用済み。 [詳細資料](../human-liv-adult-reference-r02/original-concept.png)。
- 使用方法：原画のblob・作風の系譜を固定。B顔/身体/肌・A髪。
- 入力：[README.md](../human-liv-style-alignment-r01/README.md)。
- **未達の実物証拠**：原画自体は採用済み。補完と3Dの採否を混同しない。

![SA01 original-concept.png（原画を除き比較・模式・検査用）](../human-liv-adult-reference-r02/original-concept.png)

### SA02｜全身・顔の基準（V-B01 / V-H01 / V-D01 / V-Q01）

- 現行証拠：原画82点/欠測12・非人体投影校正30点/18試験・既存四面輪郭2028行/10検査・補完の正背面差確認。 [詳細資料](../human-liv-silhouette-audit-r02/README.md)。
- 使用方法：MとFは独立造形。原画観測70項目・遮蔽12項目、四面候補の矛盾を未確定入力として保持。
- 入力：[landmarks.csv](../human-liv-face-identity-r04/landmarks.csv)、[metrics.csv](../human-liv-face-identity-r04/metrics.csv)、[bands.csv](../human-liv-silhouette-audit-r02/bands.csv)。
- **未達の実物証拠**：成人男女それぞれ自然立位/Aポーズ、髪なし/あり、四面・上下面・原画角・局所寄り。全寸法と投影カメラ・誤差台帳。

![SA02 M01-silhouette-review.png（原画を除き比較・模式・検査用）](../human-liv-silhouette-audit-r02/M01-silhouette-review.png)

![SA02 F01-silhouette-review.png（原画を除き比較・模式・検査用）](../human-liv-silhouette-audit-r02/F01-silhouette-review.png)

![SA02 M01-identity-overlay.png（原画を除き比較・模式・検査用）](../human-liv-face-identity-r04/M01-identity-overlay.png)

![SA02 F01-identity-overlay.png（原画を除き比較・模式・検査用）](../human-liv-face-identity-r04/F01-identity-overlay.png)

### SA03｜頭蓋・顎・顔骨格（V-L01 / V-H01 / V-Q01）

- 現行証拠：構造候補。 [詳細資料](../human-liv-cranial-r02/README.md)。
- 使用方法：頭蓋33構造の定義候補、元の顔面比率を維持。
- 入力：[cranial-landmarks.csv](../human-liv-cranial-r02/cranial-landmarks.csv)。
- **未達の実物証拠**：男女同一原本の骨格四面/断面・顔面軟部との重ね合わせ・頭蓋底と顎支点。

![SA03 M01-cranial-r02.png（原画を除き比較・模式・検査用）](../human-liv-cranial-r02/M01-cranial-r02.png)

![SA03 F01-cranial-r02.png（原画を除き比較・模式・検査用）](../human-liv-cranial-r02/F01-cranial-r02.png)

### SA04｜頭部断面・感覚器・顎（V-L04 / V-L05 / V-H01 / V-H02 / V-Q01）

- 現行証拠：眼球/眼窩28・顎36・瞬目11・鼻腔6・外耳道24・中耳8・内耳16量・人工断面/顎/瞬目20数理検査。 [詳細資料](../human-liv-head-quant-r02/README.md)。
- 使用方法：眼鼻口耳・顎の原著測定、人工断面・動作は校正。
- 入力：[head-detail-tests.csv](../human-liv-head-quant-r02/head-detail-tests.csv)、[section-fixture.json](../human-liv-head-quant-r02/section-fixture.json)。
- **未達の実物証拠**：同一人体で眼球/まぶた、鼻腔/口腔/歯、耳介/外耳道の正確な配置・断面・瞬目/咀嚼/発話。

![SA04 eye-section-fixture.png（原画を除き比較・模式・検査用）](../human-liv-head-quant-r02/eye-section-fixture.png)

![SA04 jaw-motion-fixture.png（原画を除き比較・模式・検査用）](../human-liv-head-quant-r02/jaw-motion-fixture.png)

![SA04 nose-ear-reference.png（原画を除き比較・模式・検査用）](../human-liv-head-quant-r02/nose-ear-reference.png)

### SA05｜顔面筋・脂肪・表情（V-L02 / V-L03 / V-H01 / V-H02 / V-Q01）

- 現行証拠：部位別皮膚厚・表皮真皮・耳14量・局所接続契約。 [詳細資料](../human-liv-skin-quant-r02/README.md)。
- 使用方法：顔面動作と中立形状を分離、同一3D候補は未作成。
- 入力：[facial-actuator-ledger.csv](../human-liv-face-layers-r01/facial-actuator-ledger.csv)、[facial-state-tests.csv](../human-liv-face-layers-r01/facial-state-tests.csv)、[local-contract.csv](../human-liv-face-identity-r04/local-contract.csv)。
- **未達の実物証拠**：髪なし中立顔、皮膚・筋・脂肪層、主要表情・複合・瞬目・視線・発話を同じ顔で連続比較。

![SA05 M01-facial-layers-r01.png（原画を除き比較・模式・検査用）](../human-liv-face-layers-r01/M01-facial-layers-r01.png)

![SA05 F01-facial-layers-r01.png（原画を除き比較・模式・検査用）](../human-liv-face-layers-r01/F01-facial-layers-r01.png)

![SA05 facial-control-map.png（原画を除き比較・模式・検査用）](../human-liv-face-layers-r01/facial-control-map.png)

### SA06｜全身骨格（V-B01 / V-B03 / V-L01 / V-M01 / V-D01 / V-Q01）

- 現行証拠：旧仮座標対体表8点・断面15部位・公開統計比較と非人体の投影校正。 [詳細資料](../human-liv-coordinate-audit-r01/README.md)。
- 使用方法：旧骨点は仮値、体表との定義差。
- 入力：[joint-centers.csv](../human-liv-skeleton-r01/joint-centers.csv)、[segment-dimensions.csv](../human-liv-skeleton-r01/segment-dimensions.csv)、[section-plan.csv](../human-liv-coordinate-audit-r01/section-plan.csv)。
- **未達の実物証拠**：骨単体・全身四面/関節中心実寸、接続軸と骨端、同一個体Aポーズ・可動域。

![SA06 surface-bone-review.png（原画を除き比較・模式・検査用）](../human-liv-coordinate-audit-r01/surface-bone-review.png)

![SA06 M01-skeleton-map-r01.png（原画を除き比較・模式・検査用）](../human-liv-skeleton-r01/M01-skeleton-map-r01.png)

![SA06 F01-skeleton-map-r01.png（原画を除き比較・模式・検査用）](../human-liv-skeleton-r01/F01-skeleton-map-r01.png)

### SA07｜胴骨格（V-B03 / V-L01 / V-E01 / V-Q01）

- 現行証拠：肋骨108形状/方向量・呼吸16行・脊柱骨盤18行・腰椎区間30行・股関節6比較・肩鎖3回転・数理19件。 [詳細資料](../human-liv-torso-quant-r02/README.md)。
- 使用方法：肋骨の長さ・角度・呼吸、脊柱/骨盤/肩帯の統計参照。
- 入力：[rib-shape-parameters.csv](../human-liv-torso-quant-r02/rib-shape-parameters.csv)、[torso-production-tests.csv](../human-liv-torso-quant-r02/torso-production-tests.csv)。
- **未達の実物証拠**：12レベル・左右・椎骨・骨盤/肩帯、呼吸と座位/立位・断面の実測。

![SA07 rib-shape.png（原画を除き比較・模式・検査用）](../human-liv-torso-quant-r02/rib-shape.png)

![SA07 rib-breathing.png（原画を除き比較・模式・検査用）](../human-liv-torso-quant-r02/rib-breathing.png)

![SA07 spine-postures.png（原画を除き比較・模式・検査用）](../human-liv-torso-quant-r02/spine-postures.png)

### SA08｜上肢・手・指（V-B03 / V-L01 / V-E01 / V-M01 / V-Q01）

- 現行証拠：手26項目男女52行・機能角9行・旧仮骨格差10・人工把持。 [詳細資料](../human-liv-hand-foot-quant-r02/README.md)。
- 使用方法：掌と手背の親指左右差を候補図から採用しない。
- 入力：[hand-aist.csv](../human-liv-hand-foot-quant-r02/hand-aist.csv)、[hand-rom.csv](../human-liv-hand-foot-quant-r02/hand-rom.csv)、[limb-contract.csv](../human-liv-hand-foot-quant-r02/limb-contract.csv)。
- **未達の実物証拠**：左右の骨関節・手掌/手背/側面・全指・断面・把持/離す・個体差を同一原本で確認。

![SA08 hand-foot-measurements.png（原画を除き比較・模式・検査用）](../human-liv-hand-foot-quant-r02/hand-foot-measurements.png)

![SA08 contact-fixture.png（原画を除き比較・模式・検査用）](../human-liv-hand-foot-quant-r02/contact-fixture.png)

### SA09｜下肢・足（V-B03 / V-L01 / V-E01 / V-M01 / V-Q01）

- 現行証拠：座位立位2研究19行・人工圧力と支持/圧中心数理。 [詳細資料](../human-liv-hand-foot-quant-r02/README.md)。
- 使用方法：座位立位の計測と人工荷重の根拠。
- 入力：[foot-load-change.csv](../human-liv-hand-foot-quant-r02/foot-load-change.csv)、[tests.csv](../human-liv-hand-foot-quant-r02/tests.csv)。
- **未達の実物証拠**：左右の骨端、足裏・足背・足指・足弓・荷重分布と歩行・階段の動画。

![SA09 contact-fixture.png（原画を除き比較・模式・検査用）](../human-liv-hand-foot-quant-r02/contact-fixture.png)

### SA10｜筋・腱・筋膜（V-B04 / V-L02 / V-M01 / V-D01 / V-Q01）

- 現行証拠：既存71筋群・付着20契約・実測28項目MU16群・人工荷重68行と数理21件。 [詳細資料](../human-liv-muscle-quant-r02/README.md)。
- 使用方法：筋71群の経路と接続20契約、PCSA/線維長は参照、外形筋肉と筋力は別。
- 入力：[ward-table3.csv](../human-liv-muscle-quant-r02/ward-table3.csv)、[interfaces.tsv](../human-liv-attachment-r01/interfaces.tsv)、[production-tests.csv](../human-liv-muscle-quant-r02/production-tests.csv)。
- **未達の実物証拠**：深層浅層・筋腹・筋膜・腱の実位置/経路・付着面・荷重/疲労/成長での体積と体表連動。

![SA10 architecture-review.png（原画を除き比較・模式・検査用）](../human-liv-muscle-quant-r02/architecture-review.png)

![SA10 force-review.png（原画を除き比較・模式・検査用）](../human-liv-muscle-quant-r02/force-review.png)

![SA10 connection-review.png（原画を除き比較・模式・検査用）](../human-liv-attachment-r01/connection-review.png)

### SA11｜脂肪・支持組織（V-B04 / V-L03 / V-D01 / V-Q01）

- 現行証拠：39領域候補・7数値台帳・人工断面10検査。 [詳細資料](../human-liv-fat-quant-r02/README.md)。
- 使用方法：総量/分布・浅深層・重力の別入力。
- 入力：[sat-local.csv](../human-liv-fat-quant-r02/sat-local.csv)、[trunk-volume.csv](../human-liv-fat-quant-r02/trunk-volume.csv)、[tests.csv](../human-liv-fat-quant-r02/tests.csv)。
- **未達の実物証拠**：実同一個体の断面ごとの厚み・領域体積・支持と体型/動作変化、重複なしの質量収支。

![SA11 fat-distribution-review.png（原画を除き比較・模式・検査用）](../human-liv-fat-quant-r02/fat-distribution-review.png)

![SA11 fat-volume-fixture.png（原画を除き比較・模式・検査用）](../human-liv-fat-quant-r02/fat-volume-fixture.png)

### SA12｜皮膚・材質（V-L03 / V-H03 / V-Q01）

- 現行証拠：45領域候補・23位置/男女層/年齢/7群の測定参考・数理5件。 [詳細資料](../human-liv-skin-quant-r02/README.md)。
- 使用方法：皮膚厚、表皮/真皮、局所年齢差、B肌の作風は別。
- 入力：[skin-facial-layers.csv](../human-liv-skin-quant-r02/skin-facial-layers.csv)、[skin-body-groups.csv](../human-liv-skin-quant-r02/skin-body-groups.csv)、[tests.csv](../human-liv-skin-quant-r02/tests.csv)。
- **未達の実物証拠**：灰色とB肌を同一形状で比較し、肌色・面・微細質感/年齢・接触・張り・支持・シェーダーノードを確認。

![SA12 skin-thickness-comparison.png（原画を除き比較・模式・検査用）](../human-liv-skin-quant-r02/skin-thickness-comparison.png)

![SA12 ear-reference.png（原画を除き比較・模式・検査用）](../human-liv-skin-quant-r02/ear-reference.png)

### SA13｜器官・神経・血管（V-L04 / V-L05 / V-Q01）

- 現行証拠：41構造・器官容積/位置・29血管神経経路・感覚11領域・数理24件。 [詳細資料](../human-liv-organ-volume-r02/README.md)。
- 使用方法：41構造・29経路・神経血管ポート・感覚と機能参照。
- 入力：[organ-constraints.tsv](../human-liv-organ-volume-r02/organ-constraints.tsv)、[path-contracts.csv](../human-liv-neurovascular-r02/path-contracts.csv)、[tests.csv](../human-liv-neurovascular-r02/tests.csv)。
- **未達の実物証拠**：器官位置/支持、同じ3Dの閉断面・容量、経路/接続と機能・動作/状態/UI。

![SA13 volume-review.png（原画を除き比較・模式・検査用）](../human-liv-organ-volume-r02/volume-review.png)

![SA13 section-domains.png（原画を除き比較・模式・検査用）](../human-liv-organ-volume-r02/section-domains.png)

![SA13 sense-circulation-review.png（原画を除き比較・模式・検査用）](../human-liv-neurovascular-r02/sense-circulation-review.png)

### SA14｜髪・体毛（V-H03 / V-Q01）

- 現行証拠：部位成長/4域密度毛径・周期・区間15数理検査。 [詳細資料](../human-liv-hair-quant-r02/README.md)。
- 使用方法：Aの細い流れ、密度・長さ・自然毛質・施術区間・周期を独立。
- 入力：[scalp.csv](../human-liv-hair-quant-r02/scalp.csv)、[growth.csv](../human-liv-hair-quant-r02/growth.csv)、[tests.csv](../human-liv-hair-quant-r02/tests.csv)。
- **未達の実物証拠**：頭皮から毛根の図/毛方向・カット/カラー/パーマ/再成長/揺れ、体毛・手入れ実材質・実時間保存。

![SA14 hair-measurements.png（原画を除き比較・模式・検査用）](../human-liv-hair-quant-r02/hair-measurements.png)

![SA14 hair-state-fixture.png（原画を除き比較・模式・検査用）](../human-liv-hair-quant-r02/hair-state-fixture.png)

![SA14 hair-style-draft.png（原画を除き比較・模式・検査用）](../human-liv-variants-r01/hair-style-draft.png)

### SA15｜下着・衣服・装身具（V-W01 / V-Q01）

- 現行証拠：9試料/別試験5例・人工型紙/状態13数理検査。 [詳細資料](../human-liv-cloth-quant-r02/README.md)。
- 使用方法：成人男性パンツ、女性ブラとパンツ。服とは別の身体と型紙。自由設計を別記録。
- 入力：[tests.csv](../human-liv-cloth-quant-r02/tests.csv)。
- **未達の実物証拠**：男女基準の下着と外衣の実型紙/縫目・着脱・サイズ/体型/布物理・接触、制作/修理/保存。

![SA15 cloth-measurements.png（原画を除き比較・模式・検査用）](../human-liv-cloth-quant-r02/cloth-measurements.png)

![SA15 cloth-pattern-fixture.png（原画を除き比較・模式・検査用）](../human-liv-cloth-quant-r02/cloth-pattern-fixture.png)

![SA15 clothing-style-draft.png（原画を除き比較・模式・検査用）](../human-liv-variants-r01/clothing-style-draft.png)

### SA16｜年齢7段階（V-B02 / V-B03 / V-D01 / V-Q01）

- 現行証拠：WHO体長/頭囲・NHANES年齢寸法・7段階契約・数理15検査。 [詳細資料](../human-liv-age-quant-r02/README.md)。
- 使用方法：乳児から高齢期まで年齢別計測・発達段階、成人の一律縮小は禁止。
- 入力：[stage-contract.csv](../human-liv-age-quant-r02/stage-contract.csv)、[tests.csv](../human-liv-age-quant-r02/tests.csv)。
- **未達の実物証拠**：年齢相応の着衣を使った同一ID七段階の全身/頭/手足四面・寸法・機能・連続成長・年齢差。

![SA16 growth-evidence.png（原画を除き比較・模式・検査用）](../human-liv-age-quant-r02/growth-evidence.png)

![SA16 lifespan-style-draft.png（原画を除き比較・模式・検査用）](../human-liv-variants-r01/lifespan-style-draft.png)

### SA17｜身体・個体差（V-B02 / V-B03 / V-B04 / V-W01 / V-D01 / V-Q01）

- 現行証拠：NHANES完全ケース1933人の統計報告300行・相関400行・人工同質量の数理16件。 [詳細資料](../human-liv-variation-quant-r02/README.md)。
- 使用方法：統計報告だけを参照し、単軸・複合差、左右差・新規個体を独立。
- 入力：[weighted-summary.csv](../human-liv-variation-quant-r02/weighted-summary.csv)、[variant-production-tests.csv](../human-liv-variation-quant-r02/variant-production-tests.csv)。
- **未達の実物証拠**：成人男女の独立見本に加え、体格差/同体重別分布/同体型別能力/個体・家族の比較・動作・保存。

![SA17 conditional-composition.png（原画を除き比較・模式・検査用）](../human-liv-variation-quant-r02/conditional-composition.png)

![SA17 regional-mass-fixture.png（原画を除き比較・模式・検査用）](../human-liv-variation-quant-r02/regional-mass-fixture.png)

### SA18｜全人生・独自エンジン（V-M01 / V-D01 / V-U01 / V-Q01）

- 現行証拠：人生115/9領域・行動人工31試験・非人体GLB12件/公式形式エラー0・現行ローダー6受理6拒否・17検査。 [詳細資料](../human-liv-transfer-contract-r01/README.md)。
- 使用方法：実行契約と現行loaderの6受理/6拒否を確認。UIは案。
- 入力：[production-fields.csv](../human-liv-action-contract-r01/production-fields.csv)、[production-tests.csv](../human-liv-action-contract-r01/production-tests.csv)、[feature-matrix.csv](../human-liv-transfer-contract-r01/feature-matrix.csv)、[production-tests.csv](../human-liv-transfer-contract-r01/production-tests.csv)。
- **未達の実物証拠**：独自エンジンの同版実ゲーム、HP/スタミナ等のUI・身体/接触/学習/会話/暮らし/世界/保存・Windows.exe・性能実測。

![SA18 action-review.png（原画を除き比較・模式・検査用）](../human-liv-action-contract-r01/action-review.png)

![SA18 transfer-review.png（原画を除き比較・模式・検査用）](../human-liv-transfer-contract-r01/transfer-review.png)

![SA18 human-state-ui-r02.png（原画を除き比較・模式・検査用）](../assets/human-state-ui-r02.png)


## 3. 全工程の制作ゲート
| ゲート | 実行担当・方法 | 合格の証明（前工程の代用禁止） | 現状 |
|---|---|---|---|
| G0 基準登録 | アートディレクション・資料調査：原画/既決事項/権利/単位/版を固定 | 原画の同一性、採否区分、18SA・18V・HL-F01–115・条件の相互参照 | 原画・方針・索引は保存済。UI案は未確定 |
| G1 造形用入力 | 造形/解剖/数値設計：見える点・遮蔽・推定・実測を独立、各形状・寸法・接続の仕様と許容範囲を決める | 原画照合図・髪なし四面/左右別・上下面・局所・断面・全寸法台帳・年齢/個体差比較・素材、同一の縮尺/記述。推定補完は提案根拠と不確かさを記録、矛盾が無いことを検査 | 一次測定と校正技術は保存。全個体形状/真の4面・多数の寸法値は未確定 |
| G2 造形実体 | Blender MCP / Python / Geometry Nodes、独立Gray造形・内部組織・パーツ・形状補正 | 別プロセス開き直し・同版で全図を出す。中立灰色と採用作風、耳根/まぶた/頬/顎/指/全身・内部断面の一致、位相/寸法/部位質量、非貫通、生成再現、原画未観測部補完の記録 | **未合格。人体制作未開始（過去候補は不採用）** |
| G3 動く身体 | 骨格/リグ/物理/シェーディング担当：解剖骨格→変形ボーン→制御リグ。筋・支持・皮膚、毛/服・シェーダー・接点の連動 | 左右・重心/接触と体格変化、瞬目・発話・自然動作・材質・髪/布物理・体調変化を同原本/版、測定値と正常/境界/失敗動画で照合 | 校正と数理のみ。人体・材質・運動物理は未合格 |
| G4 転送・独自エンジン | ランタイム・描画・アセット担当：GLB/関連データ・変換・シェーダー。ロードと描画/変形/音声/物理を独立 | 公式形式検査、同スキン/モーフ/材質/クリップの読込→描画→接触。同版数値とカメラでBlenderと実ゲーム比較。出力を改変しただけで合格にしない | 非人体12 GLB、現行ローダー6受理/6拒否。PBR追加量の欠落も未対応。Runtime/Windows未実施 |
| G5 人生の実装 | 人格/行動/世界/社会/UI/音声/ネット/セーブ担当：個体・環境・知覚・目的・身体・結果を同じ因果契約で扱う | 9領域すべてのゲーム実行証拠。115仕様を各1以上の実ゲーム試験へ紐付け、同一条件と独立差分、未知の対象/失敗/学習、再起動/遠距離/複数人で照合 | 115方針、人工行動契約は保存。実世界/生活/操作は未合格 |
| G6 最終統合 | QA独立検証・リリース担当：Codex Cloudで再現、実ゲーム起動、Windows.exe | 固定ソース・原本・依存版・ビルド・ゲーム画像動画・ログ・セーブ・入力割当・性能・実行機の記録。実機確認と正式採否は別 | 未実施。GPU/性能の保証なし |

**設計の完成**は G0/G1 の必要画像・確定入力・接続・実装手順・測定定義・試験閾値が揃い、残りのゲートで何を合格とするか第三者が再現できること。原画で見えない箇所を正確な実寸だと断言しない。数学上単一の3Dが決まらないため、提案寸法の補完に制作検証が必要。G1の補完画像は方針確認用、G2で同一3Dにした正投影/断面は実物証拠。設計内で実体の確認が必要なら、具体的に暫定造形・検証の範囲を明示して扱い、正式制作の合格とは分ける。

## 4. 数値・技術・データの強制契約

- 自然立位：成人 M01 1800mm / F01 1700mm。個体の寸法を一律均すことは禁止。これ以外の骨点・局所寸法・質量と体積は未確定。原画上の外形幅を肩峰間/骨幅に転用しない。[測定仕様](../01-human-liv-measurement-spec.md)、[人体計測](../human-liv-anthropometry-r01/README.md)、[接続台帳](../human-liv-attachment-r01/README.md)。
- 設計 +X=解剖学的右、+Y=前、+Z=上。mm↔mを明記、足底基準、姿勢別カメラ統一。[投影契約](../human-liv-projection-contract-r01/README.md) に6方向・検査法・同一原本・マーカー校正（0.1641px、18/18）。fixture閾値を人体の外観許容値にしない。
- 編集可能.blend、生成レシピ＋依存版、シード・補正、部位ID・寸法・位置・ポーズ・投影・状態・データ版と元ソースを新規保存。出力先を空にして2回生成、入力1つを変えた対照、同一版を再読込し以前の合格を退行させない。[制作ツール](../../../tools/cloud/art_workflow.md)。
- GLBの軸は変換を実測。非人体校正のBlender出力は (x,z,-y)、LIVS正規向き候補 (-x,z,y) で軸を合わせる。メッシュだけ通ってもMorph/Texture/Clip/Alphaは現行未対応。PBR参照量も保持確認。[転送契約](../human-liv-transfer-contract-r01/README.md) の6拒否を放置した状態を「ゲームで使える」と呼ばない。
- 世界の事実、個体の知覚・信念・記憶・個性・感情、操作権、身体状態・能力、目的、対象の実際の機能、行動と結果を分離。物理的な接触と選択の記録は[共通行動契約](../human-liv-action-contract-r01/README.md) の12記録。直接操作/委任/自律で同じ法則を通す。未知の一般道具は既存の機能記述と条件から試行/失敗/学習、新原理や未実装条件を無制限に保証しない。
- 制作後の合格条件は、形状・材質・操作・生理・人格・社会・保存・性能を別に判定。測定単位、必要な値の範囲、物理量保存・衝突/貫通の許容、品質比較、個体差と基準の差、正常・境界・明示的失敗、再現・回帰の具体閾値は各証拠表に固定する。閾値未決なら試験を合格扱いしない。

## 5. 9領域を実際のゲームに接続する

各F-IDの独立試験詳細は115項目索引を根拠とし、下記共通シナリオを使う（同じ体験で連続して証明する。実ゲーム未実施）。
| H | 検証シナリオ | 必要な画面・動画・データ（まだ未完成） |
|---|---|---|
| H01 | 食事・睡眠・運動・衛生・安全な日常負傷/回復 | 身体状態・本人の症状、診察で初めて得る情報、身体の内部/外見・成長過程グラフ |
| H02 | 初期候補選び、外観微調整、年齢と家族、次の人生 | 質問→候補/ランダム→微調整→開始。7段階の変化、人生記録と継承の画面 |
| H03 | 同一身体で性格のみ異なる対照、関係/記憶/目標 | 自分の気分・理由・相手への感情、他者の推測の不確かさ、会話と関係記録 |
| H04 | 未知の一般道具、試行/学び、創作・別世界で再制作 | 機能推測/実行・結果、技能前後、設計図→素材/設備/技能→制作/不成立 |
| H05 | 直接/委任、歩行・把持・協力・時間省略 | 目的と操作、接地・把持位置、身体条件の別、同時行動、途中中断、マルチ同意 |
| H06 | 髪・衣服・外見の自由編集、施術/再成長・手入れ | 編集前後、材料・技能・時間・寸法、着用・施術・状態変化、失敗と手直し |
| H07 | 感覚・発話・言語・距離や遮蔽による理解差 | 声と口元の対応、字幕、未習得語、通訳、認識と推測、音と身体反応 |
| H08 | 家庭・学習・仕事・家計・住まい・社会活動 | 一日の予定・費用・施設・働き方、資格と実能力、社会の変化と記録 |
| H09 | 実行操作切替、オフライン/二人/専用サーバー、管理隔離 | 採用方向の共通顔マーク、HP/スタミナ下中央、管理と通常人生、セーブ/復旧・権限/ログ。UIの最終レイアウトはレビュー別 |
 
## 6. 実行前の欠落と順番

最優先の欠落は（a）原画に整合する独立成人男女の補完形状・寸法と同一3Dでの根拠、（b）UI/操作の実体験を全画面でつないだ図版、（c）現行独自エンジンに欠ける転送/描画/自然動作機能、（d）115人生仕様別の実行証拠。工程はG1の未確定図・数値とG5のUI/データ仕様を前に進め、G2/G3の独立造形の検証は正式制作と区別。エンジン機能は必要な作品の描画・物理から逆算し、G4の現行失敗を最初に取り除く。G5/G6は残りの要素を追加するたびに同一ゲームで確認し、通過済みゲートの回帰確認を続ける。一室は検証候補であり、ゲーム全体や初回発売範囲の代替としない。

Codex Cloud制作は最終的に Persistent（モデリング）で担当の作業境界を守り、実際のMCP実行・スペック・CPU/GPU・依存取得・ビルド・動作を確認する。検査を実行できない状態は未実施として保存。Windows用同一版.exeと必要データを実際に起動・確認できる状態にして、Dドライブの既存の作業を圧迫しない更新方式・セーブ分離を維持。未承認の有料環境は使わない。

**この統合正本の合格状態**：115方針の整理・18SA/18Vの対応と保存ファイルの取得確認。SA01の原画だけ正式採用。SA02〜18の人体3D/GAME合格なし。設計の不足を次工程に隠さない。制作前に必須図・局所寸法・具体条件を追加しこの版の入口に統合する。

## 7. 03:56 生活・会話・身体・人生UIの詳細 R03
[V-U01/SA18の5画面・17表示入力契約・18/18人工投影試験・16実ゲーム試験](../human-liv-ui-contract-r03/README.md) を追加。HP/スタミナ固定、本人対相手の感情、身体左右と未測定/未知原因、人生年表、重要状態通知。元のコンセプト背景を参照したモックであり、正式採用UI・実ゲーム・実人体ではない。残る候補選定・髪服編集・その他の操作/UIは次工程。

![4画面の概観](../human-liv-ui-contract-r03/overview.jpg)

## 8. 04:10 四面候補と仮骨点の共通拘束検査
[位置拘束R01](../human-liv-joint-projection-r01/README.md) は旧3D座標候補28点×2を整列済み4面のマスクへ投影。前後/左右の面組ごとに1つの共通横移動だけで比較し、M01 28/28・F01 27/28（必要条件のみ）。F01の顎関節2点の横範囲が両立せず、旧仮高を+4mm変えた感度検査で共通横候補が出現。人体の値を確定せず、図版の不一致を新規同一3Dと局所寸法・断面で解決すべきことを記録。17/17人工検査。実人体・ゲーム未合格。

![顎関節の不一致と数値感度](../human-liv-joint-projection-r01/F01-jaw-conflict.png)

## 9. 04:25 人生開始・候補選び・継承UI R01
[人生開始契約R01](../human-liv-entry-ui-r01/README.md) に既存／新規人生、質問/一覧/ランダム、複数候補比較、本人を維持する初期調整、世界と整合した過去、人生の節目、選択競合の7画面と13データ種、28/28人工検査、18実ゲーム検査を保存。仮アイコンは造形原本ではない。候補数・重み・微調整限界などの細目は未決、実ゲーム・マルチ・人体は未合格。

![候補選択の具体画面](../human-liv-entry-ui-r01/03-candidates.png)

## 10. 04:41 身だしなみ・衣服・創作 UI R01
[美容・髪区間・衣服型紙・試着/手入れ・設計共有・外見レイヤーの6画面](../human-liv-craft-ui-r01/README.md)、14データ契約、30/30人工検査・20実ゲーム検査を追加。仕様とプレビュー・実行結果は分離し、別世界では設計のみを受け取り世界内資源から制作。画像は独立生成候補の参考切り出し・実ゲーム未実装。人体/髪/布/実ゲーム/UIは未合格。

![髪の編集](../human-liv-craft-ui-r01/01-hair.jpg)

![衣服設計](../human-liv-craft-ui-r01/03-pattern.jpg)

## 11. 04:55 会話・言語・音声と知覚 R01
[音声/言語契約](../human-liv-communication-r01/README.md)：公式技術9候補、OpenAL Soft 1.24.2で非ゲーム人工音8出力/10検査・再実行WAVハッシュ全一致。14データ契約・28/28人工会話/知識/権限検査・21実ゲーム試験。実音声STT/TTS・自然言語生成/学習・実ゲーム・人体の発話は未合格。聞こえた内容・理解した内容・翻訳・世界の事実を分離する。

![会話・言語UI](../human-liv-communication-r01/language-ui.png)

## 12. 05:08 個体別の目的動作・接触の数値検証 R01
[動作制御契約と実測](../human-liv-motion-control-r01/README.md)：MuJoCo 3.3.7の独立試験・自作非人体2関節治具。10力学実行＋7範囲外拒否、19/19試験、2010出力点、別起動全9出力一致。身体寸法と力を別に変更する対照、および関節角の使い回しが失敗する対照、固定パッド接触。14データ契約・20実ゲーム試験を追加。数理上の到達はゲーム動作成功ではない。人体・学習・独自ランタイムの実装は未合格。

![動作制御比較](../human-liv-motion-control-r01/motion-evidence.png)

## 13. 05:24 技能と経験の応用・再習得 R01
[学習契約と数値試験](../human-liv-learning-r01/README.md)：非人体ばね付きスライダー、32乱数種1248行・39集計・17/17検査、別実行全4内容一致。未見目標・既知類似機構の転用・誤転用抑止、力不足、90日非使用と再習得、人生間の技能隔離を対照。18データ契約と22実ゲーム試験。人工の学習率・減衰・類似重みは採用値ではなく、人体・実ゲーム未合格。

![学習比較](../human-liv-learning-r01/learning-evidence.png)

## 14. 05:24 個人と共同家計の選択
本人決定 HL-F101：個人資産と共同家計を分離し、本人同士の合意で管理方法を選ぶ。生活・仕事・家族のデータ・UI・ゲーム試験へ接続する。実ゲーム未実施。

## 15. 05:37 家庭・仕事・共同家計の取引契約 R01
[家計と社会生活の設計](../human-liv-social-ledger-r01/README.md)：HL-F101を分離帳簿/合意/権限/表示へ接続。SQLite実計算40/40、反復10/10で全40検査と残高一致。競合・重複・中断ロールバック・バックアップ・閲覧投影。19データ契約・24実ゲーム試験・UI3画面候補。実ゲーム・正式制度・家庭役割の回答待ちは別。

![架空家計UI](../human-liv-social-ledger-r01/household-ui.png)

## 16. 05:50 全115方針の受入れ台帳 R01
[個別比較・期待結果・必要証拠・未達理由](../human-liv-game-acceptance-r01/README.md) をHL-F01〜115に一対一に割当。115/115割当、0/115実ゲーム合格。9領域の既存設計証拠と18SA・7ゲートを接続し、試験前に実際の入力/版/数値閾値を確定する。人体・ゲームの合格は変更しない。

![受入れ範囲](../human-liv-game-acceptance-r01/coverage.svg)

## 17. 05:53 家庭内役割分担
本人決定 HL-F102：各リヴの能力・体調・予定・意思から相談して分担し、状況によって変更。家計/役割/行動契約・支援・生活時間へ接続する。実ゲーム未実施。

## 18. 06:06 家庭の役割分担・予定・合意 R01
[家庭分担の実計算](../human-liv-household-allocation-r01/README.md)：HL-F102を9対照で実計算、25,201組の独立総当たりと最小値一致、35/35・別起動4出力一致。体調・意思・予定・予算・支援同意を分離、未充足と再相談、完了済み行為の維持。16データ契約/20実ゲーム試験/6条件比較図。ゲームの採用値・本制作は未合格。

![家庭分担の結果表示案](../human-liv-household-allocation-r01/allocation-ui.png)

## 19. 06:07 報酬・契約交渉
本人決定 HL-F103：仕事内容・技能・需要・資金による報酬と双方の条件交渉。提示/合意/実行/債務/支払いを分離して取引・技能・生活へ接続する。具体式・実ゲーム未確定。

## 20. 06:08 応募・採用・独立
本人決定 HL-F104：求人・応募・面談・実績・双方の希望を経て採用/依頼成立。リヴ自身から営業・独立も可能。資格・技能・条件・意思・公開情報を分ける。実ゲーム未実施。

## 21. 06:15 店舗・事業の自己管理と委任
本人決定 HL-F105：資金・仕入れ・制作・価格・雇用・設備・営業を直接または他者と合意した委任で管理する。資源と実行・権限を区別し、実ゲームでの成立は未合格。

## 22. 06:23 報酬・雇用契約・事業委任 R01
[仕事と事業契約の実計算](../human-liv-business-contract-r01/README.md)：HL-F103〜105を人工木工事業の6報酬条件、31イベント、68/68判定で検証、別実行4出力一致。双方同意・資格と技能・材料/設備・実際の制作・報酬/売上/仕入れと委任取消。20記録/24実ゲーム試験、UI3画面案。商品価格は回答待ちのため採用値なし、実ゲーム未合格。

![仕事・事業の表示案](../human-liv-business-contract-r01/business-ui.png)

## 23. 06:23 商品・サービス価格の形成
本人決定 HL-F106：原価・供給量・品質・地域需要・競合で価格変動、売り手の自由な提示。買い手選択・提示と成立・市場の情報/資金/在庫の違いを保持。具体式・実ゲームは未確定。

## 24. 06:24 地域別架空通貨と両替
本人決定 HL-F107：国・地域ごとの架空通貨、経済と取引に応じた交換レート。通貨別残高・提示/成立/時刻/手数料・家計評価値を分離する。具体通貨・制度・式と実ゲームは未合格。

## 25. 06:26 現金・口座・カード・電子決済
本人決定 HL-F108：実物の現金、口座の資金、カード・電子決済の利用権限/契約を分離、利用条件から支払い方法を選択。架空世界決済の実ゲームは未合格。

## 26. 06:27 借入・ローン・返済と延滞
本人決定 HL-F109：収入・資産・返済能力・履歴と金融機関による借入条件、返済/延滞。資金と債務、契約・予定・実履行を分離する。世界内の制度/具体式・実ゲームは未確定。

## 27. 06:33 税・保険・給付・公共サービス
本人決定 HL-F110：国/地域の税制度・保険・給付と公共サービス、活動と社会変化による制度改定。対象・適用版・義務・給付資格・実支給・生活影響を別に保持。具体制度・実ゲーム未合格。

## 28. 06:38 市場・架空通貨・決済 R01
[市場と通貨の実計算](../human-liv-market-currency-r01/README.md)：HL-F106〜108、人工市場10条件×32乱数種、4032買い物判断/33判定、全6出力再実行一致。自由価格・供給/需要/原価/品質/競合、購入者情報、通貨別の両替/現金/電子決済。20データ契約・25実ゲーム試験。動的なレート形成・制度・実ゲームは未合格。

![市場・通貨の比較](../human-liv-market-currency-r01/market-evidence.png)

## 29. 06:39 所有・貸借・利用権
本人決定 HL-F111：物、土地・建物の所有・共同所有・貸借・賃貸・利用権を位置/所持・実使用と分離。合意、世界制度、返却・期限・状態や結果で変化。実ゲーム未合格。

## 30. 06:46 参加先の世界と人生の分離
本人決定 HL-F112：別世界には参加先の既存リヴ/世界に整合する新規リヴとして参加、他世界の財産・経験は移さない。再参加は当該世界の本人・権限・生活を保持。実ゲーム未合格。

## 31. 06:47 複数人の開始関係とグループ候補
本人決定 HL-F113：家族・友達・同僚・別々の人生などの希望をもとに世界と整合する組合せを提示、全員合意で選択。予約・候補競合・不成立・世界履歴を分離。実ゲーム未合格。

## 32. 06:49 世界設定の途中変更
本人決定 HL-F114：成長・難易度等は途中変更可能。共有世界は影響提示・参加者合意・版と変更履歴を分け、個人の補助設定とは区別。実ゲーム未合格。

## 33. 06:53 複数人開始・世界分離と設定合意 R01
[マルチ参加実通信の設計試験](../human-liv-multiplayer-entry-r01/README.md)：5組合せ候補条件、localhost TCP4接続＋別世界競合、25要求記録・53/53・5反復で世界W状態/3表一致。全員同意、再参加/不在/停止、設定版と合意、別世界財産の非転送。20記録/24実ゲーム試験/3画面設計。外部通信・認証・実ゲームは未実装。

![マルチ参加画面案](../human-liv-multiplayer-entry-r01/multiplayer-ui.png)

## 34. 07:07 四面候補の同時制約・局所断面入力 R01
[最大占有範囲とG1追加入力](../human-liv-envelope-constraints-r01/README.md)：既存補完2mm格子で投影交差を計算、8ビュー・1692高さ行・10帯・14断面、29/29・別起動5出力一致。正面/反転背面等の両立しないセルと、四角い占有上限では体表曲面/内部断面未決のことを示す。10局所設計ゲート。人体・実ゲーム未合格、原画を変更しない。

![M01四面の最大制約](../human-liv-envelope-constraints-r01/M01-envelope.png)

![F01四面の最大制約](../human-liv-envelope-constraints-r01/F01-envelope.png)

## 35. 07:08 自動/手動保存・復旧と任意巻き戻し
本人決定 HL-F115：自動保存＋手動保存＋復旧用バックアップ、共有世界の任意巻き戻しは影響提示と合意。障害復旧と任意やり直しを区別。具体的容量/保存頻度/実ゲームは未合格。

## 36. 07:11 本人承認：設計検証用3DをCodex Cloudで作る
[同一原本によるG1設計検証方針](../human-liv-g1-design-validation-r01/README.md)。独立の新規成人男女を制作検証用に組み、四面・原画角・局所断面・寸法を確認しながら資料集を完成させる。本番モデル・実ゲーム・正式採用は別。本制作ではない。

## H09 保存・復旧 設計検証 R01
[独立した保存・復旧検証](../human-liv-save-recovery-r01/README.md)：架空の購入を子プロセス強制終了前後で再送し一回だけ確定、共有巻き戻し後の旧世代要求・合意拒否、バックアップの欠落警告・破損拒否を50件の人工条件で検査、2反復一致。正式な保存方式・実ゲームは未合格。

## 全個体差の設計入力 R01（07:35）
[顔・身体・肌・ホクロ・毛・年齢・地域/家系の20群](../human-liv-individuality-r01/README.md)。各SAを同一個体の座標・生成/変化/保存と結び、独立差分/複合/成長/時間/実ゲームの検査を定義。実3Dの比較、数値分布や正式採用は未完了。G1の設計検証用成人男女を維持する。

## 表面特徴の材質・座標検証 R01（07:53）
[非人体曲面の実Blenderノード検証](../human-liv-surface-anchor-r01/README.md) に6マーク×3メッシュのUV逆引き、25/25、原本再読込7/7、CPU実レンダーと編集原本を保存。実人肌・造形・エンジン描画は未合格。


## 2026-12-24 07:57 JST｜既存四面図を造形参照・照合に追加（本人承認）
成人男女の [既存R03全身四面](../human-liv-baseline-r03/turnaround-aligned-r03.png) と [R02全身・頭部四面](../human-liv-adult-reference-r02/README.md) を独立造形の参考・比較に必ず用いる。[既存図の差分](../human-liv-silhouette-audit-r02/README.md)を踏まえ、既存四面と新規実3Dの全方向を共通縮尺/姿勢、ランドマーク、輪郭、断面で照合し、矛盾部位・解消案・採否根拠を記録する。正式原画の見える範囲と採用作風、解剖・既決基準を優先し、個別生成した補完四面を真の寸法や原画より優先しない。既存図は無視せず、最終的に同一原本の整合四面・頭部局所・断面・寸法を設計資料にする。DV01 R01の原本と判定は履歴として保持。修正中の既存Cloudタスクに追加指示済み、正式採用・本制作・実ゲームの合格はまだ行わない。

## 08:00 JST追加リファレンスのブラッシュアップ
[既存画像の不足と新規6図・36視点](../human-liv-reference-refresh-r01/README.md) をG1の比較入力に追加。頭部上下斜め、耳根・鼻口顎、手足局所、成人の下着四面。目視と対向面の数値比較済み、未採用の補完候補であり真の同一原本投影ではない。原画・既存適切な四面・寸法/構造を優先し、修正中の既存G1と照合。さらに不足する局所/角度・断面は生成/検証を続ける。

## 家族と遺伝・生活の詳細設計（08:19）
[家系・個体差の人工検証 R01](../human-liv-family-variation-r01/README.md)：1024人工家族の親由来特徴＋19基礎検査、親子/兄弟/非血縁の差・成長と環境・後天的記憶や特徴を別管理。実人体の遺伝分布や実物の造形・ゲームは未合格。
