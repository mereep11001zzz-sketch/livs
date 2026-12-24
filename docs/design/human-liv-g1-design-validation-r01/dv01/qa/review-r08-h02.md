# DV01　第8稿のまぶたの操作試験　独立した画像確認

**閉眼は男女とも不合格。** 初回の仮説を修正した `rim` では、90%入力時に眼の両端に残る大きな窓が縮んだ。98%入力では細い線に見えても眼球の露出がある。100%は初回、修正案ともに交差し棄却。閉じた見本に使える画像はない。固定した第8稿の顔の判定、表情や動作の採用とは切り分ける。

## 確認範囲

先に交差棄却と90%で開きが残ることを聞き、初回M01の25・55・90、修正案F01の55・90・98は断面の詳細数値より先に実画を見た。その他は画像と数値が揃った順に確認。制作担当とは別の目視だが、全条件を伏せた比較ではない。画角ごとに縮小して比較し、両眼正面の一部を等倍以上でも見た。下表で正面は両眼、斜めは本人右寄りの単一材・反転光、原画角は全顔を示す。

|試験と入力|M01|F01|
|---|---|---|
|test / rest|[正面](../parts/h02/test/M01/renders/rest-eyes.png)・[斜め](../parts/h02/test/M01/renders/rest-eye_q.png)・[原画角](../parts/h02/test/M01/renders/rest-art_head.png)|[正面](../parts/h02/test/F01/renders/rest-eyes.png)・[斜め](../parts/h02/test/F01/renders/rest-eye_q.png)・[原画角](../parts/h02/test/F01/renders/rest-art_head.png)|
|test / right|[正面](../parts/h02/test/M01/renders/right-eyes.png)|[正面](../parts/h02/test/F01/renders/right-eyes.png)|
|test / raised|[正面](../parts/h02/test/M01/renders/raised-eyes.png)・[斜め](../parts/h02/test/M01/renders/raised-eye_q.png)・[原画角](../parts/h02/test/M01/renders/raised-art_head.png)|[正面](../parts/h02/test/F01/renders/raised-eyes.png)・[斜め](../parts/h02/test/F01/renders/raised-eye_q.png)・[原画角](../parts/h02/test/F01/renders/raised-art_head.png)|
|test / partial25|[正面](../parts/h02/test/M01/renders/partial25-eyes.png)|[正面](../parts/h02/test/F01/renders/partial25-eyes.png)|
|test / partial55|[正面](../parts/h02/test/M01/renders/partial55-eyes.png)・[斜め](../parts/h02/test/M01/renders/partial55-eye_q.png)|[正面](../parts/h02/test/F01/renders/partial55-eyes.png)・[斜め](../parts/h02/test/F01/renders/partial55-eye_q.png)|
|test / partial90|[正面](../parts/h02/test/M01/renders/partial90-eyes.png)・[斜め](../parts/h02/test/M01/renders/partial90-eye_q.png)|[正面](../parts/h02/test/F01/renders/partial90-eyes.png)・[斜め](../parts/h02/test/F01/renders/partial90-eye_q.png)|
|test / combined|[正面](../parts/h02/test/M01/renders/combined-eyes.png)|[正面](../parts/h02/test/F01/renders/combined-eyes.png)|
|rim / wider|[正面](../parts/h02/rim/M01/renders/wider-eyes.png)・[斜め](../parts/h02/rim/M01/renders/wider-eye_q.png)・[原画角](../parts/h02/rim/M01/renders/wider-art_head.png)|[正面](../parts/h02/rim/F01/renders/wider-eyes.png)・[斜め](../parts/h02/rim/F01/renders/wider-eye_q.png)・[原画角](../parts/h02/rim/F01/renders/wider-art_head.png)|
|rim / rim55|[正面](../parts/h02/rim/M01/renders/rim55-eyes.png)・[斜め](../parts/h02/rim/M01/renders/rim55-eye_q.png)|[正面](../parts/h02/rim/F01/renders/rim55-eyes.png)・[斜め](../parts/h02/rim/F01/renders/rim55-eye_q.png)|
|rim / rim90|[正面](../parts/h02/rim/M01/renders/rim90-eyes.png)・[斜め](../parts/h02/rim/M01/renders/rim90-eye_q.png)|[正面](../parts/h02/rim/F01/renders/rim90-eyes.png)・[斜め](../parts/h02/rim/F01/renders/rim90-eye_q.png)|
|rim / rim98|[正面](../parts/h02/rim/M01/renders/rim98-eyes.png)・[斜め](../parts/h02/rim/M01/renders/rim98-eye_q.png)|[正面](../parts/h02/rim/F01/renders/rim98-eyes.png)・[斜め](../parts/h02/rim/F01/renders/rim98-eye_q.png)|

