# G1｜採用原画から独立した設計検証用3Dを用いる方針 R01

2026-12-24 07:11 JST、本人がBを決定：
「原画に基づく独立した設計検証用3DをCodex Cloudで作り、同じ原本の四面・断面・寸法を確認しながら資料集を完成させる（おすすめ）」

**この検証用3Dは設計資料集を成立させるための中間原本。製品用モデルの正式採用や本制作、エンジン実装、mainへの反映を意味しない。** 旧G1 C01やその他旧候補は外観不合格・比較履歴であり、新しいモデルの入力にしない。

## 固定する入力
- [統合作風ガイド](../01-human-liv-style-guide.md) と [原画](../human-liv-adult-reference-r02/original-concept.png) blob c9d777bff939f41ff35353ca043510a573b4aaa0。Bの顔・身体・肌、Aの細い自然な髪。原画を改変せず、成人男性1800mm/女性1700mmの基準、男女の独立造形。原画で見えない所は補完として記録し、同一性の真値とはしない。
- [制作正本](../human-liv-production-master-r01/README.md)、[原画顔点](../human-liv-face-identity-r04/README.md)、[測定](../01-human-liv-measurement-spec.md)、[四面最大制約と不足](../human-liv-envelope-constraints-r01/README.md)、[投影](../human-liv-projection-contract-r01/README.md)、[18SA](../human-liv-integration-r01/completion-matrix.csv)。既存資料の一次根拠/分類を活用するが、独立補完画像を真の3D投影・衣服下寸法にしない。
- 成人の検証表示は男性パンツ・女性ブラとパンツ。身体・下着・髪を分離し、髪なし頭部・下着表示の全身を使う。自然立位とAポーズは別。原画との比較に必要な髪あり/服ありは別パスで扱う。

## 実行手順
1. LIVS CloudにてPersistent、Blender MCPの実行環境/Geometry Nodes・Python・ヘッドレスレンダー・依存版・CPU/GPUを実測。使えない場合は原因と代替を報告する。Windowsや有料GPU・外部サービスは不要。既存パイプラインを参考にするが、旧人体・外部完成モデル・学習生成モデルの出力メッシュを流用しない。
2. 成人M01とF01は**別々の空原本**から、全身と髪なし頭部・手足へ同じ単位/軸を適用。原画の観測ランドマーク/輪郭、体表の面/曲率/局所の連続、骨・関節中心・主要層/接続に矛盾しない形を独立設計。観測済/一次資料由来/提案補完/未検証を明記。旧の正投影候補の形を単純にワープ、外接直方体、球の貼り合わせ、一律スケールで代用しない。
3. **まず同一原本の灰色造形を比較**。自然立位・Aポーズ、正面/解剖学的左/右/背面・上下面、原画角、頭/耳/眼鼻口/手足の拡大、局所断面・寸法台帳を同版で出す。左右は真横、カメラ・照明・縮尺を固定。形が不合格なら素材や髪で隠さず原本を修正。別起動で保存/再読込・検査し、見た目と技術的合否を分離。
4. 原画で観測された点の比較を行い、重ね図/シルエット・構造の接続と部位寸法・欠測/補完を記録。正面だけで合格扱いしない。軟部組織と骨格・筋腱・脂肪・表皮、髪/服/動作の必要条件は各SAと接続し、今回は実体で確認できた範囲を正確に記載する。
5. 中間原本・再現スクリプト・設定（依存/版/座標）、比較図・断面・数値台帳・判定結果を専用作業枝に保存。原画や採用資料を上書きしない。次工程は合格を明示した原本だけで再開できるようにする。全身/頭部の技術中間結果が出た時点でまず保存、同じ不合格修正を繰り返す場合は何が不足しているかと打開案を記録する。GPU性能やゲーム合格は主張しない。

## 合格の境界
- 原画の観測範囲に対する同一人物の造形・外観、独立した補完と局所/断面の整合、同一原本からの投影/計測、再現可能な生成と版管理をそれぞれ判定。数値許容値は[測定仕様](../01-human-liv-measurement-spec.md)・実際の画質/カメラの誤差から提案して根拠を明記する。原画にない値は「提案」であり、原画と同じ見た目と勝手に決めない。
- 外観・技術・設計検証/本人採用・実ゲームは別。設計検証候補が完成した時点で図と台帳を提出し、資料集側に反映を検討。ゲーム実装・本番モデルの採否はまだ進めない。実ゲーム0/115のまま。


