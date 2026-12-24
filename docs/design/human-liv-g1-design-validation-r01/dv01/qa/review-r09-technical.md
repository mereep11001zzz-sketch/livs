# DV01　第9稿の独立再読込と断面

**保存版どうしの整合と静止した2姿勢の交差検査は、実施範囲で指摘なし。** 造形の合格、衣類の裏の見栄え、瞬目・荷重・連続動作の成立を意味しない。[対象と検査幅](README.md) に従い、制作担当が固定した編集原本とカメラ付き撮影版をそれぞれ別の Blender 4.3.2 で開いた。自動実行を無効にした CLI と [監査器](audit.py) を使用した。

### 固定したファイル

|人物|対象|SHA-256|再読込結果|
|---|---|---|---|
|M01|編集原本|`61a31d64bd795841b6bb2712840ed8ad01771d55a73929fedc0627a3c2957342`|[編集版の記録](../M01/r09/source-audit.json) と一致|
|M01|[撮影版](../M01/r09/study.blend)|`2ee0a2725a3b37f94d2e2d14ad9e36f13824e868e706180c99161ad9d0195e08`|[撮影版の記録](../M01/r09/audit.json) と一致|
|F01|編集原本|`678f8d3d7cc96bcfe1c5ccbe98c5d03ff7b4c1b74dc695182dcae18b3c68789b`|[編集版の記録](../F01/r09/source-audit.json) と一致|
|F01|[撮影版](../F01/r09/study.blend)|`944ad3b0920d19d1d36d918f57d7701a17585bdf83116706553ab1be08705e4c`|[撮影版の記録](../F01/r09/audit.json) と一致|

4件とも監査 JSON の全バイトが一致。撮影版では編集版の監査と [M01](../M01/r09/readback.json)・[F01](../F01/r09/readback.json) の再読込記録を照合した。立位とA姿勢の体表、両眼球、各下着で、外部参照、意図しない開放辺、孤立・分断、面の向きの衝突、縮退、自己交差、部品同士の交差・接触を検出しなかった。身長の基準1800・1700 mmとの差はそれぞれ −0.0000477、+0.0000477 mmだった。

### 別部品の体表までの距離

頂点と三角形重心を全て調べたうちの最小値。単位は mm。連続面のあらゆる位置でこれだけの隙間を保証できるわけではない。

|対象|自然立位|A姿勢|
|---|---:|---:|
|M01 本人右眼・左眼|0.23957・0.24422|0.23957・0.24422|
|M01 パンツ|0.99287|0.99287|
|F01 本人右眼・左眼|0.25029・0.25116|0.25029・0.25116|
|F01 ブラ|0.87487|0.46501|
|F01 パンツ|0.14404|0.14404|

F01 パンツの最小値は [第8稿](../F01/r08/audit.json) と同じ頂点28604、立位で X−0.440、Y17.351、Z834.397。脚口の変更範囲は Z887.465〜925.286。最も近い点が今回の操作で押し込まれたとする根拠はない。布に隠された体表は目視の範囲外。ブラはAで標本最小距離が小さい一方、画面の布の縁が必ず閉じて見えるとは限らない。

### 同じ頂点の移動

両版で物体名・頂点数・三角形の頂点順が一致することを確認した。各評価座標のいずれかが異なる頂点を数えた。下表は [M01](eye-r09/M01-displacement.csv) と [F01](eye-r09/F01-displacement.csv) の抜粋。高さで分けた範囲は変更の所在を調べる便宜上の区分。

|第8稿からの変更|立位の移動点|Aの移動点|最大移動 mm|
|---|---:|---:|---:|
|M01 体表の Z1500 以上|52,168|52,168|2.61439|
|M01 体表の Z1500 未満|4,442|4,446|3.35993|
|F01 体表全体、移動は Z1465.24〜1610.14|39,209|39,209|2.22389|
|F01 パンツ|637|637|0.91774|

