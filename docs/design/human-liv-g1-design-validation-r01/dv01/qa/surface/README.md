# 輪郭から見えない差の検査

[第7稿の指摘](https://github.com/mereep11001zzz-sketch/livs/blob/1788c26eba8511825fd97eacdbb713ee1e43574b/docs/design/human-liv-g1-design-validation-r01/visual-review-r07-next.md) と [S01 の反例](https://github.com/mereep11001zzz-sketch/livs/blob/c006115357c9d22b43a9f279b5b4d7dc6018a659/docs/design/livs-skill-eval-r01/findings.md) に基づく追加診断。S01 の四面マスクは一致したが、同一頂点の移動は最大 10.419 mm、約 5 mm の弧の距離は最大 8.066 mm。これらは異なる量で、どちらにも人体の許容値を与えていない。

## 撮影とは独立に切る

[比較位置の固定](https://github.com/mereep11001zzz-sketch/livs/commit/bb075735ac21bf37be9fe723fb29f7d09140902d) は第7稿だけを使った。人物ごとの [M01](M01-plan.json) と [F01](F01-plan.json) の座標は mm、X 正が本人の右、Y 正が前、Z 正が上。関節中心は内部配置の提案。顔の基点には表面に投影した点も含む。髪の奥や下着で隠れた形は補完。高さの基準は足底に置いた。

- 姿勢 1 は立位、2 は A。各姿勢で Z = 1.37 + 3k mm とし、M は 600 面、F は 567 面。各部の観察範囲は基点に近い連続 45 面。高さの重なりがあるので各窓を足して断面総数にしない。同じ高さにある別の部位が最大になる場合もある。
- 縦断面は立位 53、A 14。前方または左右の外側へ 45° 傾けた水平軸 u と上方向 v が作る平面。原点を法線 n 方向へ一律 0.00073 mm ずらし、正中部等の頂点との一致を避ける。各点の復元は center + n × 0.00073 + u × U + v × V。half_u と half_z は図の観察窓。新稿の形状に合わせて窓を再設定しない。
- Blender で再読した三角面の辺と平面を交差させ、共通辺の ID から全周を順にたどる。0 個のループ、複数の島、空洞も記録する。体、眼球、下着は別々。眼球は縦断のみ。切断曲線の NPZ は平面名ごとに U,V の二列を持ち、両列の NaN が一周の終端。抜けているキーはその構造の範囲外。

## 距離の意味と限界

[両方向の計算](../arc_probe.py) は各周を等弧長で区切り、その中点から相手の同じ構造の全線分へ [直交射影と端点](../arc_distance.cpp) の最近距離を求める。点間隔は最大 0.25 mm。弧 3、5、10 mm に近い整数個の区間で二乗平均平方根を計算し、始点を一つずつずらして閉曲線の折り返しも調べる。短い周は一度だけ使い、実際の弧長も残す。最近線分は別の周に移ることがあり、対応頂点の移動量や解剖学的な厚みとは別の量である。相手側の周がない場合は測定不能。最大値の改善を造形合格には使わない。

[数値試験](fixture.json) では、全線分を調べる別計算と木構造による検索を、長さゼロの線分を含む 1,023 本と 336 点で比較した。最大距離差は 2.85 × 10⁻¹⁴ mm 未満。点順や細分を変えた同じ正方形と、2.25 mm 平行移動した正方形も照合した。軸方向の最大幅と奥行きを保つ仮想曲線では、10 mm のへこみに対して約 5 mm の弧で 9.723 mm。刻みと起点で 9.722〜9.723 mm の違いが出る。この検査用曲線を人物の生成に使っていない。人体の観測精度や許容範囲は導出していない。

## 再現

DV01 直下から。BUILD は別プロセスで作った評価済みのメッシュを「版 / 人物 / meshes」に置くディレクトリ。WORK は空の一時ディレクトリを使う。検査プログラムには Python の最適化オプションを付けない。

```sh
export OPENBLAS_NUM_THREADS=1
python3 -B qa/slice_plan.py qa/surface
python3 -B qa/arc_probe.py "$WORK/fixture.json"
python3 -B qa/span_sections.py "$BUILD" "$WORK" M01 r07
python3 -B qa/span_sections.py "$BUILD" "$WORK" F01 r07
```

[比較の観察順](../review-r08-criteria.md) と分けて記録する。目視、法線、断面、接続、手や足の寸法、眼球や下着との交差を併用する。

## 第8稿と第9稿を比べる

**男性は胸から脇へ返る面、女性は下唇から顎にかけての支持面が大きく変わった。** 両者とも目の力を抜いたときの本人像は [独立目視](../index-r09.md) で未合格。ここでは断面の差と、同じ頂点や辺上の点が実際に動いた量を別々に読める。

|同じ位置の断面と法線|M01|F01|
|---|---|---|
|頭皮と額・鼻・口から顎の下、うなじ|[中央](track-r09/plates/M01-core.png)|[中央](track-r09/plates/F01-core.png)|
|眉頭、眼球と瞼、目尻から頬|[右](track-r09/plates/M01-face-R.png)・[左](track-r09/plates/M01-face-L.png)|[右](track-r09/plates/F01-face-R.png)・[左](track-r09/plates/F01-face-L.png)|
|小鼻・口角・顎角・耳垂・首|[右](track-r09/plates/M01-mouth-R.png)・[左](track-r09/plates/M01-mouth-L.png)|[右](track-r09/plates/F01-mouth-R.png)・[左](track-r09/plates/F01-mouth-L.png)|
|診断してから選んだ追加断面|[左右目頭、鼻柱、顎、脇の2姿勢](focus/plates/M01-focus.png)|[眉、左右目尻、顎、別構造の脚口](focus/plates/F01-focus.png)|
|全周・縦断の台帳|[水平](r08-r09/M01/horizontal.csv)・[縦](r08-r09/M01/vertical.csv)|[水平](r08-r09/F01/horizontal.csv)・[縦](r08-r09/F01/vertical.csv)|
|本人内の追跡と非対象部の保全|[頂点](track-r09/M01/vertices.csv)・[断面](track-r09/M01/crossings.csv)・[寸法](track-r09/M01/lengths.csv)|[頂点](track-r09/F01/vertices.csv)・[断面](track-r09/F01/crossings.csv)・[寸法](track-r09/F01/lengths.csv)|

[第7稿からの132窓](track/plates/index.csv) と [第8稿からの顔60窓](track-r09/plates/index.csv) は第7稿の切断計画を共用した。別に、先に決めた断面が強い折れや脇の大きな変化を外すことがあるため、[12窓](focus/plates/index.csv) を追加した。後から選んだ位置は平均的な変化を代表しない。原点を第8稿の頂点または辺の中点に固定。辺に垂直な断面の軸は人物の上下と異なり、[男性](focus/M01/plan.json)・[女性](focus/F01/plan.json) の u・v・n が定義になる。別部品のブラ・パンツ・眼球と体表を一つの線にまとめていない。

### 断面を読み直した結果

1. **水平の連続断面**　両姿勢・男女の身体で2,334面、下着で474面。2,808件の比較で周の数に変更なし。約5 mmの弧での距離の最大は男性の体で3.345 mm（高さ1330.37 mm）、女性の体で2.223 mm（1492.37 mm）、女性パンツで0.784 mm（913.37 mm）。断面全体の最大がどの部位かは周と座標を確認する。
2. **縦断の表面**　身体134、眼球32、下着18の計184件。同じ V で固定窓内の最大 U を選び、0.5 mmごとに記録。1、2、5、10 mmの前後の点から断面の法線、弦の転角、曲率を求めた。男性のA姿勢で左右肩に各2標本、旧稿しか交点を持たない場所があった。[調査](r08-r09/window-check.csv) で窓の半幅だけを109から130 mmに広げ、全4点が新稿の U 約109.056〜109.174 mmにあると確認。比較範囲の外に出た点で、体表の穴ではない。元の欠測は変更していない。
3. **同じ表面の追跡**　各本人・各層で三角形の並びを照合。第8稿の断面点を元の辺の内分比で第9稿へ運んだ。旧点へ戻す計算誤差の最大は両者とも 8 × 10⁻¹² mm 未満。面外へ動けば移動先は新しい切り口と離れるので、線は毎回切り直し、針は元の点と移動先の表面法線を描いた。点の法線の回転と、隣接する三角形の折れ角と、曲率は別の量。
4. **追加した断面**　[男性](focus/M01/motion.csv) の脇の移動は最大3.360 mm、うち面外成分の最大2.376 mm。左右目頭の最大は右1.190・左1.375 mm。[女性](focus/F01/motion.csv) の下唇下は2.224 mm、左右の目尻付近の4 mm窓は右0.085・左0.042 mm。微小な移動でも [目尻の隣接面の折れ角](../review-r09-local.md) は変わった。パンツは左外側の突起が引き、右後ろに短く急な折れが残る。体の曲面への変更と混同しない。
5. **既存の寸法**　男性126件すべて、女性124件の長さの記録が一致。変わった2件は女性の口角間 +0.0001 mm、口裂中央から下唇下端 −0.3075 mm。両者の眼球頂点、瞳の印、関節の印、手足の寸法を保持。別姿勢の変形途中が成立するかは未確認。

### 追加検査の再現

前の手順と同じ BUILD と WORK を使用。作業用コピーで以下を実行する。水平断面の大きな配列は一時作業先、縦断面と集計・図はこの資料内に保存される。

```bash
set -eu
export OPENBLAS_NUM_THREADS=1
for p in M01 F01
do
  for rev in r08 r09
  do
    python3 -B qa/span_sections.py "$BUILD" "$WORK" "$p" "$rev"
  done
  python3 -B qa/span_compare.py "$WORK" qa/surface/r08-r09 "$p" --pair r08 r09
  python3 -B qa/correspondence.py "$BUILD" qa/surface/r08-r09 qa/surface/track-r09 "$p"
done
python3 -B qa/window_probe.py qa/surface/r08-r09
python3 -B qa/preserved_lengths.py --root qa/surface/track-r09
python3 -B qa/trace_plates.py qa/surface/track-r09/plates --pair r08-r09 --kinds core face mouth
python3 -B qa/focus_sections.py "$BUILD"
python3 -B qa/focus_plates.py
```

第9稿の追加12窓では計1,673点を追跡した。試写キャッシュと保存後の通常画像から個別に作った図と台帳、入力一覧は全バイト一致。旧稿にも使う描画処理を共通化し、第7稿→第8稿の男性正中6窓を再作成して既存のPNGと照合した。
