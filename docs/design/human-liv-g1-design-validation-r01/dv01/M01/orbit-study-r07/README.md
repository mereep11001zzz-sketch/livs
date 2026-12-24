# M01 の下まぶたと頬のつながり

[第7稿](https://github.com/mereep11001zzz-sketch/livs/blob/81488c25d8fef81396022deb5269e2ce1c0df1b1/docs/design/human-liv-g1-design-validation-r01/dv01/M01/source.blend) には試案 **B** を用いた。原画角の画面左、本人の右眼を主に調べた。第6稿では目の際の陰と、その下にうっすら並走する帯との間が平らに見えた。瞳や眼裂は固定し、下眼瞼の返りから眼窩の下縁を経て頬骨に続く前面を検討した。

| [正本の顔の切り出し](../../../../human-liv-baseline-r03/approved-M01-face-crop.png) | 第6稿 | 試案 B | 試案 D |
|---|---|---|---|
| ![原画 M01](../../../../human-liv-baseline-r03/approved-M01-face-crop.png) | ![第6稿](R06/art.png) | ![B](B/art.png) | ![D](D/art.png) |

[原画](../../../../human-liv-adult-reference-r02/original-concept.png) の眉間から眼裂までの形と、瞳の直下の明るい縁が短い陰を経て頬に溶ける見え方を優先した。表は各顔の見え方の対比用。原画と試写の余白と倍率は異なる。[頭部補完の六方向](https://github.com/mereep11001zzz-sketch/livs/blob/eac30abf27dc9aaaa283bd2ecc0d2d90f2d0e426/docs/design/human-liv-reference-refresh-r01/M01-head-close-r02.jpg) で、目頭側の面の幅と目尻側の頬骨の受け、見上げでのつながりも確認した。陰の強さや隠れた奥行きは真値にしていない。

## 試作で見た差

| 条件 | 第6稿 | A | B | C | D |
|---|---|---|---|---|---|
| 正面 | ![第6稿](R06/front.png) | ![A](A/front.png) | ![B](B/front.png) | ![C](C/front.png) | ![D](D/front.png) |
| 本人右 35°、上 7° | ![第6稿](R06/cross.png) | ![A](A/cross.png) | ![B](B/cross.png) | ![C](C/cross.png) | ![D](D/cross.png) |
| 正面、左右反転光 | ![第6稿](R06/mirror.png) | ![A](A/mirror.png) | ![B](B/mirror.png) | ![C](C/mirror.png) | ![D](D/mirror.png) |
| 見上げ、反転光 | ![第6稿](R06/up.png) | 未撮影 | ![B](B/up.png) | ![C](C/up.png) | ![D](D/up.png) |
| 通常の濃淡 | [顔](R06/art.png)・[眼](R06/eye.png) | [顔](A/art.png) | [顔](B/art.png)・[眼](B/eye.png) | [顔](C/art.png)・[眼](C/eye.png) | [顔](D/art.png)・[眼](D/eye.png) |
| 左右の追加方向 | [左](R06/left.png)・[右](R06/side.png) | 未撮影 | [左](B/left.png)・[右](B/side.png) | [左](C/left.png)・[右](C/side.png) | [左](D/left.png)・[右](D/side.png) |

1. **第6稿**　目頭から瞳の下へ向かう浅い二段目が、反転光と見上げで目立った。前へ立ち上がった頬の面が一度急に寝てから、再び前へ向かっていた。
2. **A**　頬の立ち上がりを長く取った。二段目は弱まっても、下縁が明るく広く、正面での平板さが残った。原画角と均一な体表の三方向で比較を止めた。
3. **B**　瞳直下では眼窩の下縁をやや低くし、目尻に向けて頬骨の支えを早めに上げた。反転光と見上げで平行な線が弱まり、中央から目頭まで一度だけ面が返る。正面で黒目の下の陰が原画よりやや上寄りに見え、細かい粒状感が残る。
4. **C**　まぶた直下に明るい幅を残し、頬へのつながりを傾きで指定した。全顔で暗い位置が原画に近づいても、寄りではまぶたの下に二本目が現れた。瞳の下 10〜11 mm 付近で、前後の傾きが一度 0 に近づいてから再び下降した。
5. **D**　残す下縁の傾きも測り、そこから頬へ一度で渡るよう C の支持を変更した。目の下の明るい二重線が消え、見上げと反転光で角度のつながりが良い。B より原画に近い高さで陰が回る点から、作者は当初 D を推した。独立レビューで、正面と右斜めにおける黒目の中央下から目頭にかけての幅広い弧が目袋に見えると指摘があった。統括と原画角および寄りを確認し、陰の連続する幅が控えめな B を選んだ。B と D の差は小さく、見え方は継続確認する。

## 明暗の位置と実形状

正面の局所画像で、X 222〜240 の各列と対象行の上下各 1 行を合わせた 57 画素の明度を調べた。8 bit グレースケールの中央値を [照合記録](review.json) に残した。C は一度明るくなり、さらに下で暗くなる。B は一度暗くなってから次第に明るくなる。

| 行 | 第6稿 | A | B | C | D |
|---|---:|---:|---:|---:|---:|
| 140 | 183 | 186 | 181 | 185 | 183 |
| 145 | 186 | 189 | 177 | 193 | 184 |
| 150 | 192 | 186 | 180 | 186 | 180 |
| 155 | 200 | 195 | 189 | 181 | 184 |

原画角の [明度の確認](orbit_lightness.py) では両瞳に沿う幅 7 px の帯を見た。[原画](adopted.json) の切り出しと各試写で、列 106 と 188 を中央とし、行 169〜177 の間で最も暗い位置を探した。原画は本人右・左とも 175、第6稿は 171、B は 172、C は 174、D は右 173、左 172。B で左右に 1 px ずらしても最低値の位置は両眼とも 172 だった。RGB を sRGB として線形化し、相対輝度から L* を求めた。本人右で 169〜171 行の平均から 174〜176 行の平均を引くと、原画 +3.91、第6稿 −5.32、B −4.16、C +1.91、D −1.27。B は原画より手前の行で暗く、明暗の順も一致しない。原画と無彩色の試写には肌色、照明、線の描き方の差があり、この値から顔面の奥行きや同一人物とは判定しない。

![瞳下・目尻側の縦断と厚み](profiles.png)

[数値の計算](orbit_sections.py)・[作図](orbit_curves.py)・[拡大用 SVG](profiles.svg)。正面からの測定は X の絶対値 8〜68 mm を 0.5 mm、各瞳の高さから下への距離 d を −4〜47 mm の範囲で 0.25 mm 刻みとした。Y は前方が正。立位で各眼 24,805 本の光線を体表と眼球へ別々に当てた。各案の `orbit-rays.npz` は `x`、`d` と本人右 `R`、左 `L` を格納。R と L の軸順は d、x、属性。属性は体表の最初の面番号、Y、面法線の X・Y・Z、眼球手前で体表を抜けた点の Y、眼球前面の Y。位置と厚みは mm、該当しない箇所は NaN。

| 本人右の検査 | 第6稿 | A | B | C | D |
|---|---:|---:|---:|---:|---:|
| X 36 mm で眼窩下縁付近の最も奥まった位置 d、mm | 12.50 | 13.00 | 13.75 | 15.25 | 14.50 |
| 1 mm ごとの傾きの変化、絶対値の最大 ° | 30.51 | 25.38 | 21.06 | 22.97 | 21.81 |
| 頬側で折れ返す量の最大 ° | 27.14 | 7.79 | 5.06 | 2.90 | 2.43 |
| 縦断の曲率の絶対値、95 パーセンタイル /mm | 0.360 | 0.273 | 0.294 | 0.341 | 0.328 |
| 前後方向の厚みの中央値 mm | 4.96 | 5.18 | 4.80 | 5.45 | 5.06 |

- **傾き**　X 20〜52 mm で、隣り合う 1 mm 幅の線分の角度 `atan(ΔY/Δd)` を求めた。曲がりの大きさは d 11〜22 mm の隣接角度差の絶対値。頬側の折れ返しは d 15〜22 mm に限り、角度が減る向きの大きさを調べた。符号を考慮しないと、C と D で少し下へ移した頬の立ち上がりも二段目と数えてしまう。眼窩下縁の位置は d 9.5〜17 mm で Y の最小の点を採った。
- **曲率**　X 20〜52 mm、d 11〜23 mm で上下各 2 mm の 17 点を二次式 `Y = a·Δd² + b·Δd + c` に最小二乗近似し、`2a/(1+b²)^(3/2)` を算出。縦断に限った近似値。C の二段目が示すように、この帯の最大変化だけでは瞳に近い明暗の副作用を見落とす。
- **厚み**　X 20〜52 mm、d 9〜12 mm の 845 本ずつで、体表へ入る点と眼球の前で体表から出る点の前後差を測った。B は右 3.890〜11.511 mm、左 3.895〜11.754 mm。中央値は左 5.031 mm。両側の最小値は第6稿と同じ。厚みはカメラ軸に沿って通過する体表の長さであり、面に垂直な最短距離や人体組織の厚さと異なる。
- **交点と法線**　正投影では全試案の両眼 49,610 本で体表の面番号と眼球が先に見える範囲が第6稿と一致。次に原画角で各瞳を中心に左右各 34 px、行 149〜192 の 0.5 px 刻みの光線を通した。B の右 320 本、左 323 本で透視による体表の交点の面番号が移ったが、両眼 23,838 本で体表か眼球か、虹彩などの材質区分が変わった標本は 0。影や明度の一致を示す検査ではない。
- **安全域**　[B の検査値](B/audit.json) で変位域に接する 18,445 面を調べた。四角面の両方の対角を含めて面積比 0.662〜1.445、法線変化の最大 35.14°。立位の当該領域を囲む箱内で評価三角形 79,178 枚を対象とし、頂点を共有しない面対のうち変位面に関わる重なりは 0。眼球と体表の分離下限は右 0.1372、左 0.1378 mm で第6稿と同じ。隣接面や全身の交差、両姿勢の全体の検査は編集原本の検査と独立レビューを参照する。

## 変更範囲と同じ頂点の対応

[第6稿の原本と試作手順](https://github.com/mereep11001zzz-sketch/livs/tree/5857d8d217f6acf9b665207108465069a9e2d498/docs/design/human-liv-g1-design-validation-r01/dv01/M01) の `DV01-M01-06`、SHA-256 `9b79ce0a290dd25b4297acdff1de438f3ad6d4f1bce3698eba3ce87bfccd7cf8` を試験の基準とした。第7稿原本は `a4f289fc374591d1783a80910d3c0f69ddd85cb41be46ecb1f81f5b25caf7461`。[制御点](https://github.com/mereep11001zzz-sketch/livs/blob/81488c25d8fef81396022deb5269e2ce1c0df1b1/docs/design/human-liv-g1-design-validation-r01/dv01/M01/orbit_control.py)、[両姿勢への適用](https://github.com/mereep11001zzz-sketch/livs/blob/81488c25d8fef81396022deb5269e2ce1c0df1b1/docs/design/human-liv-g1-design-validation-r01/dv01/M01/orbit_release.py)、[変更前後の差分](https://github.com/mereep11001zzz-sketch/livs/blob/81488c25d8fef81396022deb5269e2ce1c0df1b1/docs/design/human-liv-g1-design-validation-r01/dv01/M01/orbit-r07.npz)、[差分の対応台帳](https://github.com/mereep11001zzz-sketch/livs/blob/81488c25d8fef81396022deb5269e2ce1c0df1b1/docs/design/human-liv-g1-design-validation-r01/dv01/M01/orbit-r07.json)、[両原本の再照合](inspect-orbit.json) を分けた。

B は正中から 14〜61 mm の距離を列、瞳から下へ 4〜36 mm を行として、A の前面 Y に各点の支持量を加えた制御表を用いた。縦横を三次補間し、上下 2.36 mm までの隣接する五つの面に重みを分けた。C と D は位置に加えて、まぶた下の傾き、頬骨へ立ち上がる傾きとその移行の幅を指定した。試作ごとに同じ第6稿の姿勢キーから開始し、互いに加算しない。

対象は |X| が 14〜61 mm、Y が 102 mm 超、Z が 1655〜1687 mm の帯。左右の瞳高と傾斜を保持し、[眼裂を設計した式](https://github.com/mereep11001zzz-sketch/livs/blob/81488c25d8fef81396022deb5269e2ce1c0df1b1/docs/design/human-liv-g1-design-validation-r01/dv01/M01/portrait.py) の `orbital` 第 3 戻り値が 1.65 以下なら動かさず、3.8 まで重みを漸増した。眼窩の近似楕円体の表面付近や奥は固定した。近似表面の範囲は制御用で、眼球の最小間隔は保存状態で別途検査する。

B は同じ 737,262 頂点のうち 17,846 点で Y のみ −3.388〜+1.494 mm、残りの 719,416 点は変化なし。X、Z、面の順序、頂点の明度、眉間の編集済み点、眼球、パンツ、顔の台帳座標、両姿勢の内部中心、手指・足趾の点は維持した。各試案の `patch.npz` は 0 始まりの同じ頂点番号 `id` と変更前後の `old_m`、`new_m` を m 単位で記録する。版や座標、頂点順、面の接続、明度が異なる場合は非対応。適合しない別人や別メッシュへ転用しない。

## 追試

[第6稿の基準一式](https://github.com/mereep11001zzz-sketch/livs/tree/5857d8d217f6acf9b665207108465069a9e2d498/docs/design/human-liv-g1-design-validation-r01/dv01/M01) を別の場所に展開し、その M01 ディレクトリを環境変数 `BASE` に設定する。隣の `shared/lighting.py` と原画の顔の切り出しも含める。[第7稿の原本と生成コード](https://github.com/mereep11001zzz-sketch/livs/tree/81488c25d8fef81396022deb5269e2ce1c0df1b1/docs/design/human-liv-g1-design-validation-r01/dv01/M01) を同様に `R07` とする。この資料の親ディレクトリにある `orbit_control.py` ほかの生成コードが同じ第7稿であることを確かめてから、この資料のディレクトリで実行する。第7稿の通常の生成は第6稿の .blend やこの比較資料を読まない。

Linux、Blender 4.3.2、Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0 を使用。明度と画像の照合には Pillow、断面図の PNG 書き出しには Inkscape を用いた。保存物の検査から始め、追試は空の別出力先に書き出す。

```bash
set -eu
sha256sum -c SHA256SUMS
export OPENBLAS_NUM_THREADS=1
test -d "${BASE:?第6稿の M01 を指定}"
test -d "${R07:?第7稿の M01 を指定}"
test ! -e rerun
for code in R06 A B C D
do
    set -- art front cross mirror
    if [ "$code" != A ]
    then
        set -- "$@" up eye side left
    fi
    blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 \
        -P orbit_trial.py -- "$BASE" rerun "$code" "$@"
done
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 \
    -P orbit_audit.py -- "$BASE" rerun B D A C
python3 -B orbit_sections.py rerun R06 A B C D
python3 -B orbit_lightness.py "$BASE/../../../human-liv-baseline-r03/approved-M01-face-crop.png" rerun R06 A B C D
python3 -B orbit_curves.py rerun R06 A B C D
inkscape rerun/profiles.svg --export-filename=rerun/profiles.png
python3 -B orbit_review.py rerun
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 \
    -P inspect_orbit.py -- "$BASE" "$R07" rerun rerun/inspect-orbit.json
```

[試写](orbit_trial.py) では第6稿の眉間試作の撮影処理を利用する。第5稿と第6稿のカメラ台帳が同じ SHA-256 であることと、照明スクリプトの SHA-256 を先に確認する。Cycles の CPU、AgX、露出 −0.68、乱数種 421。通常の体表の濃淡で原画角 624 px 角と眼の斜め 512 px 角を最大 16 サンプルで試写した。ほかの寄りは横幅 96 mm、492 × 304 px の正投影で最大 18 サンプル。体表を均一な線形値 0.44 にし、眼球は虹彩の明度を残す。正面の反転光と見上げでは光源を左右に反転した。見上げは本人右 25°、下 18°、追加の右と左はそれぞれ右 68°、左 35° かつ下 4°。A は四条件、ほかは各八条件、計 36 枚。PNG は文字情報を除き、圧縮画像部分が変わらないことを確認した。

[正面の測定](orbit_rays.py) と [局所検査](orbit_audit.py) で実メッシュへの交点を求めた。各案の `art-hit.npz` の本人右 `R`、左 `L` の順序は画像の行、列、属性。属性は最前面の材質区分（体表 −1、眼球 0〜3）、体表の面番号、Y、面法線の X・Y・Z。[全試案の照合](orbit_review.py) ではカメラと照明の条件、画像、実際の頂点差、交点、断面、明度を照合する。[原本の再読込](inspect_orbit.py) で両姿勢の評価後の座標、変更前後の点、眼球と下着、明度、台帳を確認し、実際の第6稿・第7稿の立位から改めて測った交点の全配列が第6稿・B とそれぞれ一致した。再描画時の画素ごとの値は実行環境に依存する。制作上の試写と、共通工程の高解像度の原画照合を区別する。

## 共通の撮影原本での確認

実際の [第6稿](../r06/renders/1-art_head.png) と [第7稿](../r07/renders/1-art_head.png) の原画角で、試写に使った明度の測定を繰り返した。どちらも 1,000 × 1,000 px、共通カメラで 48 サンプル。[照合結果](common.json) に画像、カメラ設定、読取表の SHA-256 を記録した。

| 原画上の行 169〜177 の最暗位置 | 原画 | 第6稿 | 第7稿 |
|---|---:|---:|---:|
| 本人右、列 106 付近 | 175 | 170 | 172 |
| 本人左、列 188 付近 | 175 | 171 | 172 |

第6稿・第7稿では両眼とも幅 7 px の窓を左右に 1 px ずらしても位置は変わらなかった。原画の本人左は左へ 1 px ずらすと 174 行になった。本人右の第7稿の 169〜171 行と 174〜176 行の平均明度の差は −4.545。独立レビューと同じ実画の列 386〜404、各行の上下各 1 行を含めた 8 bit の中央値も照合した。528、532、536、540 行で第6稿は 184、189、200、204、第7稿は 181、177、188、199。第7稿は陰の位置が下がっても原画ほど低くなく、黒目の下側の幅もやや広い。眉頭や目頭の明るい縁が原画よりはっきり見えるため、顔全体の表情は引き続き要確認。

[共通撮影の固定版](https://github.com/mereep11001zzz-sketch/livs/tree/9ef856256c6517e2e62329a956717630b66e3e59/docs/design/human-liv-g1-design-validation-r01/dv01/M01) のファイルがこの資料と同じ親ディレクトリの `r06`、`r07` にそろっている場合、[追試コード](orbit_common.py) を次のように実行できる。結果は `common.json` と見比べる。

```bash
python3 -B orbit_common.py ../../../../human-liv-baseline-r03/approved-M01-face-crop.png .. rerun/common.json
cmp common.json rerun/common.json
```

[第6稿の読取表](../r06/comparison/face.csv) と [第7稿の読取表](../r07/comparison/face.csv) で、設計点を投影した二列はすべて一致した。実画から読んだ位置は眼の周りや鼻翼にも差がある。照明による縁の見え方と読取の違いを含む。眼の周囲 12 点の残差中央値は 2.341 から 2.520 px に増えた。両側とも下まぶた中央の読取行は変わらず、原画の 168 px と同じ。眼の位置と下の陰は別々に確認した。
