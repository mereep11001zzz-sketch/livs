# DV01 での造形スキルの適用

[固定基準 e851414](https://github.com/mereep11001zzz-sketch/livs/blob/e85141448501c9cff1f660b5e56d2c70f08e6813/docs/design/modeling-skill-standard-r01/README.md) の共通標準・適用台帳・評価例と、下記の3件を指定コミットから取得して読んだ。主担当、男女別の造形担当、作者から独立した検査担当が、進行中の同じ DV01 の判断に使った。設計検証用の試作に限る。

|読んだ手順と Git blob|この工程での使い方|判断の根拠|
|---|---|---|
|[造形方針](https://github.com/mereep11001zzz-sketch/livs/blob/e85141448501c9cff1f660b5e56d2c70f08e6813/.agents/skills/livs-modeling-art-direction/SKILL.md)　`b0ac9457ee20a9029c154d8ff6ffc0151550f613`|原画の同じ点・画角・露出を保つ。直接見える面、推定、遮蔽、未観測を区別。補完図同士の不一致を部位別に判断する。|[原画と補完図](../views/README.md)・[点別の履歴](visibility-r03/read-by-point.csv)・[第3稿の独立目視](review-r03.md)|
|[有機形状](https://github.com/mereep11001zzz-sketch/livs/blob/e85141448501c9cff1f660b5e56d2c70f08e6813/.agents/skills/livs-organic-sculpt/SKILL.md)　`bd74b1c8631c73711cc87f2234e51ea2767d8581`|毛髪や色に頼らず、頭蓋と顎、眼窩と瞼、鼻柱と人中、頬と耳、肩・膝の支持面を再検討。体表の向きと影が変わる位置を別照明・断面で照合する。|[下眼窩と足底の比較](section-profile-r03.csv)・[口裂の暗線](lip-profile-r03.csv)・[可視面の測定](../shared/normal_field.py)|
|[製品メッシュ](https://github.com/mereep11001zzz-sketch/livs/blob/e85141448501c9cff1f660b5e56d2c70f08e6813/.agents/skills/livs-production-mesh/SKILL.md)　`be9d05cfdb3c1ec26b9791c727a8e6544aa06998`|今回に該当する前提のみ。身体と衣類の分離、編集用原本、別起動、両姿勢の境界・交差、再生成の比較、保存履歴を確認する。|[検査法](README.md)・[男性の再構築](replay-M01-r03.json)・[女性の再構築](replay-F01-r03.json)|

適用項目は [A01 ヒトリヴと A06 衣服](https://github.com/mereep11001zzz-sketch/livs/blob/e85141448501c9cff1f660b5e56d2c70f08e6813/docs/design/modeling-skill-standard-r01/application-matrix.csv)。[例題と今回の対応](skill-application.csv) は判断の範囲を示す。自動選択の成功率や、第三者スキルとの比較試験は未測定。今回の読込は指定されたファイルを明示的に読む手順で行った。前後の稿には形状の変更もあるため、結果の差をスキルだけの効果とはみなさない。

## 実行経路

[受入時の実動作](../START.md) は同じ LIVS Cloud の Persistent で実施。MCP の初期化、関節試験体と Geometry Nodes の柵の試験、保存した人体の inventory を区別した。人体の造形・保存・撮影は Blender 4.3.2 のヘッドレス CLI と bpy、Cycles CPU。既存の人体のメッシュは入力にしていない。試験用の関節形状や柵も人体には入らない。外部の Scenario、Blender Agent Studio は固定標準にある参考例にとどめ、5.2 の API、外部スクリプト・モデル・依存はこの適用時に導入していない。受入時から使う環境と一時依存は [実行記録](../START.md) に記載した。

## 数値と目視を切り分ける

[顔点の固定台帳](../../../human-liv-face-identity-r04/landmarks.csv) の分類と座標・読取幅を全行で突合する。登録用の左右瞳を分母から外し、原画上の各軸の差が原画と実画の読取半幅の和以内にあるかを集計する。中央値は切り出し原寸での2次元距離。外観の採用閾値には使わない。

|直接見える点だけ|第1稿|第2稿|第3稿|第3稿の推定分|遮蔽・未観測|
|---|---:|---:|---:|---:|---:|
|M01|31 / 32|29 / 32|32 / 32|3 / 3|3・1|
|F01|20 / 24|24 / 24|24 / 24|6 / 7|7・1|

[再集計](visibility-r03/classes.json) は [別工程の監査](https://github.com/mereep11001zzz-sketch/livs/blob/e85141448501c9cff1f660b5e56d2c70f08e6813/docs/design/human-liv-g1-design-validation-r01/visibility-audit-r03.json) と分類、点数、範囲内、範囲外の点名・差まで一致。第3稿の F01 の画面右の耳の推定点は 36.649 px 離れる。髪の間に見える部分と、裸耳の最大外端との対応は証明できない。この差から耳の位置を決めていない。[原画から読んだ境界](../F01/r03/visibility/read.json) は画像上の遮蔽についての記録。体表との交点を毛根とはみなさない。

[824ecf5](https://github.com/mereep11001zzz-sketch/livs/tree/824ecf5076c1fa1292054495739ea4feb453c319/docs/design/human-liv-g1-design-validation-r01/dv01) の時点では比較図は未保存だった。その後の [固定比較](https://github.com/mereep11001zzz-sketch/livs/tree/5c81277530ffa49b0e9955c4f5b10ceceaf345be/docs/design/human-liv-g1-design-validation-r01/dv01) の主要30枚ずつを独立に確認し、両者とも造形は要修正と判断した。男性は鼻下と笑って見える口元、女性は目尻と鼻翼下の影が優先。両者の下瞼から頬へかけての段差は第2稿より小さい。

## 照明・法線・曲率の読み方

[単一灰色試験](../shared/uniform.py) は開き直した撮影版に一時的に線形 RGB 0.44、粗さ0.72、IOR 1.40を適用する。眼球・眉・唇の材質境界も消す。保存した4灯と、それぞれの世界 X 位置を反転した4灯で同じ画角を撮る。出力は 704 px、最大24サンプル。体の補助光試験では着装と元の灰色材質を保つ。通常の各稿の撮影原本を上書きしない。

[法線と曲率](../shared/normal_field.cpp) は保存原本と一致した評価後の全三角形から、正投影の画素中心で最前面を求める。RGB は画面右・上・カメラ向きに対する法線成分を −1 から +1 で符号化。面積重み付き頂点法線を三角形上で補間する。曲率は左右・上下の実位置と法線の中心差分から求めた有限範囲での平均曲率の近似。外に凸が赤、凹が青、ほぼ平らな箇所が白、灰色は判定外。視界の端、遮蔽、物体をまたぐ差分、法線が大きく回り込む位置は除外する。半幅は頭・手足が約2 mm、肩・膝が約5 mm。色の上限はそれぞれ ±0.12、±0.05 mm⁻¹。[男性](../M01/r03/relief/field/fields.csv)・[女性](../F01/r03/relief/field/fields.csv) の表に実際の差分幅・母数・除外数を示す。幾何の荒れを探す補助であり、遮蔽領域の曲率や病理、組織を推定しない。

計算自体は既知の平面、重なり、物体境界、半径30 mmの球で検算。[試験例](../M01/r03/relief/field/fields.json) では平面の最大絶対値は 0、球の理論値 0.033333 mm⁻¹ に対し中央値 0.033341、絶対誤差の95百分位 0.000228 mm⁻¹。これは検算用図形での誤差で、顔の許容差を意味しない。各図は原画・実レンダー・全方向・断面と併読する。
