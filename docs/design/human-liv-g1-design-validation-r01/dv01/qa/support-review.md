# 第9稿の支持面試作　独立判定

**両者とも今回の試作を見送り、第9稿を検証の基準として残す。第9稿も原画の本人としては未合格。** M01 は鼻根を横切る陰が下へ移り、眉頭の上が二つの面に分かれて見える。F01 は上縁の弧が改善した一方で目頭下に小さな切り返しが生じた。通常の原画角で表情の力が抜けたとは判断できない。

[採用原画](../../../human-liv-adult-reference-r02/original-concept.png) と匿名化した20対の [初読](support-first.md) を固定し、次に [対応表](support-order.json) と撮影台帳を開いた。各行で左画像がA、右画像がB。下表では第9稿・試作に並べ替え、文字から実画像を開ける。各組の優位は初読のまま記した。全顔、接写、斜め、別光は関連した観察であり、独立した投票数には使えない。前回までに第9稿の顔と課題を見ているため、完全に初見の観察者による比較ではない。

## M01　眉間と眼窩の境　H02・H04

第9稿が9対、保留が2対。通常の原画角での差は小さい。試作で眉頭間の窪みが浅くなっても、その下に幅広い帯ができる。単一材では、左右の眉頭上にもう一つ細い弧が見えた。顔の緊張は薄れず、上の弧は通常材の濃い眉に重なると見分けにくい。真横の眉上端の角は片側の印象で、原画の真値は得られない。

|画角|第9稿|試作|初読での優位|
|---|---|---|---|
|`gray-art_head`|[A](../M01/r09/renders/1-art_head.png)|[B](../M01/support-study/fan/regular-art_head.png)|第9稿 微差・低|
|`gray-eyes`|[B](../M01/r09/renders/1-eyes.png)|[A](../M01/support-study/fan/regular-eyes.png)|保留|
|`gray-head_q35`|[B](../M01/r09/renders/1-head_q35.png)|[A](../M01/support-study/fan/regular-head_q35.png)|第9稿 微差・中|
|`gray-head_q-35`|[A](../M01/r09/renders/1-head_q-35.png)|[B](../M01/support-study/fan/regular-head_q-35.png)|第9稿 微差・中|
|`gray-head_right`|[B](../M01/r09/renders/1-head_right.png)|[A](../M01/support-study/fan/regular-head_right.png)|第9稿 局所・低|
|`saved-art_head`|[A](../M01/r09/relief/saved/art_head.png)|[B](../M01/support-study/fan/saved-art_head.png)|第9稿 局所・中|
|`mirror-art_head`|[A](../M01/r09/relief/mirror/art_head.png)|[B](../M01/support-study/fan/mirror-art_head.png)|第9稿 局所・中|
|`saved-head_q35`|[A](../M01/r09/relief/saved/head_q35.png)|[B](../M01/support-study/fan/saved-head_q35.png)|第9稿 局所・中|
|`mirror-head_q35`|[B](../M01/r09/relief/mirror/head_q35.png)|[A](../M01/support-study/fan/mirror-head_q35.png)|第9稿 局所・中|
|`saved-eye_q`|[A](../M01/r09/relief/saved/eye_q.png)|[B](../M01/support-study/fan/saved-eye_q.png)|第9稿 局所・中|
|`mirror-eye_q`|[B](../M01/r09/relief/mirror/eye_q.png)|[A](../M01/support-study/fan/mirror-eye_q.png)|保留|

- [断面](../M01/support-study/sections.csv) で高さ Z の上下3 mmずつを中央の Y と結び、上側の傾きから下側の傾きを引いて検算。正中 Z1696 mm の曲がりは +29.67° → +0.52° に減ったが、Z1690.5 mm では +16.30° → +30.89°。Z1691 mm では本人右 X12 mm で +36.42° → +51.46°、本人左 X−12 mm で +27.45° → +42.06°。中央を緩めた下側で両眼角上へ戻る向きが急になる。
- [明度記録](../M01/support-study/tone.csv) の画素位置から各画像の5×5の中央値を再読。単一材の原画角で正中 Z1698 は保存光149 → 178、反転光152 → 180。同じ正中の Z1694 は187 → 175、188 → 176。高さごとに変化の向きが逆で、中心を上下左右各1 pxずらした9通りの範囲も旧・新で重ならない。目視した横陰の移動と整合する。右 X12・Z1691 の両眼寄りは192 → 191で、範囲190〜194と188〜193が重なる。曲がりが強い場所をそのまま暗点とみなす根拠はない。
- [開き](../M01/support-study/aperture.csv) は384行で差0。試作の上下の明暗の変化を開口量では説明できない。眉頭上の二重の弧も同じ変形で現れたが、その原因を個々の操作へ分離できていない。