両人の眼球、M01 パンツ、F01 ブラの評価座標に変更なし。M01 の眉下端の濃さなど、材質による変化はこの表では識別できない。

### 体表に戻した全断面

[断面ごとの検算結果](section-test-r09.json) は [保存した面内座標を体表へ戻す方法](verify_sections.py) による。体表の切断位置と台帳の再現性を対象とした。

|対象|平面数|輪郭数|点数|最寄り三角形までの最大差 mm|
|---|---:|---:|---:|---:|
|M01|217|700|376,396|0.000603|
|F01|217|740|410,051|0.000616|

434平面、1,440輪郭、786,447点で空断面、未解決点、丸め幅を超える点、CSVの幅・奥行き・周長・符号付き面積の不一致はいずれも0。点ごとの丸め上限に対する最大比は0.802未満。

[前稿](section-test-r08.json) との輪郭数の差を追うと、立位の足の切断面が頭部も横切っていた。次の3面はどれも、足の基準点を囲む `encloses_anchor` の配列が両版で全要素一致した。

|対象|離れた輪郭の増減|高さ Z mm|面積 mm²|
|---|---|---:|---:|
|M01 FT4_L|第9稿に FT4_L__10 が追加|1572.85〜1580.39|48.2565|
|M01 FT5_R|第9稿に FT5_R__6 が追加|1647.96〜1650.32|4.6029|
|F01 FT6_L|第8稿の FT6_L__8 が消失|1593.95〜1594.63|0.2830|

確認には各版の `measure/sections-1.csv` で面名・役割を選び、`sections-1.npz` の同名曲線を取り出した。CSVの最後の輪郭を足の代表値として使うと、この変化を誤読する。高さは同名JSONの中心と面内軸でワールド座標へ戻した値。頭部の未観測側の真値、内部組織の実形、切断面そのものの解剖学的正当性は今回の検査から判定できない。

### 再実行

`dv01` から、前掲の SHA-256 の編集原本を作業側で `$OUT/M01/source.blend` と `$OUT/F01/source.blend` に用意する。監査記録にはファイル名が入るので、版別保存名が `editable.blend` の場合は作業側のコピーに `source.blend` の名を使う。

```sh
set -e
for id in M01 F01
do
  d="$id/r09"
  s="$OUT/$id"
  blender -b --factory-startup --disable-autoexec -t 1 --python-exit-code 1 \
    -P qa/audit.py -- "$s/source.blend" "$s/source.json" --person "$id" --strict
  cmp "$s/source.json" "$d/source-audit.json"
  blender -b --factory-startup --disable-autoexec -t 1 --python-exit-code 1 \
    -P qa/audit.py -- "$d/study.blend" "$s/study.json" --person "$id" --revision r09 \
    --source-report "$s/source.json" --readback "$d/readback.json" --strict
  cmp "$s/study.json" "$d/audit.json"
done
blender -b --factory-startup --disable-autoexec -t 1 --python-exit-code 1 \
  -P qa/verify_sections.py -- "$OUT/sections.json" M01/r09 F01/r09
cmp "$OUT/sections.json" qa/section-test-r09.json
```

[座標差と目周囲の検算](surface_changes_r09.py) には第8・9稿を [別起動で収集](../shared/studio.py) した `$BUILD/r09/M01/meshes` 等を使う。収集処理は記録を書き出すので、再収集は原本を複製した作業先で行う。[座標・面の照合](span_sections.py) と個体・版・撮影原本の照合を実行後、同じデータを使った2回の計算で下記6件が一致した。

```sh
OPENBLAS_NUM_THREADS=1 python3 -B qa/surface_changes_r09.py "$BUILD" "$OUT/results"
for k in M01-displacement M01-turns M01-rays F01-displacement F01-edges F01-rays
do
  cmp "$OUT/results/$k.csv" "qa/eye-r09/$k.csv"
done
```
