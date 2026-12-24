# M01 第9稿の接続面と眉の明度

[第9稿の編集原本](../source.blend) は、目頭下、鼻尖の上下、下唇から顎、前脇の4か所の形を修正した。眉頭は無彩色の明度属性の下端だけを調整した。全顔での緊張感、鼻尖と顎の形の差は残る。**設計検証の候補で、外観・人体機能・本番採用は未合格。**

[正本の顔と身体](../../../../human-liv-adult-reference-r02/original-concept.png) と [顔の切出し](../../../../human-liv-baseline-r03/approved-M01-face-crop.png) を主に見た。真横と腕の位置には [R02 頭部](../../../../human-liv-adult-reference-r02/male-head-r02.png)・[R03 全身](../../../../human-liv-baseline-r03/turnaround-aligned-r03.png) の補完が入る。補完だけを根拠に全幅や正中を動かしていない。

| 比較する位置 | 第8稿 | 第9稿の統合試写 |
|---|---|---|
| 原画角 | [全顔](diagnostics/R08/art.png) | [全顔](R09/art.png) |
| 本人右斜め・単一材・反転光 | [頭部](diagnostics/R08/mirror.png) | [頭部](R09/mirror.png) |
| 同じ光で目頭を見る | [目元](R08/plain35.png) | [目元](R09/plain35.png) |
| 鼻尖から下唇・顎 | [単一材の反転光](../support-study-r08/HD/mouth.png) | [単一材の反転光](R09/mouth.png) |
| 本人右側 | [真横](diagnostics/R08/side.png) | [真横](R09/side.png) |
| 腕を開いた右脇 | [肩から胸](R08/open.png) | [肩から胸](R09/open.png) |

