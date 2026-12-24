# 局所の曲面を直し、変更前にさかのぼる

第4稿の編集原本・独立レビューと第5稿の原本は残した。変更前後の画像は [男性](../views/r05/M01-facial.jpg)・[女性](../views/r05/F01-facial.jpg) に同じ原画角で並べた。**完成した人物の採否を、形状差分が復元できるかどうかでは決めない。** 人体は空シーンから独立に設計した二例。髪、下着以外の衣服、製品用メッシュや動きの検証には進んでいない。

## 本人決定と使った技術

09:30 JST の [ハイブリッド造形契約](https://github.com/mereep11001zzz-sketch/livs/blob/c1b1441af01cd99132f0c20ef6b378e98c1b6209/docs/design/livs-skill-architecture-r01/hybrid-sculpt-workflow.md) を今回の続きに適用した。[T02](https://github.com/mereep11001zzz-sketch/livs/blob/c1b1441af01cd99132f0c20ef6b378e98c1b6209/.agents/skills/livs-reference-reconstruction/SKILL.md) と [T03](https://github.com/mereep11001zzz-sketch/livs/blob/c1b1441af01cd99132f0c20ef6b378e98c1b6209/.agents/skills/livs-visual-quality-review/SKILL.md) は固定した Git 入力から読んだ。先に完成していた第5稿の出力を捨てず、既存の [造形・判定](skills.md) と合わせ、変更面の識別、範囲外の回帰、同じ基礎形からの復元と、次の修正案の判断に使った。遡ってこのスキルが第5稿までの改善原因とはみなさない。

- **T02**　[参照台帳](../views/README.md)、[画角と軸](../CONTRACT.md)、原画の観測範囲・補完とその矛盾、原本の断面・法線、衣服下の欠測を対応させた。原画は描画でありレンズと奥行きは一意に決まらない。両瞳を登録に用いた後は同じカメラを使う。顔の点、装いが違う立位の輪郭、補完図との面積、陰影を独立に扱う。
- **T03**　編集をしない検査担当が原画と実画を比較。第5稿で数値を読む前に確認できた範囲は両名の原画角の顔。そこから出した優先指摘を [陰影の再読](eye-profile-r05.csv) と、材質が結果に入らない [形状の投影](../shared/facial_rays.py) で確かめた。既存の数値を知る角度と、試作担当がまだ使っていない角度を区別する。記録は [第4稿](review-r04-technical.md) から継続する。
- **Blender 4.3.2**　[実行経路](../START.md) の MCP の確認機能と Blender CLI・bpy・Cycles CPU を使う。GUI のブラシ履歴には依存しない。局所編集を空間範囲、断面の制御、変位場および形状の確定版として保存する。人物に関節試験体や柵の形は使わない。今回の追加で外部依存、モデル、MCP の実行口は導入していない。
- **限界**　自動選択やスキルのネイティブ起動を計測した証拠はない。[対照試験の規定](https://github.com/mereep11001zzz-sketch/livs/blob/c1b1441af01cd99132f0c20ef6b378e98c1b6209/docs/design/livs-skill-architecture-r01/skill-eval-standard.md) による隔離比較も実施していない。造形の差とスキル単体の効果は別の検証になる。

## どの版から再構成するか

|対象|ベースの編集原本・生成コード|局所編集を含む生成コードと編集原本|両姿勢の撮影版・対応の識別|
|---|---|---|---|
|M01|[第4稿](https://github.com/mereep11001zzz-sketch/livs/tree/ac53cb7cd6c2c9d62f015e5cc3a35968febc189f/docs/design/human-liv-g1-design-validation-r01/dv01/M01)|[第5稿](https://github.com/mereep11001zzz-sketch/livs/tree/4ee08178952595c6fde20ea456fc95d67f5c26ad/docs/design/human-liv-g1-design-validation-r01/dv01/M01)|[両版の SHA-256 と対応](layers/M01-r04-r05.json)|
|F01|[第4稿](https://github.com/mereep11001zzz-sketch/livs/tree/d8cbc2213468a31b92315e6c5fb70195aab93508/docs/design/human-liv-g1-design-validation-r01/dv01/F01)|[第5稿](https://github.com/mereep11001zzz-sketch/livs/tree/98349a1a16042ed172a0ca4c9a11f46871588a98/docs/design/human-liv-g1-design-validation-r01/dv01/F01)|[両版の SHA-256 と対応](layers/F01-r04-r05.json)|

両名の原本とカメラを合わせた [第4稿](https://github.com/mereep11001zzz-sketch/livs/tree/b3a2a199a0f184506edd17949f49fc21a930f4ed/docs/design/human-liv-g1-design-validation-r01/dv01) と [第5稿](https://github.com/mereep11001zzz-sketch/livs/tree/e548865f100b1613a5a176a2d68e57eb13b1182a/docs/design/human-liv-g1-design-validation-r01/dv01) は編集原本、撮影版、最初の原画角比較の固定点。撮影版は人物ごとの `r04/study.blend`、`r05/study.blend`。後から増やした画角もこれらから撮影した。

### M01　鼻底と唇は局所の面を再生成

- 第4稿の鼻柱下端に濃い点があり、口裂の端が中ほどより上がり、笑って見えた。第5稿では [鼻底と唇の支持曲面](https://github.com/mereep11001zzz-sketch/livs/blob/4ee08178952595c6fde20ea456fc95d67f5c26ad/docs/design/human-liv-g1-design-validation-r01/dv01/M01/portrait.py) の高さと奥行き、口裂から上唇へ向かう弧を組み直した。位置の点のみを動かしていない。
- 局所の再分割で頂点・面の順序が変わるため、第4稿の頂点番号への転送は両姿勢とも拒否した。`Body` の |X| < 55、Y > 120、1585 < Z < 1668 mm を除いた **671,946頂点** と領域外の面・材質を、座標と灰色係数の順に照合した。[手順](../M01/inspect_change.py) と [照合記録](../M01/inspect-change.json) を参照。眼球とパンツも維持している。範囲の境界を横切る面は領域外の一致件数に含めない。
- 原画座標で口裂の両端寄りの平均高さから中央を引いた値は原画 +1.0 px、第4稿 −2.1、第5稿 +1.4。下向きが正。対応する [列をずらした再読](lip-profile-r05.csv) を残した。陰影や輪郭の影響を含む。鼻根や内眼窩はこの変更で改善を狙った範囲外。

### F01　後頭部とまぶた、耳垂は別の変位

- [3領域の制御](https://github.com/mereep11001zzz-sketch/livs/blob/98349a1a16042ed172a0ca4c9a11f46871588a98/docs/design/human-liv-g1-design-validation-r01/dv01/F01/supports.py) は後頭部から頸部への曲面の終わり方、眼球に沿う上下瞼と頬の支持面、耳垂の自由端の巻き込みを別々に扱う。上瞼の縁の暗い材質が目頭の奥に回る範囲の制御は形状から分けた。
- 後頭部の Z=1543 mm 近傍の折れが弱まった。作者の限定測定と、より広い範囲での [独立検算](nape-profile-r05.csv) では最大値を探す区間が異なる。後者の正中は 3.134° から 0.352°。耳垂の [同じ高さの外縁](visibility-r05/F01-lobe.jpg) は v=218 で原画 u=258.58、第4稿 244.95、第5稿 254.44。耳輪の推定点は髪と裸耳で対応が不明。36.62 px の差を理由に耳全体を動かさない。
- [対象領域](layers/F01-r04-r05.csv) は変形前の世界座標 mm、動いた頂点は後頭部12,120、眼瞼周辺34,565、耳垂7,690。それ以外の750,764頂点、全三角形の並び、眼球と下着の形状は両姿勢で一致。見落としがちな目尻側は次の判断対象に残した。
- [差分ファイル](layers/F01-r04-r05.npz) の `id1` と `id2` は各姿勢での評価後の体表頂点番号、`delta_mm1` と `delta_mm2` は XYZ の変位。2姿勢で局所差分が一致した。同じ座標、向き、頂点・面順の入力にだけ加算する。材質、布の物性、リグを含む汎用モーフではない。

## 再検算

`dv01` で各版の [収集](../shared/pipeline.py) により `$WORK/r04/M01/meshes` と同形式の作業用配列を用意する。入出力には既存の原本と一時フォルダを分ける。

```sh
python3 -B qa/layer_replay.py "$WORK" "$WORK/changes" r04 r05 M01 F01
```

[検算器](layer_replay.py) は原本の SHA、カメラ、シーン再読込後の三角形と座標、両版の監査状態を確認する。F01 では保存した差分を再読して適用し、全頂点の最大残差が両姿勢とも 0 mm。身長 1% 増加、幅 1% 増加、面順変更、面反転、別姿勢、ID 逆順、破損した行数、1点の変位改変、二重適用の9条件を両姿勢で拒否した。変更した体格への移送には新しい範囲と対応の確認が必要。意図しない適用を防げたことだけを示す。

## 第5稿から第6稿への局所曲面制御

第6稿用に別個の全身を流用せず、同じ本人の第5稿を再生成する工程に局所編集を組み込んだ。実験ではその本人の第5稿にだけ制御を適用した。比較した候補ごとに全身の原本を増やさず、選んだ D を再生成した段階でだけ第6稿の編集原本を保存した。

|対象|入力・制御・実画|評価済みの体表で変化した頂点と拘束|同一条件の印象と副作用|
|---|---|---|---|
|M01|[第6稿原本・コード](https://github.com/mereep11001zzz-sketch/livs/tree/57bef624cda86e802ddc2e2e86240f02cb9d1391/docs/design/human-liv-g1-design-validation-r01/dv01/M01)・[対照と断面](../M01/brow-study-r06/README.md)・[原画角](../views/r06/M01-facial.jpg)|[25,195点の Y のみ](layers/M01-r05-r06.csv)。変位の絶対値の最大は 3.880 mm。712,067点不変。|最初は丸い突起、次に眉の下の横帯、その後に真横の二段輪郭が出た。正中と眉頭内側の接線を分けて調整した。中央に短い陰が戻った。画面左の眼窩と下瞼の面は依然弱い。|
|F01|[第6稿原本・コード](https://github.com/mereep11001zzz-sketch/livs/tree/442fc1b0aee7c2295f0d8d1ac87682349a536a7a/docs/design/human-liv-g1-design-validation-r01/dv01/F01)・[局所試案](../F01/lid-study-r06/README.md)・[原画角](../views/r06/F01-facial.jpg)|[4,278点の YZ](layers/F01-r05-r06.csv)。変位長の最大は 2.245 mm。800,861点不変。制御する4,292点には、保存した単精度の座標が変わらない点も含む。|目尻側だけを早く下ろし、斜めから折れた上面の厚みを一部戻した。真横の小さな三角面と端の暗い返しが残った。|

**再現**　撮影版の座標を双方で読み、姿勢ごとに並び・表裏を含めた検査を行った。立位も A も、[男性](layers/M01-r05-r06.json)・[女性](layers/F01-r05-r06.json) とも局所の差分は姿勢間で一致した。その他のメッシュは同じ形状で、正規の入力への復元残差は全て 0 mm。異常入力9種を各姿勢で全て拒否した。ここで保存した差分は撮影版からの再計測値。丸め前の制御量は作者のレシピを使う。

```sh
python3 -B qa/layer_replay.py "$WORK" "$WORK/changes" r05 r06 M01 F01
python3 -B qa/reading_repeat.py "$WORK/repeat" r05 r06 M01 F01
```

**読みの変動**　同じカメラで初読点を毎回記録してから [画像の差](reading_repeat.py) を検査した。[男性](repeat/M01-r05-r06.csv) は読取位置どうしの差が両読取幅の和に収まった。[女性](repeat/F01-r05-r06.csv) は明瞭点の左右鼻翼、推定点の左右頬輪郭で和を超えた。頬の推定点は頬のほぼ垂直な縁のどの高さを採るかで 26 px 動く。この表は原寸 1,000 px。原画の顔の 1 px は原寸の 2.5 px。

女性の鼻翼は [独立初読](F01-r06-initial-read.md) が統括の第6稿読取に近い。[同じ鼻の独立検査](review-ala-r06.md) では鼻翼・頬で7,700本の初回交点が第5・6稿で一致した。鼻翼の急な斜面を読むか、そこから約8 mm外の頬へ戻る位置を読むかで判定が変わる。鼻の造形がこの二版間で退行したという証拠はない。手読点を前の位置に置き直さず、第6稿の明瞭点 22 / 24 と両方の読取を残した。人の見え方を点の集計から独立に扱う理由でもある。

## 第6稿から第7稿　局所の形を変え、読み取りのばらつきを保つ

[独立した初読と全身・顔の四面](review-r07-initial.md) を残した。男女とも顔の原画角だけを拡大して評価すると、斜めでの副作用を見落とす。選択前に正面、斜め、光源を反転した局所の実像を並べ、選んだ案を全身の同一形状に組み込んで撮影した。変更の前後で、両者とも各姿勢の三角形の向き・並びを保ち、眼球と下着は不変。作者は別々で、部位の差分を互いに転用していない。

|追跡|M01　下瞼の下から頬骨へ|F01　鼻翼の外から頬へ|
|---|---|---|
|第7稿固定|[編集原本と生成コード](https://github.com/mereep11001zzz-sketch/livs/tree/81488c25d8fef81396022deb5269e2ce1c0df1b1/docs/design/human-liv-g1-design-validation-r01/dv01/M01)・[同条件の顔](../views/r07/M01-facial.jpg)|[編集原本と生成コード](https://github.com/mereep11001zzz-sketch/livs/tree/5bdfa4e31fb8d70f04607d3af65618dbe38f4b2c/docs/design/human-liv-g1-design-validation-r01/dv01/F01)・[同条件の顔](../views/r07/F01-facial.jpg)|
|比較した選択肢|[下瞼直下で前後に傾く面の作り方を変えた4案](../M01/orbit-study-r07/README.md)。第6稿の二段目は A で弱まっても明るい幅が広い。C はその下にもう一本出た。D は作者の第一候補だったが、斜めでは瞳下から目頭の弧が目袋に見えた。独立担当と統括は B を支持した。|[鼻孔を保ち、頬に戻る面の接線を変えた4案](../F01/alar-study-r07/README.md)。A と B は斜め下で縦溝が目立つ。C は上側の弧が長い。D を選び、鼻孔から外側に短い返りを作った。|
|制御・範囲|[制御表](../M01/orbit_control.py)・[頂点対応](../M01/orbit-r07.json)。両姿勢それぞれ [17,846点](layers/M01-r06-r07.csv) を Y 方向のみ。最大 3.388 mm、719,416点不変。|[支持面の制御](../F01/alar_support.py)・[頂点対応](../F01/alar-layer.json)。両姿勢それぞれ [3,655点](layers/F01-r06-r07.csv) を XY 方向。最大 2.454 mm 未満、801,484点不変。|
|実測|[原画角の最暗行](../M01/orbit-study-r07/common.json) は 7 px 幅の窓で左右 170 / 171 → 172 / 172、原画 175 / 175。原画右は窓を左にずらすと 174。[瞳下の縦断](section-profile-r07.csv) の 1 mm ごとの前後差の最大が右 1.372 → 0.993、左 1.425 → 0.993 mm。|[最も急な所から30°に戻るまでの幅](../F01/alar-profile.csv) は原画 v=209、画面左 4.96 → 2.58、右 4.78 → 2.76 px。[独立した横断](review-ala-r07.md) でも H08 の急傾斜の幅が狭くなった。|
|副作用・未解決|[22組の画像差](initial-pair-r06-r07.json) のうち、輪郭が動いたのは男性の右斜め35°だけ。反対側の目下から頬が 40 行で 1〜2 px 外へ出た。眉間から目頭の硬さ、耳根の帯、顎下の角が残る。|[反転光の画面右の鼻孔と外側の陰](review-ala-r07.md) がつながる角度がある。外眼角から頬へ渡る斜めの明線が強く、正面で瞼の開きが足りない読みもある。|

[男性](layers/M01-r06-r07.json) と [女性](layers/F01-r06-r07.json) は立位と A 姿勢で対応する局所変位が同一。各原本から読んだ頂点の順、座標、面の接続と向きを固定し、指定した入力への復元後の最大残差は全て 0 mm。各姿勢ごとに、身長変更、横幅変更、面順変更、巻き方向反転、別姿勢、頂点番号入替、差分の欠落、差分の改変、適用済みの計9種を拒否した。再利用用の共通モーフと解釈しない。

### 鼻翼の測定位置の交差検算

第6稿と第7稿で鼻翼を支える同じ頂点が横へ動いた。[各稿の鼻翼点を通した断面](review-sections-r07.md) と [同じ X で両稿を切った断面](fixed-ala/meta.json) を区別した。両原本をもう一方の稿の左右の X に切り直し、元の切断面4枚も再計算して保存済みの float32 座標と照合した。再切断分は [全周の座標](fixed-ala/curves.npz) に格納した。

|本人右・H08 の例|第7稿の前方 Y から第6稿の前方 Y を引いた値|
|---|---:|
|それぞれの点を通る X を使う|+0.529 mm|
|双方を第6稿の X = 17.16925 mm で切る|−4.083 mm|
|双方を第7稿の X = 16.07513 mm で切る|−1.265 mm|

[両側・全組合せ](fixed-ala/differences.csv) で符号が逆転した。これは固定した位置での最前面の差で、同じ頂点の変位ではない。左右それぞれ2つの位置、2つの高さ、2つの形状の [16交点](fixed-ala/checks.csv) を [独立した横断から求めた値](section-delta-r06-r07.json) と照合し、最大差 0.000007 mm 未満。原画から得られる精度や設計許容値とは別の数値。

### 読み違いを消さない

[女性の初読点どうしのずれ](repeat/F01-r06-r07.csv) には目頭の上縁と下縁、鼻翼の返り、頬の高さの選択が含まれる。左右の頬を手で選んだ高さが原画座標で 189.2 と 216.4 に分かれた。[同じ高さ 195 で頬が奥の耳を隠す境](../F01/cheek-read-r07/README.md) は両稿で一致する。この補助検査は初読を置き換えない。第7稿で耳垂は明瞭点の読取幅に入った。髪で隠れる推定耳輪と裸耳の最外端は同じ位置か未確認。

```sh
python3 -B qa/layer_replay.py "$WORK" "$WORK/changes" r06 r07 M01 F01
python3 -B qa/reading_repeat.py "$WORK/repeat" r06 r07 M01 F01
python3 -B qa/fixed_planes.py "$WORK" "$WORK/fixed-ala"
python3 -B qa/initial_pair_r07.py > "$WORK/first-pair.json"
```

`WORK` は版別・人物別に撮影版の評価形状を取り出した場所を指定する。同じ局所を選ぶのに必要なコード・差分、領域外の検査、各案の副作用を保存した。投影上の一点に合わせる追加修正はここで終え、目頭と外眼角の形、四肢のつながり、内部構造は未合格として扱う。