## 2026-12-24 07:57 JST｜既存四面図を造形参照・照合に追加（本人承認）
成人男女の [既存R03全身四面](../human-liv-baseline-r03/turnaround-aligned-r03.png) と [R02全身・頭部四面](../human-liv-adult-reference-r02/README.md) を独立造形の参考・比較に必ず用いる。[既存図の差分](../human-liv-silhouette-audit-r02/README.md)を踏まえ、既存四面と新規実3Dの全方向を共通縮尺/姿勢、ランドマーク、輪郭、断面で照合し、矛盾部位・解消案・採否根拠を記録する。正式原画の見える範囲と採用作風、解剖・既決基準を優先し、個別生成した補完四面を真の寸法や原画より優先しない。既存図は無視せず、最終的に同一原本の整合四面・頭部局所・断面・寸法を設計資料にする。DV01 R01の原本と判定は履歴として保持。修正中の既存Cloudタスクに追加指示済み、正式採用・本制作・実ゲームの合格はまだ行わない。

## 08:00 JST追加リファレンスのブラッシュアップ
[既存画像の不足と新規6図・36視点](../human-liv-reference-refresh-r01/README.md) をG1の比較入力に追加。頭部上下斜め、耳根・鼻口顎、手足局所、成人の下着四面。目視と対向面の数値比較済み、未採用の補完候補であり真の同一原本投影ではない。原画・既存適切な四面・寸法/構造を優先し、修正中の既存G1と照合。さらに不足する局所/角度・断面は生成/検証を続ける。

## 2026-12-24 08:09 JST｜基準造形の着装を統一
成人の基準素体/体格比較は常に男性パンツのみ・女性ブラとパンツを別メッシュで着用。頭部の局所資料は衣服が画角に入らないように比較し、着衣が必要な他種の資料や衣服そのものの設計・原画照合、年齢相応の子どもの図は別扱い。採用原画は上書きしない。既存の着衣原画/候補は原画比較用・履歴とし、基準体表寸法の資料を混同しない。

