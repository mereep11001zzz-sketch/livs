# ヒトリヴ G1　立体と断面　第9稿

**成人 M01 と F01 の設計検証用原本を提出する。両者とも、原画の本人としての外観は未合格。** [採用原画](../../human-liv-adult-reference-r02/original-concept.png) と同じ画角で髪を外した顔を見てから、左右の斜め、全身、実寸の断面へ進める。二人の造形はそれぞれ別の空シーンから始めた。

[資料集を開く　PDF・93ページ](output/pdf/review.pdf)　｜　[顔を重ねる](output/portraits.html)　｜　[断面を選ぶ](output/sections.html)　｜　[設計の78項目と証拠](EVIDENCE.md)　｜　[開き方と再現手順](REPRODUCE.md)

大きなファイルや HTML は GitHub のファイル画面で **Download raw file** を選び、保存して開く。PDF は5ページに顔、26・37ページに男女別の全身、85〜87ページに採用を見送った形状と照明の検査、93ページに原本がある。HTML はオフラインで使える。検査では Chromium に保存済み HTML の内容を渡した。各端末でのファイル直接起動と GitHub の画面上の動作は未確認。

## 四面、原画角、左右の斜め

|開くもの|M01　1800 mm|F01　1700 mm|
|---|---|---|
|原画と実物・四面・断面の一覧|[男性の1枚](M01/r09/review.jpg)|[女性の1枚](F01/r09/review.jpg)|
|採用原画と第9稿の顔|[比較](views/r09/M01-portraits.jpg) ・ [原画角](M01/r09/renders/1-art_head.png) ・ [右35°](M01/r09/renders/1-head_q35.png) ・ [左35°](M01/r09/renders/1-head_q-35.png)|[比較](views/r09/F01-portraits.jpg) ・ [原画角](F01/r09/renders/1-art_head.png) ・ [右35°](F01/r09/renders/1-head_q35.png) ・ [左35°](F01/r09/renders/1-head_q-35.png)|
|頭部と補完四面|[頭部](views/r09/M01-H02.jpg) ・ [局所](views/r09/M01-detail-head.jpg) ・ [断面](views/r09/M01-sections-head.jpg)|[頭部](views/r09/F01-H02.jpg) ・ [局所](views/r09/F01-detail-head.jpg) ・ [断面](views/r09/F01-sections-head.jpg)|
|原本の全身四面|[前](M01/r09/renders/1-body_front.png) ・ [右](M01/r09/renders/1-body_right.png) ・ [後](M01/r09/renders/1-body_back.png) ・ [左](M01/r09/renders/1-body_left.png)|[前](F01/r09/renders/1-body_front.png) ・ [右](F01/r09/renders/1-body_right.png) ・ [後](F01/r09/renders/1-body_back.png) ・ [左](F01/r09/renders/1-body_left.png)|
|上面・下面・手・足|[上](M01/r09/renders/1-body_top.png) ・ [下](M01/r09/renders/1-body_bottom.png) ・ [手](views/r09/M01-detail-hand.jpg) ・ [足](views/r09/M01-detail-foot.jpg)|[上](F01/r09/renders/1-body_top.png) ・ [下](F01/r09/renders/1-body_bottom.png) ・ [手](views/r09/F01-detail-hand.jpg) ・ [足](views/r09/F01-detail-foot.jpg)|
|第8稿 → 第9稿の同条件差|[顔](views/r09/M01-change-face.jpg) ・ [局所](views/r09/M01-change-local.jpg) ・ [立位四面](views/r09/M01-change-body1.jpg) ・ [A姿勢四面](views/r09/M01-change-body2.jpg)|[顔](views/r09/F01-change-face.jpg) ・ [局所](views/r09/F01-change-local.jpg) ・ [立位四面](views/r09/F01-change-body1.jpg) ・ [A姿勢四面](views/r09/F01-change-body2.jpg)|
|編集用とカメラ付きの原本|[編集 .blend](M01/source.blend) ・ [撮影 .blend](M01/r09/study.blend) ・ [男性の生成記録](M01/README.md)|[編集 .blend](F01/source.blend) ・ [撮影 .blend](F01/r09/study.blend) ・ [女性の生成記録](F01/README.md)|
|寸法と断面の台帳|[長さ](M01/r09/measure/lengths.csv) ・ [寸法](M01/r09/measure/dimensions.json) ・ [立位](M01/r09/measure/sections-1.csv) ・ [A姿勢](M01/r09/measure/sections-2.csv) ・ [局所対応](M01/r09/internal/cp-index.csv)|[長さ](F01/r09/measure/lengths.csv) ・ [寸法](F01/r09/measure/dimensions.json) ・ [立位](F01/r09/measure/sections-1.csv) ・ [A姿勢](F01/r09/measure/sections-2.csv) ・ [局所対応](F01/r09/internal/cp-index.csv)|

