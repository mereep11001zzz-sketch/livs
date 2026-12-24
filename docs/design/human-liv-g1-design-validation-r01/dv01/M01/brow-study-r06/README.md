# M01 の眉頭から鼻根、内眼窩への連続面

[第6稿の原本・生成手順・試作一式](https://github.com/mereep11001zzz-sketch/livs/tree/5857d8d217f6acf9b665207108465069a9e2d498/docs/design/human-liv-g1-design-validation-r01/dv01/M01) は 5857d8d2 で固定した。

[第6稿の全身原本](https://github.com/mereep11001zzz-sketch/livs/blob/5857d8d217f6acf9b665207108465069a9e2d498/docs/design/human-liv-g1-design-validation-r01/dv01/M01/source.blend) には試案 **D** を適用した。眉を載せる面を作り、中央のやや低い位置で鼻根へ折り、左右では目頭の上から奥へ回す。原画では眉間の縦の絞り、鼻根の短い陰、その両側の後退が一続きに見える。第5稿は額と鼻根が一枚の面に近く、内眼角の上に細い明るい縁が目立った。試案では眉色と眼の位置を固定し、明度を均一にした体表と別方向の光でも面が読めるかを見た。

| [正本の顔の切り出し](../../../../human-liv-baseline-r03/approved-M01-face-crop.png) | 第5稿 | 第6稿に用いた D |
|---|---|---|
| ![原画 M01](../../../../human-liv-baseline-r03/approved-M01-face-crop.png) | ![第5稿 原画角](R05/art.png) | ![D 原画角](D/art.png) |

基準は [採用原画](../../../../human-liv-adult-reference-r02/original-concept.png) の成人男性。原画 blob は `c9d777bff939f41ff35353ca043510a573b4aaa0`。表示倍率と余白が異なるため、この並置で寸法を読まない。補完の [四面](https://github.com/mereep11001zzz-sketch/livs/blob/9d0d920d715d77c243efc0890fc014a18120ec8c/docs/design/human-liv-adult-reference-r02/male-head-r02.png) と [頭部近接](https://github.com/mereep11001zzz-sketch/livs/blob/eac30abf27dc9aaaa283bd2ecc0d2d90f2d0e426/docs/design/human-liv-reference-refresh-r01/M01-head-close-r02.jpg) は斜め、横、見上げの連続性の検討に利用した。補完の強い眉と顎は原画に優先させなかった。眉弓の厚みや眼窩の奥行きは形状提案であり、画像からの深さ測定はしていない。

## 比較順と判断

原画角で表情と人物の印象、無彩色の体表で眉間の面、左右を入れ替えた光と斜めで陰の再現、真横の輪郭と縦横の断面の順に確認。A〜D は同じ第5稿に対する各試案。両腕を広げた A 姿勢との混同を避けるため、以下の表では「試案 A」と表記する。

| 条件 | 第5稿 | 試案 A | B | C | D |
|---|---|---|---|---|---|
| 正面、体表単色 | ![R05](R05/clay.png) | ![A](A/clay.png) | ![B](B/clay.png) | ![C](C/clay.png) | ![D](D/clay.png) |
| 正面、左右反転光 | ![R05](R05/mirror.png) | ![A](A/mirror.png) | ![B](B/mirror.png) | ![C](C/mirror.png) | ![D](D/mirror.png) |
| 本人右 35°、上 7° | ![R05](R05/cross.png) | ![A](A/cross.png) | ![B](B/cross.png) | ![C](C/cross.png) | ![D](D/cross.png) |
| 本人右 90° | ![R05](R05/profile.png) | ![A](A/profile.png) | ![B](B/profile.png) | ![C](C/profile.png) | ![D](D/profile.png) |
| 本人左 43°、下 18°、反転光 | ![R05](R05/under.png) | ![A](A/under.png) | ![B](B/under.png) | ![C](C/under.png) | ![D](D/under.png) |
| 通常の明度による三方向 | [原画角](R05/art.png)・[正面](R05/front.png)・[眼](R05/eye.png) | [原画角](A/art.png)・[正面](A/front.png)・[眼](A/eye.png) | [原画角](B/art.png)・[正面](B/front.png)・[眼](B/eye.png) | [原画角](C/art.png)・[正面](C/front.png)・[眼](C/eye.png) | [原画角](D/art.png)・[正面](D/front.png)・[眼](D/eye.png) |

- **試案 A**　眉弓の内端を直接前へ出し、鼻根を奥へ退けた。反転光でも左右に丸い庇が見え、側面で眉弓と鼻根の前後差が第5稿の約 2 倍になった。眼裂の固定帯を設ける前の案で、同帯内に最大 0.0743 mm の移動もあった。
- **B**　眉弓の支えを外へ分散し、内眼窩の壁を下げた。丸い突出は弱まったが、中央と左右が同じ高さで立ち上がるため両眉を結ぶ陰が一本の水平な帯に見えた。
- **C**　正中で低く、左右で高く面を切り替えた。短い陰と縦筋が斜めでも読め、原画角では眉間を寄せ過ぎた印象は弱い。一方、独立レビューで真横の眉間の輪郭が二段に見えるとの指摘があった。前方へ最も張り出す箇所が、中央から眉の内側へ急に切り替わる位置に一致する。
- **D**　鼻根の底と眼窩の落ち込みを保ち、切り替わりの前後だけで中央の支えを増し、眉弓の内側を少し戻した。[C の横](C/profile.png) で角度が一度折れ返った位置が [D の横](D/profile.png) で一続きになった。独立レビューでも D の斜めと反転光で短い中央の陰が残り、眉間の突出の再発や怒りの強まりは目立たなかった。
- **保留**　体表を一色にすると眉の縦筋が細く立つ。下からは目頭の明るい縁がまだ読める。正中の縦断で面の向きの変化が第5稿より大きい。眉を寄せた際の表情、見えない眼窩壁、実際の横顔との対応、同一人物と感じるかは未確定。眉と眼以外の評価は [全身の検討記録](https://github.com/mereep11001zzz-sketch/livs/blob/5857d8d217f6acf9b665207108465069a9e2d498/docs/design/human-liv-g1-design-validation-r01/dv01/M01/README.md) に残す。

## 断面と副作用

![実測した縦断2本と横断2本](planes.png)

[表面の標本値](sections.csv)・[算出値](section-metrics.json)・[拡大用 SVG](planes.svg)・[集計手順](brow_sections.py)。立位で X −36〜36 mm、Z 1674〜1736 mm を各 0.5 mm 刻みで採取。前方 Y 209 mm から 90 mm の範囲で体表に初めて当たる位置を測った。各案とも 18,125 本中 16,638 本で交点を得た。残る 1,487 本は眼裂などでこの範囲の体表に当たらない。眼球を含めず、各案の `planes.npz` に欠測を NaN として保存した。正中から左右 14 mm の範囲は 7,125 本すべてが有効。CSV は主な縦横断の和集合で交点を縦断に優先分類した。

| 測定部位 | 第5稿 | 試案 A | B | C | D |
|---|---:|---:|---:|---:|---:|
| 正中の眉間と鼻根の前後差 mm | 2.29 | 6.57 | 5.00 | 4.86 | 5.31 |
| 左右 36 mm 内の横輪郭で同じ範囲の前後差 mm | 4.95 | 9.84 | 5.80 | 5.92 | 5.36 |
| Z 1698 mm の正中から本人右 14 mm への後退 mm | 1.60 | 1.97 | 2.48 | 5.21 | 5.18 |
| 正中で最も急に立ち上がる高さ mm | 1697.25 | 1699.25 | 1699.75 | 1697.25 | 1697.25 |
| 本人右 10 mm で同じ高さ mm | 1696.75 | 1698.75 | 1699.75 | 1699.25 | 1699.25 |
| 正中、縦に 1 mm ごとの角度変化の最大値 ° | 6.90 | 22.36 | 24.08 | 21.16 | 21.05 |
| 原画角の行 157、列 147 から列 135 への後退 mm | 3.38 | 4.47 | 5.83 | 5.76 | 5.76 |
| 同じ行、列 147 から列 159 への後退 mm | 3.60 | 4.69 | 6.04 | 5.98 | 5.98 |

前後差は高さ 1700〜1712 mm の最前点と 1688〜1699 mm の最奥点を採った。立ち上がりは Z 1695〜1705 mm のうち、前後差の正の勾配が最大の隣接区間の中点。角度変化は Z 1688〜1718 mm の縦断で隣り合う 1 mm 幅の線分同士の角度差を求めた。最後の 2 行は [原画角のカメラ](../r05/cameras.json) の透視光線で切り出しの画素座標に当たる体表 Y を記録した値。各案の `projection.csv` は列 135〜159、行 138〜158 の 525 本。透視で高さと左右位置が変わるため、同じ高さの横断と数値を直接比較しない。

**横輪郭の二段の原因**　各 Z で最前方の Y を取る。C では Z 1702.0〜1702.5 mm の間に最前点が正中付近から眉弓へ移った。Z 1699〜1705 mm で、上下各 0.5 mm を結ぶ接線角を下からたどり、そこまでの最小角から増加した量の最大を調べた。C の 17.78° が D では 0.015° に収まる。上下各 2 mm の 9 点に二次式 `Y = a·ΔZ² + b·ΔZ + c` を当てた符号付き曲率 `2a/(1+b²)^(3/2)` の範囲も C の −0.279〜+0.060 から D の −0.126〜−0.080 /mm へ変わり、この帯では符号の反転が消えた。これは局所の輪郭を調べる近似値で、全身の平均曲率や完全な接線連続を保証しない。

## 形状と座標の対応

[参照復元](https://github.com/mereep11001zzz-sketch/livs/blob/c1b1441af01cd99132f0c20ef6b378e98c1b6209/.agents/skills/livs-reference-reconstruction/SKILL.md) と [局所編集の運用](https://github.com/mereep11001zzz-sketch/livs/blob/c1b1441af01cd99132f0c20ef6b378e98c1b6209/docs/design/livs-skill-architecture-r01/hybrid-sculpt-workflow.md) を読み、対象、目的、変更量、非対応条件、画角、周辺への影響を分けて記録した。手順の自動発動やツール単独の有効性は未検証。

- 試案の元は [第5稿](https://github.com/mereep11001zzz-sketch/livs/tree/4ee08178952595c6fde20ea456fc95d67f5c26ad/docs/design/human-liv-g1-design-validation-r01/dv01/M01) の `DV01-M01-05`、SHA-256 `341db33b8786e27b4b60ec0547d55994d01f5c691912a0761733017b8bddf9eb`。第6稿の原本は `9b79ce0a290dd25b4297acdff1de438f3ad6d4f1bce3698eba3ce87bfccd7cf8`。[再実行検査](inspect_brow.py)・[両原本と試作の照合](inspect-brow.json)・[第6稿の差分台帳](https://github.com/mereep11001zzz-sketch/livs/blob/5857d8d217f6acf9b665207108465069a9e2d498/docs/design/human-liv-g1-design-validation-r01/dv01/M01/brow-r06.json)・[第6稿の実差分](https://github.com/mereep11001zzz-sketch/livs/blob/5857d8d217f6acf9b665207108465069a9e2d498/docs/design/human-liv-g1-design-validation-r01/dv01/M01/brow-r06.npz)。
- [制御値](https://github.com/mereep11001zzz-sketch/livs/blob/5857d8d217f6acf9b665207108465069a9e2d498/docs/design/human-liv-g1-design-validation-r01/dv01/M01/brow_control.py) の表は正中からの距離 0、3.6、5.8、7.8、11、15.5、20、26、34 mm の 9 列と高さの行で構成する。表の値は前方 +Y へ動かす mm 数。両端で傾きを 0 にした三次スプラインを縦横に適用する。D は C の面に `JOIN` で高さ 1696〜1716 mm の正中側と眉弓側の支持を別々に加えた。C に対して 11,802 頂点、−0.610〜+0.676 mm。試案 A〜D は互いに積み重ねない。
- 範囲は |X| < 34、Y > 136.8、1677 < Z < 1733 mm。Y 136.8〜145、Z は下端 `1682 + 0.78 max(|X|−9,0)` から 6.5 mm 上まで緩やかに重みを増す。B 以降では [左右の眼裂を作る式](https://github.com/mereep11001zzz-sketch/livs/blob/5857d8d217f6acf9b665207108465069a9e2d498/docs/design/human-liv-g1-design-validation-r01/dv01/M01/portrait.py) の `orbital` 第 3 戻り値の左右で小さい方が 1.65 以下なら固定し、5.25 まで徐々に重みを戻す。眼裂を近似するこの値は三次元の最近距離と異なる。
- `Body` の 737,262 頂点のうち D で動いた 25,195 点の変更前の範囲は X −33.955〜+33.964、Y 136.840〜154.690、Z 1682.037〜1732.830 mm。Y だけ −3.880〜+2.241 mm。各案の `patch.npz` に 0 始まりの同一頂点番号 `id` と変更前後 `old_m`、`new_m` を m 単位で格納。両姿勢に同じ差が入り、残る 712,067 頂点、面の順序、明度、左右の眼球、パンツ、内部中心、手指・足趾の設計点は維持した。
- 画面左の眉頭 678201 番と右の 649951 番の Y は −0.953 と −0.958 mm 変化した。原画角で同じ頂点を投影した際の変化は横・縦とも 0.009 px 未満。眉の X・Z は固定。実レンダーで人が読む眉頭の位置は陰で変わり得る。
- [D の局所検査](D/check.json) では変位に触れる 25,645 面で四角面の両方の対角を検査し、面積比は 0.484〜1.489、法線変化の最大は 51.94°、90° 以上は 0。立位の変位域を囲む箱の評価三角形 59,741 枚を対象に、頂点を共有しない組のうち変位面を含む重なりは 0。隣接面や全身の自己交差については独立検査を参照する。立位と A の生の姿勢キーと評価後の体表を別に照合した。全身を別起動で調べた結果は [再読込記録](https://github.com/mereep11001zzz-sketch/livs/blob/5857d8d217f6acf9b665207108465069a9e2d498/docs/design/human-liv-g1-design-validation-r01/dv01/M01/reopen.json)。

## 再生成手順と制限

全身を新しく作る場合は [原本の手順](https://github.com/mereep11001zzz-sketch/livs/blob/5857d8d217f6acf9b665207108465069a9e2d498/docs/design/human-liv-g1-design-validation-r01/dv01/M01/README.md) を使う。この工程では画像、既存の原本、差分ファイルを入力にしない。独自に記述した形状式から空シーンで第5稿までと同じ基礎面を作り、面と頂点の同一性を確認後、[第6稿の編集手順](https://github.com/mereep11001zzz-sketch/livs/blob/5857d8d217f6acf9b665207108465069a9e2d498/docs/design/human-liv-g1-design-validation-r01/dv01/M01/brow_release.py) で制御値から D を再計算する。

次の例は **試案だけ** を追試する場合。第5稿の原本とカメラの両方が入った [固定版 e548865f](https://github.com/mereep11001zzz-sketch/livs/tree/e548865f100b1613a5a176a2d68e57eb13b1182a/docs/design/human-liv-g1-design-validation-r01/dv01/M01) を別に展開し、その `M01` ディレクトリを環境変数 `BASE` に設定する。兄弟ディレクトリの `shared/lighting.py` も同じ版が必要。第6稿は上記の 5857d8d2 を別に展開し、その `M01` を環境変数 `R06` に設定する。コマンドはこの README のディレクトリで実行する。出力先は新規の `rerun` と `archive` を使う。

```bash
set -eu
export OPENBLAS_NUM_THREADS=1
test -d "${BASE:?第5稿の M01 ディレクトリを指定}"
test -d "${R06:?第6稿の M01 ディレクトリを指定}"
test ! -e rerun
test ! -e archive
for code in R05 A B C D
do
    blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 \
        -P brow_trial.py -- "$BASE" rerun "$code" art clay mirror cross profile under front eye
done
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 \
    -P brow_audit.py -- "$BASE" rerun R05 A B C D
python3 -B brow_sections.py rerun R05 A B C D
inkscape rerun/planes.svg --export-filename=rerun/planes.png
python3 -B brow_archive.py rerun archive
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 \
    -P inspect_brow.py -- "$BASE" "$R06" archive archive/inspect-brow.json
```

- [試案生成](brow_trial.py) は固定版の SHA-256、版、顔の計算式、カメラ、照明を照合する。編集対象は `Body` の `Standing` と `A` のみ。頂点数、並び、座標、接続、明度が違うメッシュや別人への適用には非対応。制御値は Blender 4.3.2 の当該メッシュとその配列順に結び付く。[局所検査](brow_audit.py) では頂点が 1 個足りない場合、別姿勢の配列を渡した場合、逆順にした場合を実際に拒否することも確かめた。頂点番号の推定で続行しない。
- Blender Cycles CPU、上限 16 サンプル、最少 7、適応閾値 0.031、乱数種 421、AgX、露出 −0.68。原画角 624 角と眼 512 角は同じカメラを使用。その他の局所画は幅 117 mm の正投影 476 × 290 px。正面の `front` と原画角と眼の寄りは元の無彩色、`clay`、`mirror`、`cross`、`profile`、`under` は体表だけ線形 0.44 の均一材。虹彩などは 5 案とも残す。`mirror` と `under` は光源の位置を X 軸方向に反転して向きを再計算した。各案の `images.json` に撮影行列と条件、PNG とその画像圧縮列のハッシュを含めた。
- [付帯情報の整理](brow_archive.py) で作業場所などの文字列を除外し、PNG の画素圧縮列が不変であることを再確認する。図を PNG にする処理だけ Inkscape を使用。SVG と断面台帳は Python で再生成できる。撮影順は D だけ横、斜め、原画角から開始した。条件は全案共通。同じ原本に対する [保存後の検査](inspect_brow.py) は画像のハッシュ、設定と形状を読み直す。画像をもう一度描いた際の全バイト一致は検査に含めない。
- [検査結果](inspect-brow.json) は保存した比較試写、元の第5稿、空シーンから作った第6稿を実際に開いた結果。立位の 2 原本は各試作の前面格子と欠測位置まで一致した。第5稿および全試案を別起動で再適用し、変位後の座標と、各 `check.json`・`projection.csv` の一致も確認済み。保存した比較試写だけで検査を再実行するには、最後の行の `archive` を `.` に、出力を新規ファイル名に変える。自動検査には Python の通常実行が必要で、最適化により検査式を無効化しない。