## 08:22 JST｜原画観測の確実性別判定（独立再集計）
固定 [DV01 R01](https://github.com/mereep11001zzz-sketch/livs/tree/04513df7026d9ea796f7a3600beef118a8e2f762/docs/design/human-liv-g1-design-validation-r01/dv01) の [男性顔点](https://github.com/mereep11001zzz-sketch/livs/blob/04513df7026d9ea796f7a3600beef118a8e2f762/docs/design/human-liv-g1-design-validation-r01/dv01/M01/r01/comparison/face.csv)・[女性顔点](https://github.com/mereep11001zzz-sketch/livs/blob/04513df7026d9ea796f7a3600beef118a8e2f762/docs/design/human-liv-g1-design-validation-r01/dv01/F01/r01/comparison/face.csv)から位置合わせ2点を除外し、status/visibilityとwithin_read_intervalを別集計。
|個体|明確に見える点（読取幅内）|見えるが推定（読取幅内）|遮蔽|未観測|
|---|---:|---:|---:|---:|
|M01|31/32|3/3|3|1|
|F01|20/24|6/7|7|1|
男性の画面右目頭6.986px、女性の右目尻7.083px・右口角7.360px・下唇7.120px・顎先8.302pxは明確な点で読取幅外。女性右耳輪外端31.047pxは髪越しの推定点であり、裸耳最大外端とは同じ位置を保証しない。耳の位置を差分だけで移動しない。各版の同じfeature集合・分類・読取幅・除外理由を維持し、変更が必要なら旧集計も併記して比較。見た目の合格、原画一致、技術判定、実ゲームを別にする。明確な観測点の一致や補完の一致を人物同一性の完成と扱わない。現在のG1修正版は作業中でこの表に新しい版の合否を混ぜていない。

## 08:35 JST｜DV01 R02 独立比較（中間版、未採用）
作業枝固定保存点 [21b0629](https://github.com/mereep11001zzz-sketch/livs/tree/21b0629cd21331ed82b00bc3224546d14c4b3bed/docs/design/human-liv-g1-design-validation-r01/dv01)。両者の原画座標・読取幅・可視分類・比較/除外状態はR01と同一（全feature照合）。瞳2点は登録用として除外。
|個体|明確な点 R01→R02|推定点 R01→R02|遮蔽・未観測|技術監査（2姿勢）|
|---|---|---|---|---|
|M01|31/32→29/32|3/3→3/3|3+1|記録上の検査範囲で指摘なし|
|F01|20/24→24/24|6/7→6/7|7+1|記録上の検査範囲で指摘なし|
M01の口角両側5.692/6.017px、画面左耳輪上端12.002pxは新規の明確な読取幅外（目頭6.986px→4.472pxは改善）。女性の髪で隠れた耳輪推定30.601pxは対応不明。中央値の改善だけで男性の退行を見逃さない。
[男性R02図](https://github.com/mereep11001zzz-sketch/livs/blob/21b0629cd21331ed82b00bc3224546d14c4b3bed/docs/design/human-liv-g1-design-validation-r01/dv01/M01/r02/review.jpg)・[女性R02図](https://github.com/mereep11001zzz-sketch/livs/blob/21b0629cd21331ed82b00bc3224546d14c4b3bed/docs/design/human-liv-g1-design-validation-r01/dv01/F01/r02/review.jpg)を実際に視認。原画と比べ男性は眉の厚み/立体、口周りと鼻翼の面、頬と顎の連続性、女性はまぶたと眼球の境界、鼻梁・口唇と顎の立体、横顔の面の自然さがまだ不足。目・口の境界が強い。灰色で髪なしの比較は形状判定用で、色・髪・質感の同一性はまだ検査できていない。技術指摘なしは独立QA記録の対象に限定し、顔・人体の外観合格とはしない。採用保留、実ゲーム0/115。詳しくは [R02比較台帳](visibility-audit-r02.json)。

## 08:48 JST｜R03数値照合と造形スキル強化（本人要望）
[専門スキルと制作基準](../modeling-skill-standard-r01/README.md)。固定作業枝824ecf5のR03顔点は明確M32/32・F24/24、推定M3/3・F6/7、元点と分類はR01と同一。監査の範囲で指摘なし。R03比較図は固定版に未保存なので視覚未確認。女性推定耳36.649pxは対応点不明、耳を移動する根拠にしない。[独立集計](visibility-audit-r03.json)。外観を合格にせず、原画と面/量感、局所接続の見た目を独立判定。既存Cloud検証範囲内の修正だけを続け、正式採用・製品化・実ゲームに移行しない。

## 09:05 JST｜R03実画像・別担当の造形レビューを確認
固定版 [第三稿独立レビュー](https://github.com/mereep11001zzz-sketch/livs/blob/6dab5c7934d1d2581fe0368db01c7e4cbece4362/docs/design/human-liv-g1-design-validation-r01/dv01/qa/review-r03.md)、[男性R03図](https://github.com/mereep11001zzz-sketch/livs/blob/6dab5c7934d1d2581fe0368db01c7e4cbece4362/docs/design/human-liv-g1-design-validation-r01/dv01/M01/r03/review.jpg)・[女性R03図](https://github.com/mereep11001zzz-sketch/livs/blob/6dab5c7934d1d2581fe0368db01c7e4cbece4362/docs/design/human-liv-g1-design-validation-r01/dv01/F01/r03/review.jpg) を再取得して開いた。顔の明確な測定点 M32/32・F24/24、推定 M3/3・F6/7。別担当はR03の制作版/撮影版男女4件を別起動で再検査し、保存監査JSONと一致を記録。技術上の検査対象は静止2姿勢に限る。
**男女とも造形不合格／同一人物判定保留。** 目視：男性は下瞼の帯・耳輪の点改善に対し、明らかに笑って見える口裂、鼻翼下の二重の線、眉の平板な太さ、顎下の急な折返し。女性は下瞼と顎耳下の連続が改善したが、目尻の上瞼が硬く突き出て鼻翼下面に影が重なる。顔の輪郭/頬から顎への量感と横顔も要修正。全身は肩/脇の段・膝/指の局所、衣類の端の厚みと接触が不足。独立班が根拠の局所図/断面・次稿の対策まで記録した。外観に髪/肌の色を付けた実3Dと実ゲームは未実施。R04は作業中。 [R03再集計](visibility-audit-r03.json) に実画像の保存点を追記。

## 09:19 JST｜R04の途中保存・顔の再照合
[男性顔比較](https://github.com/mereep11001zzz-sketch/livs/blob/b3a2a199a0f184506edd17949f49fc21a930f4ed/docs/design/human-liv-g1-design-validation-r01/dv01/views/r04/M01-facial.jpg)・[女性顔比較](https://github.com/mereep11001zzz-sketch/livs/blob/b3a2a199a0f184506edd17949f49fc21a930f4ed/docs/design/human-liv-g1-design-validation-r01/dv01/views/r04/F01-facial.jpg)を実際に開き、両者の様子を確認。[原画点の再集計](https://github.com/mereep11001zzz-sketch/livs/blob/b3a2a199a0f184506edd17949f49fc21a930f4ed/docs/design/human-liv-g1-design-validation-r01/dv01/qa/visibility-r04/read-classes.csv)と[独自集計](visibility-audit-r04.json)。両者41行ずつのR01/R04で原画座標、読取幅、可視性、比較/除外区分は一致。M01明確32/32・推定3/3、F01明確23/24・推定6/7。画面右耳垂11.5pxは明確点の新規幅外、髪で隠れた耳輪37.03pxは推定点の対応不明を分離する。男女の保存監査は技術検査範囲内で指摘なし（静止2姿勢、再実行や独立QAをこの読み取りで証明したわけではない）。
比較画の目視では男性の口裂の笑い傾向は抑えられたが、原画の立体的な鼻翼・眼窩の柔らかなつながり、唇と顎下の面、貼り付いた眉に課題。女性の硬い目尻は弱まったが目の丸い強調、鼻翼と頬のつながり、唇/顎の立体、耳垂位置に課題。外観未合格。R04独立レビューはこの固定点には未保存なので、制作班の完成報告・全身局所確認を待つ。

## 09:34 JST｜R05途中比較
[男性顔](https://github.com/mereep11001zzz-sketch/livs/blob/e548865f100b1613a5a176a2d68e57eb13b1182a/docs/design/human-liv-g1-design-validation-r01/dv01/views/r05/M01-facial.jpg)・[女性顔](https://github.com/mereep11001zzz-sketch/livs/blob/e548865f100b1613a5a176a2d68e57eb13b1182a/docs/design/human-liv-g1-design-validation-r01/dv01/views/r05/F01-facial.jpg)を取得・目視。[観測点台帳](https://github.com/mereep11001zzz-sketch/livs/blob/e548865f100b1613a5a176a2d68e57eb13b1182a/docs/design/human-liv-g1-design-validation-r01/dv01/qa/visibility-r05/read-classes.csv)と[再集計](visibility-audit-r05.json)。R01と原画点の条件一致（両41行）。M明確32/32・推定3/3、F明確24/24・推定6/7。女性の明確な耳垂はR04の11.5px→4.851px、髪で隠れた耳輪推定36.617pxは対応不明のまま。耳垂測定の[輪郭照合](https://github.com/mereep11001zzz-sketch/livs/blob/e548865f100b1613a5a176a2d68e57eb13b1182a/docs/design/human-liv-g1-design-validation-r01/dv01/qa/visibility-r05/lobe-readback.json)も保存。技術報告では2姿勢範囲で指摘なし。男性の口輪郭/鼻翼に改善が見えるが眉と眼窩・顎下の面、女性の眼球まぶた・鼻と頬・唇の立体はまだ採用原画との差が大きい。外観未合格、独立R05レビューは固定点未保存。新ハイブリッド造形・T02/T03を現行作業に反映指示済み。実ゲーム0/115。

## 09:49 JST｜R05四面比較・断面の同一原本照合
[男性下着四面](https://github.com/mereep11001zzz-sketch/livs/blob/a2c141f75bab561d78ff5e1863594677a460a330/docs/design/human-liv-g1-design-validation-r01/dv01/views/r05/M01-S01.jpg)・[女性下着四面](https://github.com/mereep11001zzz-sketch/livs/blob/a2c141f75bab561d78ff5e1863594677a460a330/docs/design/human-liv-g1-design-validation-r01/dv01/views/r05/F01-S01.jpg) と男女頭断面を目視確認。図中の着色された人物は参考補完図で、線が灰色実原本の投影。S01の補完図上の仮縮尺・姿勢/服差を保持した比較では男性側面のIoU左73.83→86.05%、右76.59→87.05%、女性左69.04→80.50%、右58.94→69.48%。真の人体の奥行・正解形状や外観採点と混同しない。 [独立断面検査](https://github.com/mereep11001zzz-sketch/livs/blob/a2c141f75bab561d78ff5e1863594677a460a330/docs/design/human-liv-g1-design-validation-r01/dv01/qa/section-test-r05.json) は男女2姿勢で783,256点、保存実断面と原本の幾何/丸め範囲の照合、幅外0、行エラー0（制作側報告）。これは同一原本との整合に限った結果であり、内部解剖、姿勢変形、原画の外観合格は未確認。[集計](sections-audit-r05.json)。実ゲーム0/115、作業継続。

## 10:04 JST｜R05の独立レビューとハイブリッド局所修正へ
[独立先行レビュー](https://github.com/mereep11001zzz-sketch/livs/blob/57bef624cda86e802ddc2e2e86240f02cb9d1391/docs/design/human-liv-g1-design-validation-r01/dv01/qa/review-r05-initial.md) を確認。男女外観不合格。男性の眉頭〜鼻根/内眼窩の奥行・光のつながり、女性の外上瞼の弧を優先。原画への形状の原因は中程度の確信で陰影/塗りも区別。技術監査4件を別起動で保存JSON同一、男女2姿勢・断面の整合に限る。[男再生成](https://github.com/mereep11001zzz-sketch/livs/blob/57bef624cda86e802ddc2e2e86240f02cb9d1391/docs/design/human-liv-g1-design-validation-r01/dv01/qa/replay-M01-r05.json)・[女再生成](https://github.com/mereep11001zzz-sketch/livs/blob/57bef624cda86e802ddc2e2e86240f02cb9d1391/docs/design/human-liv-g1-design-validation-r01/dv01/qa/replay-F01-r05.json) は原本・撮影版・別生成の姿勢署名一致、blendファイルのバイト一致ではない。新方式に沿って女性の[上瞼局所D候補](https://github.com/mereep11001zzz-sketch/livs/blob/57bef624cda86e802ddc2e2e86240f02cb9d1391/docs/design/human-liv-g1-design-validation-r01/dv01/F01/lid-study-r06/README.md) はB/C/D候補の同条件比較、外側の弧を早く下ろし瞳中央開き不変、対象4,292頂点/外周449固定・別起動の対象外一致/別トポロジー等4拒否、感覚的印象差は小さく側面の形が残る。R06完成/外観合格・実ゲームは未確認。男性は眉根の局所制御面作業中。新技能を読んだ記録はあるがA/B効能評価ではない。

## 10:19 JST｜R06実画像と独立レビュー
[独立第6稿レビュー](https://github.com/mereep11001zzz-sketch/livs/blob/c2471c341e4df95a9978d66f2cef3e6389545afd/docs/design/human-liv-g1-design-validation-r01/dv01/qa/review-r06-initial.md)・[男性顔](https://github.com/mereep11001zzz-sketch/livs/blob/c2471c341e4df95a9978d66f2cef3e6389545afd/docs/design/human-liv-g1-design-validation-r01/dv01/views/r06/M01-facial.jpg)・[女性顔](https://github.com/mereep11001zzz-sketch/livs/blob/c2471c341e4df95a9978d66f2cef3e6389545afd/docs/design/human-liv-g1-design-validation-r01/dv01/views/r06/F01-facial.jpg)を取得し、顔比較図を目視、本人へ直接添付した。両者とも外観不合格。同じ原画座標・読取幅・可視性・比較区分の各41行をR05と照合。M明確32/32推定3/3、F明確22/24推定6/7。F鼻翼左右の幅外は8.702/7.325px、R05→R06で実鼻の形が拡大したと断定できない（鼻翼と頬の陰影の読取変化、別光・断面確認）。男性眉間/鼻根・女性外上瞼は改善、男性の下瞼平行な影・顎下の面、女性鼻翼・頬・耳根と全身の脇/肩/衣服端が未合格。R05/06の全身輪郭台帳は各人バイト一致、衣装/眼球/カメラハッシュ同一という別担当報告。
[断面再検査](https://github.com/mereep11001zzz-sketch/livs/blob/c2471c341e4df95a9978d66f2cef3e6389545afd/docs/design/human-liv-g1-design-validation-r01/dv01/qa/section-test-r06.json) 783,406点（2人×立位182/A35平面）で幅外・未解決・行不一致0、制作/撮影の原本4件を別Blender起動で監査再取得し保存JSON一致したとの独立記録（2静止姿勢・標本距離と断面の範囲だけ）。[独自再集計](visibility-audit-r06.json)。同一人物性・解剖学的正しさ・動的接触・実ゲームは保証しない。既存Cloudは引き続き同じターンで修正継続。スキル比較Cloudも同じinProgressで専用枝未取得。実ゲーム0/115。

## 10:34 JST｜R07途中と頬の遮蔽境界の再読取
[男性顔実図](https://github.com/mereep11001zzz-sketch/livs/blob/476c57aac2591a6c23baf7fd37277f59186ab65b/docs/design/human-liv-g1-design-validation-r01/dv01/views/r07/M01-facial.jpg)・[女性顔実図](https://github.com/mereep11001zzz-sketch/livs/blob/476c57aac2591a6c23baf7fd37277f59186ab65b/docs/design/human-liv-g1-design-validation-r01/dv01/views/r07/F01-facial.jpg) 取得・目視しR06との同一41行/人で原画点・読取幅・区分が一致。[独立再集計](visibility-audit-r07.json)。M明確32/32推定3/3、F明確24/24推定4/7。女性鼻翼の読取幅外2点は解消、推定頬輪郭2点と隠れた耳輪が幅外。新しい[頬の遮蔽境界再検査](https://github.com/mereep11001zzz-sketch/livs/blob/476c57aac2591a6c23baf7fd37277f59186ab65b/docs/design/human-liv-g1-design-validation-r01/dv01/F01/cheek-read-r07/README.md)ではR06・R07同一カメラ下でV195の左右U101.335/247.566、原画との差−2.665/−1.434px、199境界候補一致・外側155394本レイ同一、別起動1152本に三角形番号差なし。旧手読みは異なる高さで、推定頬点を造形が退行した証拠にしない。既存の手読み台帳は上書きせず、遮蔽/付け根/画角の不確かさを別判定。男女同一性・外観未合格、R07全体独立レビュー未取得、実ゲーム未合格。既存Cloud作業継続中。

## 10:49 JST｜R07全体独立レビュー・別照明の初回検査
[独立第7稿](https://github.com/mereep11001zzz-sketch/livs/blob/37e0afceffb7c54cfd7c873a60cc404e36e9c245/docs/design/human-liv-g1-design-validation-r01/dv01/qa/review-r07-initial.md)を取得。両者外観未合格/同一人物性保留。男性の下瞼の二重線改善（縦断急変最大右1.3721→0.9931mm、左1.4254→0.9925mm）、女性小鼻から頬への戻り改善。男性の眉頭/目頭の硬さ、女性の外眼角から頬骨の切り返し、全身脇・膝・布端は残る。22画像の同版原本/カメラ/ハッシュ確認を記録。F推定頬左右の旧手読み違いは同高さの遮蔽計測で退行と断定しない。[同原本断面](https://github.com/mereep11001zzz-sketch/livs/blob/37e0afceffb7c54cfd7c873a60cc404e36e9c245/docs/design/human-liv-g1-design-validation-r01/dv01/qa/section-test-r07.json)783,302点、前稿幅と同一基準の丸め範囲。さらに[別光初回検査](https://github.com/mereep11001zzz-sketch/livs/blob/37e0afceffb7c54cfd7c873a60cc404e36e9c245/docs/design/human-liv-g1-design-validation-r01/dv01/qa/review-light-first.md)はR03男女/F04各16枚計48の実画像、3モード各15の不整合拒否、男性の鼻・膝の局所が反転光でも残る事実を確認。旧版の再検査であり新稿の全別光・動的検査・解剖の合格ではない。Cloudは既存同一G1ターン作業継続。

## 11:01 JST｜本人要望・R07全体外観レビュー
[修正優先順位と根拠画像](visual-review-r07-next.md)：男女とも不合格。全体の質量・顔の面のつなぎ/手足の局所形状・材質と造形の区別。本人の意向でヒトリヴ中心に戻り、店舗や他章の詳細化は保留。既存Cloud作業はR07を保存し、原画と局所実物の比較を優先。