## F01　上まぶた中央から外側、目頭下　H02

試作に上縁または局所の良さを認めたのが5対、第9稿が2対、保留が2対。上まぶたが虹彩の上を滑らかに渡るところに限ると試作が良い。通常の原画角と右35°では目頭の下に暗点や短い突起が見え、斜め寄りでは下縁が上へ返る。全顔で見開いた印象は解消していない。単一材の2光でも内側の段が見える。眼球の反射と瞳孔の見え方は [別の比較](eye-light-observation.md) に分けた。

|画角|第9稿|試作|初読での優位|
|---|---|---|---|
|`gray-art_head`|[A](../F01/r09/renders/1-art_head.png)|[B](../F01/support-study/result/views/gray-art_head.png)|第9稿 微差・低|
|`gray-eyes`|[B](../F01/r09/renders/1-eyes.png)|[A](../F01/support-study/result/views/gray-eyes.png)|試作 上縁のみ・中|
|`gray-head_q35`|[A](../F01/r09/renders/1-head_q35.png)|[B](../F01/support-study/result/views/gray-head_q35.png)|第9稿 微差・低|
|`gray-head_q-35`|[B](../F01/r09/renders/1-head_q-35.png)|[A](../F01/support-study/result/views/gray-head_q-35.png)|試作 上縁のみ・低|
|`gray-eye_q`|[A](../F01/r09/renders/1-eye_q.png)|[B](../F01/support-study/result/views/gray-eye_q.png)|保留|
|`saved-art_head`|[B](../F01/r09/relief/saved/art_head.png)|[A](../F01/support-study/result/views/saved-art_head.png)|試作 上縁のみ・中|
|`mirror-art_head`|[B](../F01/r09/relief/mirror/art_head.png)|[A](../F01/support-study/result/views/mirror-art_head.png)|試作 上縁のみ・中|
|`saved-eye_q`|[B](../F01/r09/relief/saved/eye_q.png)|[A](../F01/support-study/result/views/saved-eye_q.png)|試作 局所・中|
|`mirror-eye_q`|[A](../F01/r09/relief/mirror/eye_q.png)|[B](../F01/support-study/result/views/mirror-eye_q.png)|保留|

- [正投影の断面](../F01/support-study/result/sections.csv) の上縁が最も高い X を読み直すと、右 +41.84 → +36.09 mm、左 −43.14 → −39.64 mm。いずれも瞳側へ寄る。[原画角の記録](../F01/support-study/result/measure.json) では瞳中央の開きは右17.66 → 17.53、左17.57 → 17.49 登録画素。虹彩上端の隠れる量も右2.61 → 2.28、左2.34 → 2.06と減った。中央の高さの差が小さくても、虹彩との重なりが変わるため、上縁を滑らかにしただけで視線が穏やかになるとは限らない。
- [下縁の記録](../F01/support-study/result/inner.csv) の内側1/4区間で、断面表から両端を結ぶ直線の高さを引き直した。上に出る最大量は右0 → 0.751 mm、左0 → 0.885 mm。端を保ちつつ手前だけが上がり、初読で内端下に見えた小さな段と対応する。原画角で瞳より下の鼻側の白目も、右93.75 → 77.06、左88.81 → 72.94 登録画素²と減る。上縁と下縁の寄与を単独で調べた結果ではない。

## 照合範囲

[男性](../M01/support-study/fan/dict.json)・[女性](../F01/support-study/result/views/views.json) の台帳、匿名画像、対応表、第9稿と試作の実画像の SHA-256 を突き合わせ、全40枚で一致した。いずれも第1フレーム、通常材48サンプル、単一材24サンプル。原画角の読みを優先した。数値は記録した断面と実画像の上記の位置での検算、および作者の台帳の引用。新たな形状、撮影、閉眼や全身の再検査は加えていない。