- 第8稿の [M01](../M01/r08/readback.json) と [F01](../F01/r08/readback.json) からの静止試験。初回は各13枚、修正案は各9枚の計44枚。[初回の男性](../parts/h02/test/M01/renders/renders.json)・[女性](../parts/h02/test/F01/renders/renders.json)、[修正案の男性](../parts/h02/rim/M01/renders/renders.json)・[女性](../parts/h02/rim/F01/renders/renders.json) の各台帳で、撮影版、カメラ、試した形状、画像のSHA-256と照明・材質の区分を検算した。
- 全画角704角、24サンプル。初回の無操作 `rest` は男女とも、原画角が保存済みの `finish/original-art_head.png`、単一材の斜めが `relief/mirror/eye_q.png` とRGBA全画素一致。本人右だけを動かした `right` の正面では、画面右半分は無操作と全画素一致。左半分では変化がある。
- E07 の両側同時操作 `raised` では両者とも瞳の上にまぶたが少しかぶり、逆向きの `wider` で軽く戻る。原画角の全顔での差は小さい。本人右の開きの最大は操作→中立→逆操作で M01 が 12.02→12.79→13.56 mm、F01 が 15.46→16.19→16.82 mm。入力値と実際の開きは別に扱う。見開きの印象や上まぶたの折れが、開口の調整だけで決まるとはいえない。

## 目視と副作用

**M01**　初回25%で外側が水平になりはじめ、55%と `combined` で眼の内側の細い折れが強くなる。90%では目頭の黒い三角と外側の小窓に加え、眉下の暗い帯が中央から下へ張り出す。斜めの単一材で眉下が浅く窪んで見える。修正案は55%で上まぶたの縁が滑らかになり、90%以降は目頭のわずかな折れと眉下の張り出しが残る。眉からまぶたへ変形が及ぶ範囲の再確認が必要。確信度は線と帯が高、面と色の寄与の分離が低。

**F01**　初回55%と `combined` で上まぶた外側の濃い帯が山になり、90%で眼球が露出した窓と濃い面が並ぶ。単一材の反転光でも上側が縁のように隆起しており、暗さの全てを色だけに帰せない。修正案の55%は上縁が外側で一段曲がり、90%でも白い三角が残る。98%では暗い帯の幅にむらがあるが、単一材の斜めでは細い線に見える。まぶたの縁に沿う表面の移動と、その上の折れがどの位置へ畳まれるかを別々に追う必要がある。確信度は窓と山が高、線からの接触判断は不可。

## 気づきにくい隙間

[前方から見た断面の開きと画像の照合](lid-image-r08.csv) で各Xの上下端のZ差を読み直し、正面カメラ幅158 mm、画像幅704 pxで換算した。表は本人の右／左。最大位置は画面左上を原点とする画素座標の概数。塗色や光の影響を受ける明線の太さとは異なる。

|人物|初回90%の最大 px|修正90%の最大 px|修正98%の最大 px|修正98%の最大位置|修正98%で1 px未満の標本／露出標本|
|---|---|---|---|---|---|
|M01|15.41／14.84|5.71／5.70|2.64／3.22|(278,378)／(419,378)|92/155 ／ 99/162|
|F01|15.13／14.64|7.22／7.25|3.05／2.51|(98,353)／(432,385)|54/158 ／ 55/165|

初回の90%で内側に残る窓を主に疑っていたが、F01本人右の最大は外側にあった。修正案でも98%入力で中央だけ見れば両側の最大を見落とす。100%の交差対は初回 [M01](../parts/h02/test/M01/summary.csv) 4686・[F01](../parts/h02/test/F01/summary.csv) 291、修正 [M01](../parts/h02/rim/M01/summary.csv) 25・[F01](../parts/h02/rim/F01/summary.csv) 17。両眼を合わせた件数で、左右欄を加算しない。交差した形には開き幅の数値を付けなかった。標本間や斜めからの全接触も未証明。

## 再検査

`dv01` から `python3 -B qa/lid_image_r08.py > lid-image.csv`。[コード](lid_image_r08.py) は画像の読み取りと既存断面表の独立検算を行う。交差対自体の再計算や瞬目の連続動作は含まない。

表示上の暗い帯を追うため、正面でM01は眉下60×10 px、F01は眼の外寄り40×60 pxの窓を左右に固定した。詳しい位置はCSVの u、v、w、h。RGBの重みを 0.2126、0.7152、0.0722 とし、8ビット換算で100未満の画素数は初回90%→修正90%の M01 が 570→467／540→206、F01 が 1149→486／1112→437。F01は閾値80・120でも減る。M01本人右の80未満は逆に277→420で、最も濃い部分まで一様に弱まったとは言えない。この計数には影・眉・睫毛・虹彩が入り、成分を分離できない。