右・左は本人の側。顔点の `screen_right` は画像右。原画の顔と全身は別の透視、診断用の四面と上下は正投影。成人の表示は男性パンツ、女性ブラとパンツ。衣服は別メッシュ。衣服や髪で隠れた奥行き、横顔、後頭部・耳根は補完案とする。[補完図と姿勢差](views/README.md)を優先順位とともに残した。

## 見た目の判定

|人物|第9稿で改善した箇所|未合格の理由|
|---|---|---|
|[M01](qa/review-r09-M01-first.md)|目頭から鼻側への短い陰と、上腕から脇へ落ちる二重の影が弱まった。|眉間と鼻底の暗部、頬から口角、顎下から首への広い陰が残る。手の親指の厚みとパンツの裾も再検討が必要。|
|[F01](qa/review-r09-F01-first.md)|眉頭と下唇から顎へのつながりがなじみ、外腿の脚口端の突起が小さくなった。|上まぶたの縁、視線と口裂が強い。肩紐付近の陰と手指の重なりが残る。耳輪の推定点は対応が未証明。|

[別担当が第8・9稿の230対を比較](qa/index-r09.md)した。両瞳の中心を登録に使い除外すると、直接見える顔点は男性32/32・女性24/24が読取幅内、平面距離の中央値はそれぞれ 2.5685、1.7515 原画 px。[顔の所見](qa/review-r09-face.md)のとおり、女性の明瞭な耳垂は幅内。髪で隠れた推定耳輪と裸耳最大外端の差 37.848 px を耳全体の移動根拠にしていない。

**採用を見送った案も残した。** [眉間](qa/support/M01-review.jpg)では新しい弧が生じ、[まぶた](qa/support/F01-review.jpg)では目頭下に反りが出た。[匿名20対の結果](qa/support/README.md)から、次に調べるのは正中と両側の縦断面、目頭へ収束する上下の支持面とした。[瞳の明部](qa/eye-light/README.md)は補助光の位置と反射で大きく変わる。光を動かした像や仮の色を形の合格根拠にしていない。

## 技術検査と限界

- [原本4件の直接起動](qa/open-files.json) と [独立した再生成・形状検査](qa/review-r09-technical.md)。Blender 4.3.2 で両姿勢の体表、眼球、下着に外部参照や意図しない開放辺・自己交差・部品間交差を検出せず。撮影版を直接開いた正面は男女とも保存画像と全画素一致。全角度の再描画一致や動作時の接触を保証しない。
- [434平面・1,440輪郭・786,447点](qa/section-test-r09.json) を同版の体表へ戻した。離れた部位を横切る輪を区別した。[別の断面と法線](qa/surface/README.md)で四面の外形に出ない差を追った。内部の関節点・経路・仮厚は配置の提案。骨、筋、臓器の実形、質量や機能は未検証。
- [21領域の設計](parts/README.md)は形状を分断する指示ではない。[目の操作](parts/h02/README.md)と[折れの試験](parts/h02/fold/README.md)は一部のみ。第8稿の完全閉眼で交差し、第9稿でも動作の合格は出していない。個体群の生成、髪、リグ、製品用モデル、実ゲーム 0/115 は今回の対象外。

[本人決定と起点](../README.md) ・ [実行環境と MCP](START.md) ・ [座標と撮影](CONTRACT.md) ・ [初版の記録](FIRST.md) ・ [材料と照明](qa/render-contract-r09.md) ・ [検査コード](qa/release_check.py) ・ [PDFの各ページの出典](output/pdf/sources.json)

作業枝は `work/livs-g1-design-validation-r01`。正式採用、正本の変更、main・製品への反映は行っていない。