鼻口の第8稿だけは HD の試写を参照。HD の頭部は第8稿と全頂点が一致し、体幹は第7稿相当。[合成確認](../support-study-r08/joined.json) を参照。その他の第8稿の対照は [固定版](https://github.com/mereep11001zzz-sketch/livs/tree/52548c7b11269af9b3c14c49587866a5d2489fac/docs/design/human-liv-g1-design-validation-r01/dv01/M01) の SHA-256 `805c766cf99b52c939e47852d4404b84144892ed6a9c229d864b53ceb4473455` の原本を読んだ。試写は共通照明の CPU 16 サンプル。単一材では瞳まで 0.44、反転光では面光源を左右反転した。背景とサンプル数が異なる共通撮影とは明度値を混在させない。

## 目頭・鼻尖・下唇の支持

[前回の独立試案](https://github.com/mereep11001zzz-sketch/livs/blob/52548c7b11269af9b3c14c49587866a5d2489fac/docs/design/human-liv-g1-design-validation-r01/dv01/M01/support-study-r08/inner/README.md) から HF と HH を取り出した。HF・HH は第8稿には入っていない。どちらも元の両姿勢の全頂点と変更番号を照合してから使った。[第9稿の測線](measure/front-depth.csv) は +Y 側から見える Body の最初の面を 0.5 mm 刻みで採取し、3 mm ごとの上側の弦の傾き角から下側の弦の傾き角を引いた符号付きの差。眼裂・鼻孔を貫きやすい列は対象から外した。

- **H02 目頭**　HF では眉弓の支持面が目頭下へ重なり過ぎる量だけを弱めた。[右斜め](../support-study-r08/inner/HF/turnedR.png) と [左反転光](../support-study-r08/inner/HF/reflectedL.png) で鼻背側に短く横に伸びた陰が弱まった。第8稿から第9稿で、本人右 X 12、Z 1684 mm の転向は +49.07°から +32.21°へ、本人左 X −12、Z 1683.5 mm は +74.25°から +45.06°へ変化。下方の右 X 12、Z 1678 mm は −19.82°から −13.67°。短く切った HE で −32.27°まで折れた箇所が緩んだ。HF の比較では眼球の見える範囲と眉の明度を維持した。遠側の内眼角にはまだ尖りがある。
- **H04 鼻尖**　HH から [鼻だけの真横](nose/side.png)・[単一材の反転光](nose/mouth.png)・[原画角](nose/art.png) を比較。下鼻背と鼻柱側を支えると先端で急に細くなる形が弱まり、側面で丸みが出る。正中 Z 1642、1649、1657 mm の前端 Y は順に第8稿 166.98、172.68、168.25 mm、第9稿 168.12、172.68、169.11 mm。Z 1649 mm の 3 mm 弦は −25.71°から −19.97°へ緩む一方、Z 1642 mm で −12.16°から −19.37°へ強くなった。さらに [鼻柱下の短い測線](../profiles-r09.json) は 0.5 mm 弦で 6.43°から 6.65°へ増加。正中の [第8稿](../profiles-r08.json) と比べた。鼻柱から人中へ落ちる別の影に注意が要る。真横 584 px の右端を [3段階の閾値で読み取る](measure/nose-edge.csv) と、L > 128 で行 327、341、351 は 560、568、560 px から 562、568、562 px へ。行 351 は上下 1 行を加えて平均すると差が消えるため、2 px を確定寸法には使わない。全顔ではまだやや尖る。
- **H05 下唇と顎**　[単独の原画角](chin/art.png)、[右斜め](chin/right.png)、[単一材の反転光](chin/mouth.png) で、口角から下に受ける面を広げて中央の縦に割れていた明部を弱めた。右 X 23、Z 1585 mm の Y は 142.18 から 144.59 mm。下唇に二重線が出た [HG](../support-study-r08/inner/HG/mouth.png) は使わない。下唇が頬より手前に載る印象は残る。顎角、口角、唇の合わせ目の台帳座標は保持した。

## 眉の立体と無彩色の境界

正本の太い眉は眉頭の縦端が明瞭で、丸い下端が眼窩の影に続く。[眉の明度だけを外した第8稿](diagnostics/R08/noTone.png) と [斜め](diagnostics/R08/noTone35.png) では、矩形に見えていた端の大部分が消える。眉弓と鼻根の間の短い横陰と睨むような印象は残る。この対照は眉の明度だけ 27,179 頂点分を外し、唇・上瞼と眼球4材質は維持した。[操作の記録](diagnostics/R08/views.json) を参照。

| 条件 | 原画角 | 目元 | 本人右斜め | 単一材・斜め反転 |
|---|---|---|---|---|
| 第8稿 | [全顔](diagnostics/R08/art.png) | [正面](R08/brow.png) | [斜め](R08/brow35.png) | [元の面](R08/plain35.png) |
| form　立体のみ | [全顔](form/art.png) | [正面](form/brow.png) | [斜め](form/brow35.png) | [試案の面](both/plain35.png) |
| value　広い明度調整 | [全顔](value/art.png) | [正面](value/brow.png) | [斜め](value/brow35.png) | [元の面](R08/plain35.png) |
| both　立体と広い明度調整 | [全顔](both/art.png) | [正面](both/brow.png) | [斜め](both/brow35.png) | [試案の面](both/plain35.png) |
| lowerOnly　明度の下端のみ | [全顔](lowerOnly/art.png) | [正面](lowerOnly/brow.png) | [斜め](lowerOnly/brow35.png) | [元の面](R08/plain35.png) |

[単一材の正面](R08/plain.png) で [立体変更後](both/plain.png) と比べ、眉頭下の小さな反りと縦筋が強まる form と both を見送った。form と both の単一材の2画角はそれぞれ同じ画像ハッシュ。value と lowerOnly は第8稿の座標と完全に同じ。眉弓への変更がないため、この対照の単一材欄は第8稿の同一面を参照した。

広い value では上端までぼけた。独立観察での指摘を受け、下縁だけを眼窩の暗部へなじませた **lowerOnly** を採った。正面 600 px で [上からの行を固定して測った内端](measure/eyebrow-light.csv) は、本人右の上・中・下の 256、275、306 行で、第8稿 228、239、238 px、value 210、231、230 px、lowerOnly 228、239、230 px。各行の上下 2 行を含む中央値で、外側から数えた 168〜263 列の L < 116 で最も内側の位置。表には 95、140 も併記した。垂直の境は上・中で残り、下縁だけが緩む。全顔の表情はほとんど変わらず、**明度の調整は立体改善に含めない**。新しい画像、髪、材質は加えていない。

**HI は全体を見送った。** [中間面の別案](diagnostics/support_mid.py) で眉弓から鼻根、頬骨、顎底まで 82,729 頂点を動かした。[全顔](diagnostics/HI/art.png)、[斜め](diagnostics/HI/right.png)、[単一材](diagnostics/HI/mirror.png) で下顎の前面は広がったが、遠側の眉頭が尖り、中央に点状の影が生じた。正中寄りの顎は右 X 23、Z 1584 mm で Y 142.21 から 145.50 mm に出た。唇の下に別の短い弧が見える。初回の眉なし対照には単一材の設定が残ったため、その画像は使わず、同じ形状ハッシュから眼球・口唇の明度を戻して [正面](diagnostics/HI/noTone.png) と [斜め](diagnostics/HI/noTone35.png) を撮り直した。第8稿と [眉を外した後の明度属性が一致](diagnostics/HI/views.json) しても視線の強さはほぼ変わらなかった。

## 右脇上端と三角筋

第8稿の両照明で脇の上に短い斜めの陰があり、明るい小面を挟んで脇の奥へ合流していた。三角筋を一律に細くせず、前胸と上腕の間で静止時の支持量が不足した箇所を [PD](diagnostics/shoulder_trial.py) で渡した。立位の同じ頂点に基づく両姿勢の変位は前後方向だけ。外側の肩幅の測線は第8稿と同じ。

| 条件 | 第8稿 | PD |
|---|---|---|
| A・通常光 | [右前](R08/open.png) | [右前](diagnostics/PD/open.png) |
| A・反転光 | [右前](R08/reverseOpen.png) | [右前](diagnostics/PD/reverseOpen.png) |
| 自然立位 | [右前](R08/rest.png) | [右前](diagnostics/PD/rest.png) |
| A・斜め | [PC](../support-study-r08/PC/abduct.png) | [PD](diagnostics/PD/abduct.png) |
| 肩から上腕 | [PC](../support-study-r08/PC/upper.png) | [PD](diagnostics/PD/upper.png) |

[測線](diagnostics/shoulder_scan.py) は左上原点 768 px で、A は (385,356) から (487,307)、立位は (435,396) から (508,313)。各線上 11 位置から直交する両側へ 48 mm ずつ、1 mm 刻みで最前面の奥行を採取した。[第7稿](diagnostics/R07/axilla.csv)・[第8稿](diagnostics/R08/axilla.csv)・[PD](diagnostics/PD/axilla.csv) にそれぞれ 2,134 交点。`nx0,ny0,nz0` は交点に最も近い当該面の頂点の第7稿立位 XYZ、`pose_dy` は第7稿同姿勢からの前後変位 mm。各試案で交点と最近頂点は再選択される。

[6 mm 弦での符号付き転向](measure/axilla-turn.csv) を、線の 30% 地点でその直交方向に 8 mm、画面の右下へ進んだ所で確認。A は第7稿 −9.89°、第8稿 +0.99°、PD −7.33°、立位は −8.27°、+0.39°、−6.95°。A の直交位置 −24、+8、+28 mm における前後変位は第8稿 +5.26、−0.81、+4.85 mm から PD +4.96、+2.62、+4.73 mm へ変わった。内側だけ奥に凹む差を弱めたことで、斜めの短い陰が脇の奥へ続いて見える。

[表示明度](measure/axilla-light.csv) は左上原点 (405,350) と直下 20 px の 11×11 中央値の差。反転光は 704 px に換算して採取した。通常光は +13 から −14、反転光は +14 から −2 へ変化。外寄り (385,360) の反転光では +14 から **+8 が残る**。立位 (457,371) は +15 から −4。脇から上腕の張りを残すため外寄りをさらに均していない。面を押した分、[PD の体表が囲む体積](diagnostics/PD/diagnostic.json) は第8稿より立位 9.67、A 10.23 cm³ 増えた。運動間の組織量や接触はこの検査の対象外。

## 制御域と復帰

[形と明度を計算する関数](../junction_control.py) は X を本人右、Y を前、Z を上、単位を mm とする。両姿勢で同じ身体頂点を使い、位置は Y だけを動かす。眼球、下着、顔の設計点 35 頂点、関節中心と指趾の列は保持。下に記した数は係数の設計値で、最大変位は [試案の全配列を照合した結果](factors.json) に別途記録した。

| 指定名 | 対象と基準にする立位 | 主な支持と不変域 |
|---|---|---|
| inner_orbit | H02→H04・H03。第7稿相当 | 正中から 12、Z 1684 を中心に幅 6.3、高さ 11.7 で元の眉弓の寄与を最大 97% 減衰。正中から 2 mm 以内、24 mm 以遠、Z 1670〜1704 外は不変。 |
| nasal | H04。第8稿 | X +0.22、Z 1649 を基準に上下の支持量 0.86、1.15。鼻柱へ移る外側を保護し Z 1636〜1670、正中から 19 mm 未満に限る。 |
| lower_face | H05→H03。第8稿 | X 絶対値 24.5、Z 1585 付近から外下へ 0.45 の傾きで最大係数 1.95。顎中央の支持に 0.49。Z 1559〜1612 外は不変。 |
| axilla | U01 と U02・T01。第7稿相当 | X 絶対値 211.8 − 0.68 × (Z − 1318) の斜面に幅 19.6、高さ 33、係数 3.56。Z 1254〜1386、正中から 162〜270 mm の前面。 |
| brow_value | H02。第8稿の明度属性 | 眉頭の楕円半径 5.34、6.43 と既存の眉弧を連結し、元から眉の陰がある頂点に限って明度を戻す。lowerOnly はさらに係数 0.86 を掛けて Z 1700.2〜1704.75 でゼロまで減衰。形には寄与しない。 |
| brow_form | H02。第8稿の立体 | 同じ眉頭の楕円と元の弧の差を係数 0.84 で使い、中心 15.9 付近を補った試案。第9稿の係数は **0**。 |

第7稿相当の立位は、同じ人物の後段で支持面を重ね過ぎないように [第8稿の記録](../support-r08.json) から逆算する。局所の係数 0 は常に第8稿、1 はここでの試案の全量。第9稿で採った項目は [生成段階の SELECTED](../junction_release.py) に固定した。左右の同時指定、片側の上書きを分けた。片側入力は正中から 7 mm、12 mm、27 mm、眉では 9 mm の帯で両側共通値へ滑らかに戻る。個別の復帰は第8稿相当から他の項目を再適用する。

```python
# factors.py の run 内と同じ former, orig, anchors を使う。実原本は書き換えない。
u = ctrl.weights(stage.SELECTED, {'nasal': 0, 'axilla.R': .5, 'brow_value': 0})
test = stage.calc(former, orig, anchors, u)
reset = stage.calc(former, orig, anchors, ctrl.weights(()))
```

[片側・複合検査](factors.py) では6軸を1つずつ有効にし、片側の入力が反対側と正中に漏れないことを照合。全軸から個々の入力を外す検査、指定順を逆にした複合入力、全項目を元へ戻す検査で配列が一致した。半量と前後の平均の差は座標で最大 0.00000746 mm 以下。全軸を同時に入れた試験は不採用の眉の立体を含む。広い明度の対照だけは `broad=True`。範囲外、NaN、未登録の軸を拒否した。可動全域や全組合せでの安全性は未検証。

[保存原本の変位](../junction-r09.npz) は Standing、A、Clay ごとに 0 始まりの頂点番号と前後の float32 配列。座標だけは m。番号は変わらず、立位 56,610 頂点、A 56,614 頂点、明度 2,119 頂点が変わる。A だけに差が出た4点は最大 0.00000373 mm。同じ変位を加えても float32 への丸めで結果が異なる。[対応の照合値](../junction-r09.json) と組み合わせ、[別プロセスの再読込](../reopen.json) で逆算と再適用を検証した。統合準備中に、鼻の左右の符号を失った計算で HH 単独の変更数が 36,721 に増えた。鼻尖の中心に元の +0.22 mm の片寄りがあるため、符号付きの X を使い直し、保存済み単独案の 36,536 頂点と両姿勢の全配列が一致することを確認した。

## 保存後の一致と限界

[試写時の計測](R09/views.json) では、原画角で両眼に向けた 23,838 本の視線で眼球が見えるかどうかは第8稿と全て同じ。手前の Body の面番号が変わった視線は本人右 15、左 21 本。変更部の四角面の両対角を含む法線差は最大 40.75°、本人左目頭の X −13.30、Y 139.82、Z 1687.19 mm。変位前後の面積比は両姿勢で約 0.675〜1.220。局所の形が動いた量と、同じ曲面の隣り合う弦の曲がりを区別する。

[保存後に別起動で照合した結果](confirmation.json) では、両姿勢とも Body 頂点と Clay は統合試案、面構成・材質区分・両眼球・パンツは第8稿と一致。顔 15,948 点は統合試案、身体の立位 11,752 点と A 400 点は PD と表面位置と面番号が一致した。独立の HF と HH の縦断位置もそれぞれ 1,518、4,400 点が統合後と 0.0001 mm 以内。開口を過ぎて奥側を見る点も含めた再現性の検査で、すべてが表情や開口を表す測線ではない。残る差は眼差しの緊張、目頭の縁、顎先の絞り、下唇の厚み、脇の外側の短い明暗。肩を動かす途中の組織の変形や、瞬目と視線に伴うまぶたの接触はこの検査では扱っていない。

## 再計算

現在の編集原本を空シーンから作るには [本体の手順](../README.md#再生成と照合) を使う。以下は試案・検査だけの手順。M01 ディレクトリで、PREV8 を [第8稿](https://github.com/mereep11001zzz-sketch/livs/tree/52548c7b11269af9b3c14c49587866a5d2489fac/docs/design/human-liv-g1-design-validation-r01/dv01/M01) の M01、PREV7 を [第7稿](https://github.com/mereep11001zzz-sketch/livs/tree/526edca8a454b752c78686cc191511955d38775d/docs/design/human-liv-g1-design-validation-r01/dv01/M01) の M01、OUT を空の作業先に設定する。各版とも隣の shared、当時の source.blend、台帳、制作コード、過去の試験と cameras.json を含める。試写に使った Blender は 4.3.2。表の再計算には Python、NumPy と Pillow を使用。

```bash
set -eu
export OPENBLAS_NUM_THREADS=1
mkdir -p "$OUT"
j=junction-study-r09
run_m01_junction() {
    recipe="$1"
    shift
    blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P "$recipe" -- "$@"
}

# 保存済み試写の照合と、撮影せずにできる制御・断面の検証
(cd "$j" && sha256sum -c --quiet SHA256SUMS)
python3 -B "$j/check_files.py"
run_m01_junction "$j/materials.py" "$PREV8" "$OUT/materials-r08.json"
run_m01_junction "$j/factors.py" "$PREV8" "$OUT/factors.json"
run_m01_junction "$j/confirm.py" "$PREV8" . "$j" "$OUT/confirmation.json"
python3 -B "$j/metrics.py" "$PREV8" "$j" "$OUT/measure"
cmp "$OUT/materials-r08.json" "$j/materials-r08.json"
cmp "$OUT/factors.json" "$j/factors.json"
cmp "$OUT/confirmation.json" "$j/confirmation.json"
diff -r "$OUT/measure" "$j/measure"

# 目頭と鼻・口、前脇、眉の個別試写と統合
run_m01_junction "$j/trial.py" "$PREV8" "$OUT/trials" \
    R08,brow,brow35,plain,plain35,art,open,reverseOpen,rest \
    both,brow,brow35,plain,plain35,art form,brow,brow35,plain,plain35,art \
    value,brow,brow35,art lowerOnly,brow,brow35,art \
    nose,mouth,side,art chin,mouth,right,art R09,art,plain35,mirror,mouth,side,open
```

[試写コード](trial.py) の各引数は案名とカメラ名を空白なしで連結する。単独で第9稿の原画角だけを再試写する場合、上の最後の呼び出しで案名以降を `R08 R09,art` に替える。これで局所試験を再実行し、[原画角画像](R09/art.png) がバイト一致した。カメラなしの第8稿は視線を比較するために最初に必要。ほかの姿勢・カメラは各案の views.json に記録。異なる計算環境による画素の末尾の差は別評価とする。

[HI の造形と眉だけの明度除去](diagnostics/probe_scale.py) および [脇の測線と PD の試写](diagnostics/shoulder_scan.py) は同じシェルで必要な場合に別々に実行できる。HI の比較元は第7稿の視線なので、保存済みの第7稿の art-hit.npz がある場合、下の surface_check の再実行は不要。古い原本の確認用で、第9稿の生成経路では読み込まない。

```bash
run_m01_junction "$PREV8/support-study-r08/surface_check.py" "$PREV7" "$OUT/check"
for key in R08 HI
do
    run_m01_junction "$j/diagnostics/probe_scale.py" "$PREV8" "$PREV7" "$OUT/diagnostics" "$OUT/check/R07" "$key"
done
for key in R07 R08 PD
do
    run_m01_junction "$j/diagnostics/shoulder_scan.py" "$PREV8" "$PREV7" "$OUT/diagnostics" "$key"
done
```

[照合スクリプト](check_files.py) は69画角の SHA-256 と66個の画像を照合する。R08 の art は diagnostics/R08、form の単一材2枚は both にある同一バイト列を参照する。初回の diagnostics/R08 の記録には読み込み時の材質名がなかったため、[原本を再度開いて得た材質名](materials-r08.json) と HI の材質名も照合した。初回の撮影中の材質名は未記録。頂点の明度を外した後のハッシュは初回 R08 と撮り直した HI の両方にある。
