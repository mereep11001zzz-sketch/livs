# 第9稿から設計項目をたどる

成人 M01・F01 の検証資料で答えられる範囲と、残る疑問を別々に記した。78 行は合格数を表さない。実ゲームの検証は 0 / 115。

[統合 18](#sec-0) | [図版 18](#sec-2) | [断面 10](#sec-3) | [投影 9](#sec-4) | [追加 8](#sec-5) | [局所 15](#sec-6)

統合と制作に共通する SA は一行にまとめた。図版と SA の対応は両方向の74組を照合した。GI は断面と投影で番号が重なるため、表名と組にして読む。局所 CP は立位の体表断面で、内部の層は設計上の入力案に留まる。

[全行 CSV](coverage.csv)  ・  [出典と照合値](qa/coverage-sources.json)  ・  [部位別設計](parts/README.md)  ・  [独立目視](qa/index-r09.md)  ・  [原本と図版](README.md)

<a id="sec-0"></a>

## 統合　18件

[設計入力](https://github.com/mereep11001zzz-sketch/livs/blob/a75259de77c13d53f226f7858a8a1692f8fa199f/docs/design/human-liv-integration-r01/completion-matrix.csv) と [制作表](https://github.com/mereep11001zzz-sketch/livs/blob/a75259de77c13d53f226f7858a8a1692f8fa199f/docs/design/human-liv-production-master-r01/gate-matrix.csv)。関連図版の番号は CSV に収録。

|項目|確認した範囲|不足・今回の境界|記録|
|---|---|---|---|
|**SA01　採用原画**<br>正本照合|原画のGitオブジェクトと顔の原寸切り出しを確認。|自由視点、隠れた部位や採用後の見え方は含まない。|[START.md](START.md)<br>[inputs.json](inputs.json)|
|**SA02　成人男女全身/頭部**<br>外観未合格|別の成人2人を空シーンから造形。立位とA、六方向、原画角、寄りを同じ撮影版から取得。|眉間・眼窩・鼻口・頬顎に本人像の差。髪の下や衣類下は補完。|[男 portraits.jpg](views/r09/M01-portraits.jpg)<br>[女 portraits.jpg](views/r09/F01-portraits.jpg)<br>[男 review.jpg](M01/r09/review.jpg)<br>[女 review.jpg](F01/r09/review.jpg)<br>[index-r09.md](qa/index-r09.md)|
|**SA03　頭蓋/顔骨格**<br>配置案|頭蓋の外面と下顎角を切断。左右の顎関節中心を仮置き。|頭蓋骨、上顎・下顎骨と軟部の境界や骨厚、歯列は未実体化。|[男 joint-clearance.csv](M01/r09/internal/joint-clearance.csv)<br>[女 joint-clearance.csv](F01/r09/internal/joint-clearance.csv)<br>[男 core.png](qa/surface/track-r09/plates/M01-core.png)<br>[女 core.png](qa/surface/track-r09/plates/F01-core.png)|
|**SA04　頭部断面/感覚器/顎**<br>部分検証|両眼球とまぶたの位置、耳、鼻、口、下顎を同一原本で比較。|眼球は作風上の形状。完全閉眼は試作で交差。耳道、鼻腔、咬合と下顎軌道は未検証。|[男 eye-sections.csv](M01/r09/internal/eye-sections.csv)<br>[女 eye-sections.csv](F01/r09/internal/eye-sections.csv)<br>[README.md](parts/h02/README.md)<br>[男 mouth-R.png](qa/surface/track-r09/plates/M01-mouth-R.png)<br>[女 mouth-R.png](qa/surface/track-r09/plates/F01-mouth-R.png)|
|**SA05　顔面筋/脂肪/皮膚/表情**<br>部分検証|顔の支持面と法線を照合。眼裂と折れは左右別に一時変形。|表情筋と脂肪の分離、皮膚の折り畳みと滑り、連動する表情は未実証。|[男 focus.png](qa/surface/focus/plates/M01-focus.png)<br>[女 focus.png](qa/surface/focus/plates/F01-focus.png)<br>[README.md](parts/h02/fold/README.md)|
|**SA06　全身骨格**<br>配置案|関節中心と体節の長さ、姿勢別の位置、体表までの余地を記録。|全骨の体積や軟骨、回転軸、限界角、骨格運動は未検証。|[男 joint-clearance.csv](M01/r09/internal/joint-clearance.csv)<br>[女 joint-clearance.csv](F01/r09/internal/joint-clearance.csv)<br>[男 pose-change.csv](M01/r09/internal/pose-change.csv)<br>[女 pose-change.csv](F01/r09/internal/pose-change.csv)|
|**SA07　胴骨格**<br>配置案|脊柱・肩帯・肋骨・骨盤の経路案と体表断面を対応。|胸腹内部の分割、骨形状、肩甲骨の滑走、呼吸を検証していない。|[男 paths.json](M01/r09/internal/paths.json)<br>[女 paths.json](F01/r09/internal/paths.json)<br>[男 sections-trunk.jpg](views/r09/M01-sections-trunk.jpg)<br>[女 sections-trunk.jpg](views/r09/F01-sections-trunk.jpg)|
|**SA08　上肢手指**<br>部分検証|肩から手指までを両側で追い、上腕・前腕・掌・指節の実断面と幅を調べた。|回内外、掌側の腱、母指対立と物体の把持は未検証。|[男 detail-hand.jpg](views/r09/M01-detail-hand.jpg)<br>[女 detail-hand.jpg](views/r09/F01-detail-hand.jpg)<br>[男 arm-sweep.csv](M01/r09/measure/local/arm-sweep.csv)<br>[女 arm-sweep.csv](F01/r09/measure/local/arm-sweep.csv)|
|**SA09　脚足**<br>部分検証|脚と足の別方向、膝と各趾の断面、足底の高さ別外形を確認。|重心、接地圧、踵のつぶれ、歩行と足指の踏み返しは未検証。|[男 detail-foot.jpg](views/r09/M01-detail-foot.jpg)<br>[女 detail-foot.jpg](views/r09/F01-detail-foot.jpg)<br>[男 foot-slices.csv](M01/r09/measure/local/foot-slices.csv)<br>[女 foot-slices.csv](F01/r09/measure/local/foot-slices.csv)|
|**SA10　筋腱筋膜**<br>配置案|既存の筋群と部位IDを関連付け、経路案と体表との距離を記録。|起始・停止の付着面、筋腱・筋膜の形、収縮や滑走は未実証。|[links.csv](parts/r09/links.csv)<br>[男 path-clearance.csv](M01/r09/internal/path-clearance.csv)<br>[女 path-clearance.csv](F01/r09/internal/path-clearance.csv)|
|**SA11　脂肪支持**<br>仮定の試算|指定位置で皮膚と脂肪の仮定厚を変えて残る余地を計算。|各脂肪区画の形、支持靱帯と個人別の厚さ・質量は不明。|[男 layer-sensitivity.csv](M01/r09/internal/layer-sensitivity.csv)<br>[女 layer-sensitivity.csv](F01/r09/internal/layer-sensitivity.csv)|
|**SA12　皮膚**<br>部分検証|体表を連続した閉面とし、灰色と単一材、仮の明度・色、光の向きを比較。|皮膚の独立した厚みや変形、材質の仕上げ、年齢による変化は対象外。|[男 finish.jpg](views/r09/M01-finish.jpg)<br>[女 finish.jpg](views/r09/F01-finish.jpg)<br>[lighting.csv](qa/lighting.csv)<br>[register.json](qa/registered/register.json)|
|**SA13　主要内臓/神経血管**<br>配置案|器官などの位置案と経路の断面交点、外面までの距離を計算。|個別器官、神経と血管の断面・接触・機能・組織の収支は未検証。|[男 organ-inputs.csv](M01/r09/internal/organ-inputs.csv)<br>[女 organ-inputs.csv](F01/r09/internal/organ-inputs.csv)<br>[男 crossings.csv](M01/r09/internal/sections/crossings.csv)<br>[女 crossings.csv](F01/r09/internal/sections/crossings.csv)|
|**SA14　髪/体毛**<br>対象外|髪なしの頭頂・耳根と原画で遮蔽された位置を区別。|頭髪や体毛の造形、毛根・分け目や皮膚との接続は行わない。|[review-r09-face.md](qa/review-r09-face.md)|
|**SA15　衣服下着**<br>部分検証|男性パンツ、女性ブラとパンツを別メッシュとして両静止姿勢で距離・交差を検査。|縁の段差、裏の見栄え、着脱、中間動作での接触と圧力は未合格。|[review-r09-edges.md](qa/review-r09-edges.md)<br>[review-r09-technical.md](qa/review-r09-technical.md)|
|**SA16　7年齢段階**<br>対象外|成人2人の設計基準に限る。|他の年齢、成長と加齢は未実施。|[CONTRACT.md](CONTRACT.md)|
|**SA17　体格個体差**<br>操作試験|同じ人の片側・両側や複合変更、他部位の保全と復元を検査。|複数の独立個体を生成できる証拠、年齢、家系、入力の安定域なし。|[README.md](parts/README.md)<br>[axis-evidence.csv](parts/h02/axis-evidence.csv)|
|**SA18　実ゲーム統合**<br>対象外|体験仕様の識別数を入力で確認。実ゲームは0/115。|ゲーム、エンジン、実機・実時間操作、保存互換、性能は検証していない。|[START.md](START.md)|

<a id="sec-2"></a>

## 図版　18件

[設計入力](https://github.com/mereep11001zzz-sketch/livs/blob/a75259de77c13d53f226f7858a8a1692f8fa199f/docs/design/human-liv-projection-contract-r01/visual-crosswalk.csv)

|項目|確認した範囲|不足・今回の境界|記録|
|---|---|---|---|
|**V-B01　成人男女全身基準**<br>外観未合格|成人の四面、上下、斜めと姿勢比較。|原画の本人像と衣服下の正確さが未達。|[男 review.jpg](M01/r09/review.jpg)<br>[女 review.jpg](F01/r09/review.jpg)<br>[男 change-body1.jpg](views/r09/M01-change-body1.jpg)<br>[女 change-body1.jpg](views/r09/F01-change-body1.jpg)|
|**V-B02　成長と加齢7段階**<br>対象外|成人基準のみ。|7段階の同一人物は未実施。|[CONTRACT.md](CONTRACT.md)|
|**V-B03　身長・骨格の個体差**<br>対象外|異なる成人2人の基準身長と体節寸法を区別。|身長・骨格だけを変更した同一人物の変化は未検証。|[男 lengths.csv](M01/r09/measure/lengths.csv)<br>[女 lengths.csv](F01/r09/measure/lengths.csv)|
|**V-B04　筋肉脂肪の個体差**<br>仮定の試算|厚さを変えたときの残りの距離を試算。|筋肉量や脂肪量と連動する立体変化は未実証。|[男 layer-sensitivity.csv](M01/r09/internal/layer-sensitivity.csv)<br>[女 layer-sensitivity.csv](F01/r09/internal/layer-sensitivity.csv)|
|**V-L01　骨格・関節**<br>配置案|関節・経路の設計座標、姿勢別位置、断面交点。|骨と関節面の実体・駆動は未実証。|[男 joint-clearance.csv](M01/r09/internal/joint-clearance.csv)<br>[女 joint-clearance.csv](F01/r09/internal/joint-clearance.csv)|
|**V-L02　筋肉・腱・筋膜**<br>配置案|筋群の参照先と検討経路を記録。|筋の実体積・腱と筋膜の滑りは未検証。|[男 path-clearance.csv](M01/r09/internal/path-clearance.csv)<br>[女 path-clearance.csv](F01/r09/internal/path-clearance.csv)|
|**V-L03　支持・脂肪・皮膚**<br>部分検証|見える体表の実断面と条件付きの厚さ試算。|独立した組織境界や厚さの保証なし。|[男 layer-sensitivity.csv](M01/r09/internal/layer-sensitivity.csv)<br>[女 layer-sensitivity.csv](F01/r09/internal/layer-sensitivity.csv)|
|**V-L04　器官**<br>配置案|主要器官の基点と体表までの距離。|接触、収支、機能を持つ実体なし。|[男 organ-inputs.csv](M01/r09/internal/organ-inputs.csv)<br>[女 organ-inputs.csv](F01/r09/internal/organ-inputs.csv)|
|**V-L05　神経・血管**<br>配置案|神経・血管関連の識別枠と断面に対する位置関係。|経路網と個々の太さの実証なし。|[structures.csv](parts/r09/structures.csv)<br>[男 paths.json](M01/r09/internal/paths.json)<br>[女 paths.json](F01/r09/internal/paths.json)|
|**V-H01　頭・顔基準**<br>外観未合格|頭部六方向、原画と同角度、実際の両斜め、局所、断面を比較。|本人性と見えない奥行きに確証がない。|[男 portraits.jpg](views/r09/M01-portraits.jpg)<br>[女 portraits.jpg](views/r09/F01-portraits.jpg)<br>[男 sections-head.jpg](views/r09/M01-sections-head.jpg)<br>[女 sections-head.jpg](views/r09/F01-sections-head.jpg)|
|**V-H02　顔・表情**<br>操作試験|中立の眼窩・上下まぶたと試験的な変形を比較。|閉じ切れない。表情の駆動と直接編集を実装していない。|[README.md](parts/h02/README.md)|
|**V-H03　毛・肌**<br>部分検証|灰色・仮材質で面の影響を分離。|髪は制作せず、肌材質・色を確定しない。|[男 finish.jpg](views/r09/M01-finish.jpg)<br>[女 finish.jpg](views/r09/F01-finish.jpg)|
|**V-E01　手足・胴**<br>部分検証|左右の手足と体幹の局所撮影・断面。|つかむ、踏む、体をひねる動作と接触は未検証。|[男 detail-hand.jpg](views/r09/M01-detail-hand.jpg)<br>[女 detail-hand.jpg](views/r09/F01-detail-hand.jpg)<br>[男 detail-foot.jpg](views/r09/M01-detail-foot.jpg)<br>[女 detail-foot.jpg](views/r09/F01-detail-foot.jpg)|
|**V-W01　衣服と接続**<br>部分検証|下着と体の投影・裾を別々に照合。|着脱・試着や連続的なずれは未試験。|[review-r09-edges.md](qa/review-r09-edges.md)<br>[男 S01.jpg](views/r09/M01-S01.jpg)<br>[女 S01.jpg](views/r09/F01-S01.jpg)|
|**V-M01　全身動作**<br>姿勢限定|立位とAの同一人物の静止形状を照合。|途中の挙動や全身動作としての成立は未検証。|[男 change-body2.jpg](views/r09/M01-change-body2.jpg)<br>[女 change-body2.jpg](views/r09/F01-change-body2.jpg)|
|**V-D01　生成とシステム**<br>部分検証|生成手順、別起動、原本の座標と材質区分を照合。|ゲーム用の生成と保存互換は対象外。|[男 replay-M01-r09.json](qa/replay-M01-r09.json)<br>[女 replay-F01-r09.json](qa/replay-F01-r09.json)|
|**V-U01　ゲームUI**<br>対象外|レビュー用の断面・原画ビューアのみ。|ゲームUIや直触りの操作は未実装。|[browser-check.json](output/browser-check.json)<br>[portrait-check.json](output/portrait-check.json)|
|**V-Q01　合否見本**<br>部分検証|試作の不合格理由を実画と同じ範囲の再検査に結び付けた。|採用例や製品の合否基準を定めるには不足。|[index-r09.md](qa/index-r09.md)<br>[README.md](qa/surface/README.md)|

<a id="sec-3"></a>

## 断面　10件

[設計入力](https://github.com/mereep11001zzz-sketch/livs/blob/a75259de77c13d53f226f7858a8a1692f8fa199f/docs/design/human-liv-envelope-constraints-r01/section-input-gates.csv)

|項目|確認した範囲|不足・今回の境界|記録|
|---|---|---|---|
|**GI01　頭蓋・耳根・頭皮**<br>部分検証|頭部の横断、矢状、冠状と耳の裏の実像、左右の面の向き。|髪で隠れた頭蓋冠と耳輪、頭皮厚は未確定。|[男 sections-head.jpg](views/r09/M01-sections-head.jpg)<br>[女 sections-head.jpg](views/r09/F01-sections-head.jpg)<br>[男 core.png](qa/surface/track-r09/plates/M01-core.png)<br>[女 core.png](qa/surface/track-r09/plates/F01-core.png)|
|**GI02　眼窩・まぶた・頬・鼻・口**<br>外観未合格|眼球断面、まぶたと頬の面、鼻翼・唇と顎の形を左右と斜めで確認。|眉間・白目・目頭の形と瞳の見え方は複合要因。完全閉眼は未達。|[男 review.jpg](qa/support/M01-review.jpg)<br>[女 review.jpg](qa/support/F01-review.jpg)<br>[README.md](qa/eye-light/README.md)<br>[男 face-L.png](qa/surface/track-r09/plates/M01-face-L.png)<br>[女 face-L.png](qa/surface/track-r09/plates/F01-face-L.png)|
|**GI03　首・肩・腋**<br>部分検証|立位とAの肩帯、腋窩、首を切断。縦の検査窓から外れた肩の4点を再取得。|肩を上げる途中の体積維持、肩甲骨の滑りと脇の畳みは未実証。|[男 change-joints.jpg](views/r09/M01-change-joints.jpg)<br>[女 change-joints.jpg](views/r09/F01-change-joints.jpg)<br>[window-check.csv](qa/surface/r08-r09/window-check.csv)|
|**GI04　胸郭・背・腹部**<br>部分検証|胸郭外周から背、上腹、腹部の表面と経路の断面交点。|背面は補完。呼吸・体幹のひねり、内部器官の厚みなし。|[男 sections-trunk.jpg](views/r09/M01-sections-trunk.jpg)<br>[女 sections-trunk.jpg](views/r09/F01-sections-trunk.jpg)<br>[男 crossings.csv](M01/r09/internal/sections/crossings.csv)<br>[女 crossings.csv](F01/r09/internal/sections/crossings.csv)|
|**GI05　腰・骨盤・大腿**<br>部分検証|体幹の輪と手、左右大腿の輪を面の基準点と高さで区別。裾を体表と分けた。|骨盤の内部と股関節回転時の衣服・大腿の接触は未検証。|[男 sections-1.csv](M01/r09/measure/sections-1.csv)<br>[女 sections-1.csv](F01/r09/measure/sections-1.csv)<br>[review-r09-edges.md](qa/review-r09-edges.md)|
|**GI06　上腕・前腕・手指**<br>部分検証|上腕から前腕、指の局所断面とA姿勢の投影を照合。|指股・付け根と手首、回内外、把持時の支持と接触は未合格。|[男 arm-sweep.csv](M01/r09/measure/local/arm-sweep.csv)<br>[女 arm-sweep.csv](F01/r09/measure/local/arm-sweep.csv)<br>[男 detail-hand.jpg](views/r09/M01-detail-hand.jpg)<br>[女 detail-hand.jpg](views/r09/F01-detail-hand.jpg)|
|**GI07　大腿・下腿・膝・足**<br>部分検証|膝・すねから足趾と足底を確認。足元から離れた輪を高さで区別。|接地圧は不明。立位の足の面に頭部の輪を含む例あり。|[男 detail-foot.jpg](views/r09/M01-detail-foot.jpg)<br>[女 detail-foot.jpg](views/r09/F01-detail-foot.jpg)<br>[男 foot-slices.csv](M01/r09/measure/local/foot-slices.csv)<br>[女 foot-slices.csv](F01/r09/measure/local/foot-slices.csv)<br>[review-r09-technical.md](qa/review-r09-technical.md)|
|**GI08　組織の連続**<br>配置案|関節点と経路の断面交点、仮厚の感度と体表の余地。|連続体としての骨・筋腱・神経・血管・脂肪と皮膚の組織境界は未実証。|[男 path-clearance.csv](M01/r09/internal/path-clearance.csv)<br>[女 path-clearance.csv](F01/r09/internal/path-clearance.csv)<br>[男 layer-sensitivity.csv](M01/r09/internal/layer-sensitivity.csv)<br>[女 layer-sensitivity.csv](F01/r09/internal/layer-sensitivity.csv)|
|**GI09　髪・衣服**<br>部分検証|指定の下着を別構造で表示し、裾と脇、体表との境界を検査。|髪と着脱は対象外。衣服下の体形は推定。|[男 S01.jpg](views/r09/M01-S01.jpg)<br>[女 S01.jpg](views/r09/F01-S01.jpg)<br>[review-r09-edges.md](qa/review-r09-edges.md)|
|**GI10　個体差と測定**<br>基準個体のみ|成人2人の寸法、外周と計測位置、局所変形後の差。|同じ個体の局所操作から複数個体・年齢の分布や成立範囲は推定できない。|[男 dimensions.json](M01/r09/measure/dimensions.json)<br>[女 dimensions.json](F01/r09/measure/dimensions.json)<br>[README.md](parts/h02/fold/README.md)|

<a id="sec-4"></a>

## 投影　9件

[設計入力](https://github.com/mereep11001zzz-sketch/livs/blob/a75259de77c13d53f226f7858a8a1692f8fa199f/docs/design/human-liv-joint-projection-r01/geometry-input-gates.csv)

|項目|確認した範囲|不足・今回の境界|記録|
|---|---|---|---|
|**GI01　原画・見える範囲**<br>原画照合|顔の原画座標と実投影。見える点と遮蔽・推定点を区別。|原画に視差と実カメラ値がない。顔の数値と本人の印象を別に扱う。|[男 facial.jpg](views/r09/M01-facial.jpg)<br>[女 facial.jpg](views/r09/F01-facial.jpg)<br>[男 render-points.json](M01/r09/render-points.json)<br>[女 render-points.json](F01/r09/render-points.json)<br>[review-r09-face.md](qa/review-r09-face.md)|
|**GI02　隠れた輪郭・髪なし・真横背面**<br>補完|頭部と全身の四面を同じ個体から投影し、各補完図と重ねた。|真横・後面・髪の下の形は案。補完図同士にも姿勢や衣服差がある。|[男 H02.jpg](views/r09/M01-H02.jpg)<br>[女 H02.jpg](views/r09/F01-H02.jpg)<br>[男 R03.jpg](views/r09/M01-R03.jpg)<br>[女 R03.jpg](views/r09/F01-R03.jpg)<br>[opposing.csv](views/r09/opposing.csv)|
|**GI03　骨格・関節中心**<br>配置案|両姿勢の関節点案から体表までの余地と移動量を記録。|関節面と回転軸の解剖学的一意性は未実証。|[男 joint-clearance.csv](M01/r09/internal/joint-clearance.csv)<br>[女 joint-clearance.csv](F01/r09/internal/joint-clearance.csv)<br>[男 pose-change.csv](M01/r09/internal/pose-change.csv)<br>[女 pose-change.csv](F01/r09/internal/pose-change.csv)|
|**GI04　顎の左右関節と耳根**<br>配置案|左右の顎関節案、耳根と下顎角を含む断面および別照明。|耳輪外端と隠れた原画の点の対応は不明。関節面、耳道、咬合と顎運動は未検証。|[男 sections-head.jpg](views/r09/M01-sections-head.jpg)<br>[女 sections-head.jpg](views/r09/F01-sections-head.jpg)<br>[男 change-mirror.jpg](views/r09/M01-change-mirror.jpg)<br>[女 change-mirror.jpg](views/r09/F01-change-mirror.jpg)|
|**GI05　頭部断面と感覚器**<br>部分検証|眼球とまぶたの表面、頬と鼻口の接続を断面と光線で確認。|感覚器内部の実形と運動は未確認。|[男 eye-sections.csv](M01/r09/internal/eye-sections.csv)<br>[女 eye-sections.csv](F01/r09/internal/eye-sections.csv)<br>[README.md](parts/h02/README.md)<br>[男 detail-head.jpg](views/r09/M01-detail-head.jpg)<br>[女 detail-head.jpg](views/r09/F01-detail-head.jpg)|
|**GI06　体節寸法・幅・厚み・周径**<br>実測と推定|基準身長の実形から体節長、断面の幅・奥行き・外周を算出。|ランドマーク位置は設計案。分節姿勢、原画の奥行きと人体母集団の真値ではない。|[男 lengths.csv](M01/r09/measure/lengths.csv)<br>[女 lengths.csv](F01/r09/measure/lengths.csv)<br>[男 sections-1.csv](M01/r09/measure/sections-1.csv)<br>[女 sections-1.csv](F01/r09/measure/sections-1.csv)|
|**GI07　局所断面積/体積**<br>部分検証|閉曲線面積、領域別の体表内面積と仮定した厚さの影響。|体表内を組織別に分解した質量・体積、圧縮・滑走、内部構成比は未確定。|[男 regional-areas.csv](M01/r09/internal/regional-areas.csv)<br>[女 regional-areas.csv](F01/r09/internal/regional-areas.csv)<br>[男 layer-sensitivity.csv](M01/r09/internal/layer-sensitivity.csv)<br>[女 layer-sensitivity.csv](F01/r09/internal/layer-sensitivity.csv)|
|**GI08　自然立位と動作**<br>姿勢限定|自然立位とA姿勢の静止形状を同条件で比較。|中間の運動、重心移動、荷重と接触は未合格。|[男 change-body1.jpg](views/r09/M01-change-body1.jpg)<br>[女 change-body1.jpg](views/r09/F01-change-body1.jpg)<br>[男 change-body2.jpg](views/r09/M01-change-body2.jpg)<br>[女 change-body2.jpg](views/r09/F01-change-body2.jpg)<br>[男 pose-change.csv](M01/r09/internal/pose-change.csv)<br>[女 pose-change.csv](F01/r09/internal/pose-change.csv)|
|**GI09　造形品質/形式とリグ**<br>検証版のみ|編集版を別起動で読み、再生成した座標と材質区分、局所差と非対象部位を照合。|表情・全身リグ、変形用トポロジー、ゲーム形式と性能は未検証。|[男 replay-M01-r09.json](qa/replay-M01-r09.json)<br>[女 replay-F01-r09.json](qa/replay-F01-r09.json)<br>[review-r09-technical.md](qa/review-r09-technical.md)<br>[README.md](qa/support/README.md)|

<a id="sec-5"></a>

## 追加　8件

[設計入力](https://github.com/mereep11001zzz-sketch/livs/blob/eac30abf27dc9aaaa283bd2ecc0d2d90f2d0e426/docs/design/human-liv-reference-refresh-r01/coverage.csv)

|項目|確認した範囲|不足・今回の境界|記録|
|---|---|---|---|
|**GIR01　原画正面**<br>原画照合|採用原画と髪なし正面、両斜めを並べた。|髪あり表示は原画のみ。髪の制作は対象外。|[男 portraits.jpg](views/r09/M01-portraits.jpg)<br>[女 portraits.jpg](views/r09/F01-portraits.jpg)<br>[review-r09-face.md](qa/review-r09-face.md)|
|**GIR02　頭部四面**<br>補完|頭部の実投影、上下と補完の斜め、耳の裏を照合。|補完画角は同一個体と保証できず、原画が見せない頭形は案。|[男 detail-head.jpg](views/r09/M01-detail-head.jpg)<br>[女 detail-head.jpg](views/r09/F01-detail-head.jpg)<br>[男 H02.jpg](views/r09/M01-H02.jpg)<br>[女 H02.jpg](views/r09/F01-H02.jpg)<br>[男 sections-head.jpg](views/r09/M01-sections-head.jpg)<br>[女 sections-head.jpg](views/r09/F01-sections-head.jpg)|
|**GIR03　全身四面**<br>補完|補完図の下着四面、旧四面、基準姿勢の輪郭と体節位置を比較。|手と体幹の重なり、体形・姿勢・衣服の差が残る。|[男 S01.jpg](views/r09/M01-S01.jpg)<br>[女 S01.jpg](views/r09/F01-S01.jpg)<br>[男 R02.jpg](views/r09/M01-R02.jpg)<br>[女 R02.jpg](views/r09/F01-R02.jpg)<br>[男 R03.jpg](views/r09/M01-R03.jpg)<br>[女 R03.jpg](views/r09/F01-R03.jpg)<br>[男 anchors.jpg](views/r09/M01-anchors.jpg)<br>[女 anchors.jpg](views/r09/F01-anchors.jpg)|
|**GIR04　手指**<br>部分検証|左右の手と指、親指側と手のひら側の補完および実断面。|細部の付け根、母指対立・把持・接触は未合格。|[男 detail-hand.jpg](views/r09/M01-detail-hand.jpg)<br>[女 detail-hand.jpg](views/r09/F01-detail-hand.jpg)<br>[男 cp-index.csv](M01/r09/internal/cp-index.csv)<br>[女 cp-index.csv](F01/r09/internal/cp-index.csv)|
|**GIR05　足趾**<br>部分検証|足趾・踵・足裏の実投影と補完、床高別の占有幅。|左右や側面条件が補完図で一定ではない。蹴り出しや荷重は未検証。|[男 detail-foot.jpg](views/r09/M01-detail-foot.jpg)<br>[女 detail-foot.jpg](views/r09/F01-detail-foot.jpg)<br>[男 foot-slices.csv](M01/r09/measure/local/foot-slices.csv)<br>[女 foot-slices.csv](F01/r09/measure/local/foot-slices.csv)|
|**GIR06　体表層接続**<br>配置案|主要層の識別、断面と経路配置、仮厚の影響。|組織別の実形、質量の収支と変形は未検証。|[structures.csv](parts/r09/structures.csv)<br>[男 crossings.csv](M01/r09/internal/sections/crossings.csv)<br>[女 crossings.csv](F01/r09/internal/sections/crossings.csv)|
|**GIR07　髪・衣服・年齢・個体差**<br>成人のみ|下着を別に保ち、成人2人の基準形および片側の局所変更を検査。|髪、他年齢、独立した個体生成は対象外。|[review-r09-edges.md](qa/review-r09-edges.md)<br>[axis-evidence.csv](parts/h02/axis-evidence.csv)|
|**GIR08　動作・UI・独自エンジン**<br>対象外|静止姿勢、眼の一時操作と資料閲覧を検査。|運動・操作UI・独自エンジンでの動作は実証していない。|[README.md](parts/h02/README.md)<br>[browser-check.json](output/browser-check.json)|

<a id="sec-6"></a>

## 局所　15件

[設計入力](https://github.com/mereep11001zzz-sketch/livs/blob/a75259de77c13d53f226f7858a8a1692f8fa199f/docs/design/human-liv-coordinate-audit-r01/section-plan.csv)。左右を含む割り当て延べ 156 件、重複を除き各人 151 / 182 平面。平面の共用あり。全身の高さにわたる輪郭を含む場合がある。[断面を開く](output/sections.html) で個別の輪郭を選ぶ。

|項目|確認した範囲|不足・今回の境界|記録|
|---|---|---|---|
|**CP01　頭頂・頭蓋<br>4面**<br>外面と配置案|頭頂・外面の矢状・冠状断面。頭蓋内の配置点|骨厚、髄膜、脳の体積、頭皮の実層|[M01の平面ID](M01/r09/internal/cp-index.csv)<br>[F01の平面ID](F01/r09/internal/cp-index.csv)|
|**CP02　眼窩・耳・顎<br>11面**<br>外面と配置案|両眼、鼻唇・顎と耳周りの実輪郭、下顎の案|眼窩の骨壁、眼瞼接触、耳道、歯列、発話・瞬目・顎の軌道|[M01の平面ID](M01/r09/internal/cp-index.csv)<br>[F01の平面ID](F01/r09/internal/cp-index.csv)|
|**CP03　頸部<br>4面**<br>外面と配置案|首の横断面、首軸、気道と食道の別経路|椎骨ごとの断面・神経・嚥下|[M01の平面ID](M01/r09/internal/cp-index.csv)<br>[F01の平面ID](F01/r09/internal/cp-index.csv)|
|**CP04　肩帯<br>5面**<br>外面と配置案|立位とAの肩接続、鎖骨と肩甲骨経路|関節唇、鎖骨・肩甲骨の随伴運動、付着面|[M01の平面ID](M01/r09/internal/cp-index.csv)<br>[F01の平面ID](F01/r09/internal/cp-index.csv)|
|**CP05　胸郭<br>3面**<br>外面と配置案|複数の胸郭高での体表、12対の肋骨経路案と心肺の配置点|肋間筋・肺容積・胸部組織の分割と呼吸|[M01の平面ID](M01/r09/internal/cp-index.csv)<br>[F01の平面ID](F01/r09/internal/cp-index.csv)|
|**CP06　横隔膜<br>3面**<br>外面と配置案|胸腹移行断面、横隔膜の左右で異なる検討点|ドーム形状、肺底と臓器の接触、呼吸変化|[M01の平面ID](M01/r09/internal/cp-index.csv)<br>[F01の平面ID](F01/r09/internal/cp-index.csv)|
|**CP07　腹部<br>4面**<br>外面と配置案|腹部の体表、腹側の厚み試算と腎・胃・肝の位置案|腹壁・腹腔、内臓脂肪、筋膜の三次元境界|[M01の平面ID](M01/r09/internal/cp-index.csv)<br>[F01の平面ID](F01/r09/internal/cp-index.csv)|
|**CP08　骨盤<br>6面**<br>外面と配置案|骨盤周囲の水平断面と左右股関節の中心案|骨盤底、骨形状・殿筋付着と器官支持|[M01の平面ID](M01/r09/internal/cp-index.csv)<br>[F01の平面ID](F01/r09/internal/cp-index.csv)|
|**CP09　上腕<br>6面**<br>外面と配置案|上腕軸の25・50・75%と肩・肘の位置、筋腹経路|上腕骨形状、筋区画と屈曲変化|[M01の平面ID](M01/r09/internal/cp-index.csv)<br>[F01の平面ID](F01/r09/internal/cp-index.csv)|
|**CP10　前腕<br>8面**<br>外面と配置案|前腕軸の25・50・75%、手首、橈骨・尺骨の経路|回内・回外、手根管・個別腱|[M01の平面ID](M01/r09/internal/cp-index.csv)<br>[F01の平面ID](F01/r09/internal/cp-index.csv)|
|**CP11　手指<br>34面**<br>外面と配置案|掌、左右母指から小指までの各区間と曲がり|爪・腱の実厚、把持、接触圧|[M01の平面ID](M01/r09/internal/cp-index.csv)<br>[F01の平面ID](F01/r09/internal/cp-index.csv)|
|**CP12　大腿<br>6面**<br>外面と配置案|大腿軸の25・50・75%、大腿前面の厚み試算|筋区画、内転、体節質量・荷重|[M01の平面ID](M01/r09/internal/cp-index.csv)<br>[F01の平面ID](F01/r09/internal/cp-index.csv)|
|**CP13　膝<br>4面**<br>外面と配置案|左右の膝中心を通る横・縦断面|膝蓋腱・半月と屈曲時の軌道|[M01の平面ID](M01/r09/internal/cp-index.csv)<br>[F01の平面ID](F01/r09/internal/cp-index.csv)|
|**CP14　下腿<br>6面**<br>外面と配置案|下腿軸の25・50・75%、脛腓骨・アキレス腱の経路|下腿筋区画と足首荷重|[M01の平面ID](M01/r09/internal/cp-index.csv)<br>[F01の平面ID](F01/r09/internal/cp-index.csv)|
|**CP15　足<br>52面**<br>外面と配置案|足底からの水平面、左右の足縦断・横断と各趾の軸|足圧、荷重変化、足底腱膜・踵の支持|[M01の平面ID](M01/r09/internal/cp-index.csv)<br>[F01の平面ID](F01/r09/internal/cp-index.csv)|
