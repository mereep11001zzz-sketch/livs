# M01 第8稿の支持面と接続を検証する

[第8稿の編集原本](../source.blend) は頭部の **HD** と全身の **PC** を組み合わせた設計検証用の候補。[再読込結果](../reopen.json) と [試作との照合](joined.json) は別起動で確認した。**外観・人体機能・本番採用は未合格**。保存後の目頭、鼻尖、下唇の診断は原本に含めていない。

比較の起点は [第7稿の固定版](https://github.com/mereep11001zzz-sketch/livs/tree/526edca8a454b752c78686cc191511955d38775d/docs/design/human-liv-g1-design-validation-r01/dv01/M01) と [独立評価](../../qa/review-r07-initial.md)。[正式原画](../../../../human-liv-adult-reference-r02/original-concept.png) の B の顔と身体を優先し、[顔の切出し](../../../../human-liv-baseline-r03/approved-M01-face-crop.png) の低い眉弓、浅く絞った目、頬から張った顎角、水平に近い口の合わせ目を確認した。[R03 全身](../../../../human-liv-baseline-r03/turnaround-aligned-r03.png) と [R02 頭部](../../../../human-liv-adult-reference-r02/male-head-r02.png)・[全身](../../../../human-liv-adult-reference-r02/male-body-r02.png) の横と背は補完の比較用。後頭部・耳の裏・衣服下・手足の細部の実寸は原画では確定しない。追加の生成頭部候補は使用していない。

[事前条件](criteria.md) に沿い、各案は同じ第7稿の形から個別に生成した。HA〜HD は胴を第7稿に保ち、PA〜PC は頭部を第7稿に保った試写。最終原本の両姿勢から、立位 Z が 1500 mm より上とそれ以外の一方ずつを第7稿へ戻すと、反対側の試作の全頂点と一致した。HD と第8稿の頭部断面・眼窩の交点、PC と第8稿の両姿勢の身体の断面・下着の頂点も一致。照明や顎下の反射が変わり得るため、合成後の画面は別途共通撮影で見る。

## 頭部と首

| 見る方向 | 第7稿 | HA | HB | HC | HD |
|---|---|---|---|---|---|
| 原画角 | [基準](R07/art.png) | [A](HA/art.png) | [B](HB/art.png) | [C](HC/art.png) | [D](HD/art.png) |
| 正面・単一材 | [基準](R07/front.png) | [A](HA/front.png) | [B](HB/front.png) | [C](HC/front.png) | [D](HD/front.png) |
| 本人右斜め | [基準](R07/right.png) | [A](HA/right.png) | [B](HB/right.png) | [C](HC/right.png) | [D](HD/right.png) |
| 本人左斜め | [基準](R07/left.png) | [A](HA/left.png) | [B](HB/left.png) | [C](HC/left.png) | [D](HD/left.png) |
| 真横 | [基準](R07/side.png) | [A](HA/side.png) | [B](HB/side.png) | [C](HC/side.png) | [D](HD/side.png) |
| 斜め・反転光 | [基準](R07/mirror.png) | [A](HA/mirror.png) | [B](HB/mirror.png) | [C](HC/mirror.png) | [D](HD/mirror.png) |
| 目と鼻根 | [基準](R07/orbit.png) | [A](HA/orbit.png) | [B](HB/orbit.png) | [C](HC/orbit.png) | [D](HD/orbit.png) |
| 鼻翼と唇 | [基準](R07/mouth.png) | [A](HA/mouth.png) | [B](HB/mouth.png) | [C](HC/mouth.png) | [D](HD/mouth.png) |
| 下顎と喉 | [基準](R07/jaw.png) | [A](HA/jaw.png) | [B](HB/jaw.png) | [C](HC/jaw.png) | [D](HD/jaw.png) |
| 仰ぎ | [基準](R07/under.png) | [A](HA/under.png) | [B](HB/under.png) | [C](HC/under.png) | [D](HD/under.png) |

- **HA**　眉と額の支持面、頬骨から鼻翼・口輪・咬筋へ続く面、顎と喉の接面を広く変更した。斜めの下まぶたと頬の境が弱まる一方、口角が早く消える。鼻横に短い縦の陰、真横と仰ぎで顎角の手前に二段目の棚が出た。
- **HB**　口角を支える元の面を幅 11 mm 程度残し、原画に近い口幅と中立の合わせ目を取り戻した。顎底の幅を補うため両脇を局所的に下げたところ、顎先のすぐ横にくびれ、顎の下に小さな丸い突起が出た。鼻の横には三日月状の細い陰が残った。
- **HC**　鼻翼を外側約31°から見た接面で受け、顎先から喉へ曲がる面を左右に広げた。棚は弱まり、真横の顎から喉への移行と斜めの頬の張りが改善。正面では小鼻の片側が頬に溶け、鼻背が台形に見えた。
- **HD**　鼻翼外下端の回り込みを局所的に戻した。原画角で小鼻が再び読め、HB の鼻横の長い陰は戻っていない。眉頭の稜を額と眼窩へつないで、眉下の横陰を緩めた。眉の力み、遠側の内眼角の尖り、鼻尖の横から見た角、唇が頬から独立した印象は残る。目頭には拡大時に新しい短い陰が見えた。[保存後の局所診断](inner/README.md) で可視位置と原因を調べた。

[頭部の実断面](face-sections.png) と [左右の測定値](angles.csv) では、本人右の Z 1663 mm、頬骨から鼻への横断の最大転向が第7稿 12.20°、HB 15.65°、HD 9.45°。一方 Z 1649 mm の小鼻外端では HC 46.98° から HD 71.10° へ増え、形の境が戻った。顎下の中央では第7稿 30.79°、HD 17.08°。外側 26 mm では HB の 20.30° の方が HD の 25.90° より小さいが、HB の仰ぎでの丸い突起を見送った。角度の小ささだけで選択しない。

## 体幹・四肢と別レイヤーの布

| 見る方向 | 第7稿 | PA | PB | PC |
|---|---|---|---|---|
| 原画角 | [基準](R07/full.png) | [A](PA/full.png) | [B](PB/full.png) | [C](PC/full.png) |
| 斜めの肩 | [基準](R07/upper.png) | [A](PA/upper.png) | [B](PB/upper.png) | [C](PC/upper.png) |
| 胸と脇腹 | [基準](R07/chest.png) | [A](PA/chest.png) | [B](PB/chest.png) | [C](PC/chest.png) |
| 前腕 | [基準](R07/arm.png) | [A](PA/arm.png) | [B](PB/arm.png) | [C](PC/arm.png) |
| 肘窩・反転光 | [基準](R07/elbow.png) | [A](PA/elbow.png) | [B](PB/elbow.png) | [C](PC/elbow.png) |
| 肘頭・反転光 | [基準](R07/backarm.png) | [A](PA/backarm.png) | [B](PB/backarm.png) | [C](PC/backarm.png) |
| A 姿勢 | [基準](R07/wide.png) | [A](PA/wide.png) | [B](PB/wide.png) | [C](PC/wide.png) |
| 腋と肩 | [基準](R07/abduct.png) | [A](PA/abduct.png) | [B](PB/abduct.png) | [C](PC/abduct.png) |
| 腋の後面・反転光 | [基準](R07/reverse.png) | [A](PA/reverse.png) | [B](PB/reverse.png) | [C](PC/reverse.png) |
| 下着前面 | [基準](R07/trunks.png) | [A](PA/trunks.png) | [B](PB/trunks.png) | [C](PC/trunks.png) |
| 下着後面 | [基準](R07/seat.png) | [A](PA/seat.png) | [B](PB/seat.png) | [C](PC/seat.png) |

**PA** は胸の下の帯、肩と上腕の二重のくびれ、膝下の二重の陰を減らした。肘の前後で支点が分かりにくくなり、腕全体が筒に近づいた。膝上内側では細い縦筋が膝に入る直前で途切れる。**PB** は肘前の斜面を腕橈骨筋側へ渡し、肘頭の小さな張りを再度設けた。膝蓋上端の内側の張りを幅広くし、下腿後面の内側と外側の最大の張りの高さをずらした。A 姿勢で肩の下にもう一つ山が見えた。**PC** は三角筋を大きく保ち、その下の山から上腕へ長く接線をつないだ。肩の広い面と肘の支点の両立を優先した。腋の奥には短い濃い陰が残り、姿勢を変えたときの荷重と動きは未検証。

| 立位の下半身 | 第7稿 | PA | PB |
|---|---|---|---|
| 脚の全体 | [基準](R07/legs.png) | [A](PA/legs.png) | [B](PB/legs.png) |
| 膝の斜め | [基準](R07/knee.png) | [A](PA/knee.png) | [B](PB/knee.png) |
| 内側 | [基準](R07/medial.png) | [A](PA/medial.png) | [B](PB/medial.png) |
| 脛と足首 | [基準](R07/shins.png) | [A](PA/shins.png) | [B](PB/shins.png) |
| 腓腹筋 | [基準](R07/calves.png) | [A](PA/calves.png) | [B](PB/calves.png) |
| 足首と踵 | [基準](R07/feet.png) | [A](PA/feet.png) | [B](PB/feet.png) |

PB と PC の立位の脚の測線は、内・中央・外の前後と側方の輪郭の両脚14本で位置・面番号とも一致。比較の重複撮影を省いた。PB の膝の内側は小さな明部が残る。腓腹筋が丸く見える箇所、足首から踵までの短い垂直な輪郭、指と趾の均一な節も残る。

[身体の実測線](body-sections.png) と [測定値](angles.csv) で、各弦が高さ10 mmに相当する最大の転向を比較した。右肩の外形は Y 5 mm で第7稿 11.85°、PA 8.27°、PB 8.55°、PC 6.01°。左も 11.83° から 6.04°。腕を開いた Y 4 mm の右は 14.59° から 6.54°、左は 14.60° から 6.54°。右肘は前面が 46.16°、19.46°、23.14°、23.14°、後面が 17.50°、12.67°、21.68°、21.68°。肘の後面で PB・PC の角度が増えたのは肘頭を区別する判断と対応する。右膝前面は 10.71°、8.66°、10.35°、10.35°。胸から腹の右側 X 71 mm での 14 mm 弦は 24.50° から 18.69°。

[従来の第7稿の測線](../profiles-r07.json) と [同じ測線による第8稿の結果](../profiles-r08.json) では、本人右の膝下の転向は 6.97° から 4.96° に減った。肩上端は 1.72° から 1.80°、腕を開いた腋の下面は 22.82° から 24.02° へ逆に増えている。外形と内側の切替は分けて読んだ。


## 検査と復帰

- [組合せ後の両姿勢](R08/geometry.json) を [第7稿](R07/geometry.json) と比較。体表737,262頂点のうち立位で323,925点、A 姿勢で323,923点を移動し、最大変位はいずれも9.713 mm。面・頂点の番号、材質とその明度、眼球は保持した。両姿勢で手の領域168,820点、足168,668点、頭頂4,520点は不変。体表の包囲体積は立位90,780.55 cm³から93,177.43 cm³。うち [HD のみ](HD/geometry.json) で28.35 cm³、[PC のみ](PC/geometry.json) で2,368.53 cm³増加した。A 姿勢は93,300.76 cm³。人体の質量や筋肉の収縮量を表す値には使えない。
- 第7稿からの三角形法線の回転は、四角面の両対角を含めて体表で最大51.86°。変化した三角形の面積比は0.545〜1.624倍。元の表面が保たれる範囲と、境界を跨ぐ面に強い縮小や反転がないかを検出するための検査で、隣り合う面の折れ方は実断面で別評価する。
- 眼球と体表の離隔の保守的な下限は右0.13720 mm、左0.13780 mm。原画角の左右各11,919本のうち眼球が見えるのは右1,884本、左1,947本。第7稿からの眼球の可視区分の変化はなく、体表面の番号が変わるのは右585本、左686本。正投影では左右各24,805本のうち、瞼の厚みを測れた3,898本と3,801本の Y 方向の最小値は右0.1665 mm、左0.3333 mm。全域の最小厚み、瞬目、可動域を保証しない。
- 布の全472,560頂点を身体と共通の支持場と布だけの調整で変更した。最大移動は5.931 mm。身体の内外面を兼用せず、別の閉殻を維持した。[布端の別検査](fabric.json) では [両方の対角で検出した68三角形](fabric-candidates.csv) の面積比が0.478〜0.500未満。腰側16面、脚口22面の計38四角面に集中する。Blender が実際に分割した [76三角形](fabric-used.csv) では34個が半分未満。縁の法線で内側に当てると、接線に近く31 mm以内に当たらないものが2本あった。この方向は厚さの評価から外した。4 mm と10 mm内側の体表法線で各76本を検査すると、計152本で欠測はなく、布厚2.273〜2.977 mm、身体と布の内面間2.526〜3.066 mm。縁そのものと他の部位の安全な最小値は未確定。後ろの裾の濃い影も残る。

[部位別制御と依存](controls.csv) は H01・H02・H03・H04・H05・N01、U01〜U03、T01〜T03、L01〜L03、C01 での実際の適用範囲を示す。H06 の耳と U04 の手、L03 の足趾と踵は変更しない。補完部位の形状を確定せず、顔の左右差、まぶたの縁、下着を保つ範囲で操作した。[顔](../head_planes.py) と [身体](../body_planes.py) で軸・格子・遷移範囲を指定し、[制御入力](../input08.py) で共通または片側の寄与を0〜1倍にする。片側の指定は正中に近づくと共通値に戻る。

[試験](control_sweep.py) は体表・下着の [保存された頂点対応](../support-r08.npz) を [台帳](../support-r08.json) で照合し、第7稿相当の配列をメモリ上に戻してから [再計算](../support_release.py) する。配列の単位は m、頂点番号は0始まりで、比較は形状キーの保存値ごとに行う。Blenderが補間後の姿勢を出力する際の丸めは別扱い。

```python
from input08 import weights
from support_release import solve

# raw は control_sweep.read_values() が返す2組のうち第7稿に戻した配列
body = {k: raw[k] for k in ('Standing', 'A')}
factors = weights({'elbow.R': 0., 'throat': .5})
pose, trunks = solve(body, None, raw['Trunks'], None, 'HD+PC', factors)
```

[検査結果](control-sweep.json) では、全19項目で単独0、0.5、1、左右別の復帰、5種類の複合指定を確認した。片側の変更で反対側へ移動が漏れた頂点は0。順序の違いと全項目の復帰も一致。0.5で両端の座標の中間からの最大差は0.000060 mm以内。全項目を元に戻すには `weights(initial=0.)`、第8稿の保存形状に戻すには `weights()` を同じ入力配列に適用する。未知の軸、負値、1より大きい値、非数は拒否する。可動域全体の衝突試験、運動時のバランスやゲーム向けの操作軸は対象外。


## 再計算手順

本体の [再生成と照合](../README.md#再生成と照合) は過去の .blend を使わず空シーンから実行できる。以下は **試案の比較** を検証する場合の手順。作業ディレクトリはこのフォルダの1つ上の M01。PREV に第7稿の固定版 526edca8a454b752c78686cc191511955d38775d の M01 ディレクトリ、OUT に新規出力先を指定する。PREV 内には当時の source.blend、コード、brow-study-r06、orbit-study-r07、r06 と r07 の cameras.json、その親の shared に lighting.py が必要。

```bash
export OPENBLAS_NUM_THREADS=1
set -eu
mkdir -p "$OUT"
study=support-study-r08
run_m01_study() {
    script="$1"
    shift
    blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P "$study/$script.py" -- "$@"
}
run_m01_study control_sweep . "$OUT/control-sweep.json"
run_m01_study fabric_edge . "$OUT"
run_m01_study surface_check "$PREV" "$OUT/check"
MPLCONFIGDIR="$OUT/mpl" python3 -B "$study/sections.py" "$OUT/check" "$OUT"
run_m01_study replay_views "$PREV" "$OUT/img" HD art
```

[表面の照合](surface_check.py) は全7案、基準の第7稿と第8稿の各検査を行い、記録した試作の座標・原本の両姿勢での合成・交点の一致を照合する。[表と図](sections.py) だけは通常の Python に NumPy と Matplotlib が必要。日本語表示には Noto Sans CJK JP を使用。各案の `face-cuts.npz`、`pose1-cuts.npz`、`pose2-cuts.npz` にある各行は走査位置、表面の位置、面番号。上の図での転向は、等間隔の3交点から作る前後の弦がなす角度の絶対値。顎下は Y+Z−1644 と Y−Z+1466 をそれぞれ √2 で割った座標へ変換する。開口部を突き抜ける位置を瞼の測定には使わない。

[試写の再実行](replay_views.py) の末尾2引数は案と画角。HD art の再実行で画像の圧縮画素列のハッシュも一致した。画角を省略すると選択した案で保存済みの全画角を描画する。どの案でも座標とカメラは同じ基準。各案の `views.json` に投影、画素数、行列、照明反転、単一材、姿勢と画素の照合値を保存した。[試写の設定](support_views.py) は CPU、16サンプル、灰色の体表、単一材では瞳を含め0.44。共通撮影と比べて試写は画素数とサンプル数が少なく、微妙な差には粒状の誤差も含まれる。画像のメタデータの文字列だけを除き、圧縮画素列の不変を確認した。

[目頭と鼻尖・下唇の追加診断](inner/README.md) も再計算する場合、上の手順の続きで実行する。輝度の抽出には Pillow を使用。

```bash
for code in R07 HD
do
    run_m01_study medial "$PREV" "$OUT/inner" "$code"
done
for script in probe_taper probe_falloff probe_profile probe_tangent
do
    run_m01_study "$script" "$PREV" "$OUT/inner" "$OUT/check/R07"
done
python3 -B "$study/medial_values.py" "$OUT/inner" "$OUT/inner"
python3 -B "$study/profile_values.py" "$OUT/inner" "$OUT/inner"
```
