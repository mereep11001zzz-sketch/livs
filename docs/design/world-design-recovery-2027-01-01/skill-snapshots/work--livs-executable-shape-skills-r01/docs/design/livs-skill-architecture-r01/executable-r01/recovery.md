# G1 回収記録　非人体の局所編集・個体生成・観測修正

**2026-12-25 JST　既存成果の回収・静的照合は合格。** [停止時の結果索引と実行レシピ](README.md) ／ [再現記録](verified.json) ／ [照合用 SHA-256](SHA256SUMS) ／ [比較例 P](review/plates/P.png)

`work/livs-executable-shape-skills-r01` の[停止版](https://github.com/mereep11001zzz-sketch/livs/commit/9eb4f93a706f9f8d79386a2b60eb40021540f62d)は回収開始時のローカルと GitHub で一致。後続コミットはなく、同じ Cloud の未コミット10ファイルを[そのまま固定](https://github.com/mereep11001zzz-sketch/livs/commit/db90956ba0ed3011719dde87f693b3bd78595a39)した。内訳は下記7スキルへの案内追記、結果索引、[時間](time.json)、再現記録。今回追加したのは既存証拠の回収と照合記録のみ。[§17.4](https://github.com/mereep11001zzz-sketch/livs/blob/235af66bc43d33cffe94cba64013a84992a3ec02/docs/design/livs-skill-architecture-r01/executable-integration-design-r01.md#L812-L818)と[後続の§17.5](https://github.com/mereep11001zzz-sketch/livs/blob/a0ed2c2d3e3490497bb4735fb786eca553bd5fa2/docs/design/livs-skill-architecture-r01/executable-integration-design-r01.md#L827-L828)に従い、生成・試験・撮影・Blender再起動・新規目視評価は行っていない。

## 入口と責務

リポジトリ直下の [`python3 tools/cloud/shape_skills`](../../../../tools/cloud/shape_skills/__main__.py) が共通入口。9コマンドの引数と振り分け、参照先、記録を静的に照合した。実行例は停止時の手順で、次の試験の開始許可を含まない。

|能力|既存スキルの分担|操作と制約|前回の証拠|
|---|---|---|---|
|S1|[organic-sculpt](../../../../.agents/skills/livs-organic-sculpt/SKILL.md) が局所操作、[surface-integration](../../../../.agents/skills/livs-surface-integration/SKILL.md) が支持と境界|[`edit`・`transfer`・`replay`](../../../../tools/cloud/shape_skills/sculpt.py)。移送は同じ分割・対応フレームに限定。差分は元形状に結び付ける。|[Agate](data/0/controls.json)・[Jasper](data/1/controls.json) とも押引き、+210 mm³、保積平滑化を記録。保護点の移動0。Jasperの端の角は残った。|
|S2|[anatomical-variation](../../../../.agents/skills/livs-anatomical-variation/SKILL.md) が共通生成、[anatomical-part-design](../../../../.agents/skills/livs-anatomical-part-design/SKILL.md) が部位IDと局所軸|[`generate`・`change`・`inspect`](../../../../tools/cloud/shape_skills/generate.py)。`inspect` はS1と共有。支持角・軸の変更には局所編集前の対応が必要。|[2支持](data/0/controls/spec.json)・[3支持](data/1/controls/spec.json)の独立軸、複合、復元。S1・S2の不成立例は各組10件拒否。|
|S3|[reference-reconstruction](../../../../.agents/skills/livs-reference-reconstruction/SKILL.md) が観測と修正、[modeling-art-direction](../../../../.agents/skills/livs-modeling-art-direction/SKILL.md) が判断条件、[visual-quality-review](../../../../.agents/skills/livs-visual-quality-review/SKILL.md) が独立判定|[`capture`](../../../../tools/cloud/shape_skills/camera.py) → [`repair`](../../../../tools/cloud/shape_skills/correct.py) → [`review`](../../../../tools/cloud/shape_skills/judge.py)。校正済み4面から推定し未使用4面でも照合。技術棄却を目視票で覆せず、票なしは元を保持。|[測定0](data/0/measured.json)・[測定1](data/1/measured.json)で修正6件、正常2件は無変更。[負例0](data/0/adversarial.json)・[負例1](data/1/adversarial.json)で逆操作と範囲外変更の計4件が元に復帰。|

**入口の注意**　スキルと索引の `tests/blind.py` は補助ファイルの略記。実際の入口は [`python3 tools/cloud/shape_skills/tests/blind.py`](../../../../tools/cloud/shape_skills/tests/blind.py) で、9コマンドとは別に試験先・匿名画像先・順序JSONを受け取る。[verify.py](../../../../tools/cloud/shape_skills/tests/verify.py) は下記の既存票を照合・転記する。`--first` で先行出力を渡す場合だけ180枚と観測40組の比較も行う。新しい試行への票の転用や独立評価者の認証はできない。

## 前回の独立目視と回収画像

[初読](review/initial.md)と[再読](review/recheck.md)は前後・数値を伏せた評価。画像は左から参照、L、R。表内の L/R が修正側。[初読対応](review/initial-order.json)・[再読対応](review/recheck-order.json)の22画像は各SHA-256と一致。[系列0](review/plates/series0.png)・[系列1](review/plates/series1.png)は左から生成、複合、押し、平滑化。系列2枚には当時の対応表ハッシュがないため今回の回収値を記録した。

|対象|広い支持の不足|圧痕|段差|正常／退行対照|
|---|---|---|---|---|
|Agate|[P・L](review/plates/P.png) [別光ほか](review/plates/P-more.png) [B6Q](review/receipts/B6Q/decision.json)|[Q・L](review/plates/Q.png) [別光ほか](review/plates/Q-more.png) [X3J](review/receipts/X3J/decision.json)|[G・L](review/plates/G.png) [別光ほか](review/plates/G-more.png) [K4T](review/receipts/K4T/decision.json)|[B](review/plates/B.png)／[J](review/plates/J.png)|
|Jasper|[I・L](review/plates/I.png) [別光ほか](review/plates/I-more.png) [U5P](review/receipts/U5P/decision.json)|[A・R](review/plates/A.png) [別光ほか](review/plates/A-more.png) [G7Y](review/receipts/G7Y/decision.json)|[F・R](review/plates/F.png) [別光ほか](review/plates/F-more.png) [W2R](review/receipts/W2R/decision.json)|[H](review/plates/H.png)／[C](review/plates/C.png)|

[初回のB6Q](data/0/initial/measured.json)は目視で好まれても折れが増えて棄却。[D](review/plates/D.png)・[E](review/plates/E.png)を残し、変更後はP・Qの票を使用。B6Qの[補間2点](data/0/B6Q/result.json)は推定。前後の形状ハッシュ、[転記票・選択結果](review/receipts/)、再現記録が6件とも一致した。正常例は元と同一。退行例の復帰先は元の圧痕形状と一致した。

## 版と照合範囲

- [事前登録](https://github.com/mereep11001zzz-sketch/livs/commit/4224eef57f4cd0506d87098b877e1f7bb55d15a0)から[カメラ](../../../../tools/cloud/shape_skills/cameras.json)・[閾値](../../../../tools/cloud/shape_skills/criteria.json)・[正解の定義](../../../../tools/cloud/shape_skills/tests/oracle.py)のGit blobは不変。[前回の再現実行版](https://github.com/mereep11001zzz-sketch/livs/commit/10310a875006b1600824a43e8eb7051f3d7ba66a)から停止版への追加は再読記録と検査スクリプトのみ。[実行条件](plan.md)と前回の所要時間70.515秒を照合した。
- 固定済み `data/` 78ファイルが前回の作業先とバイト一致。初回・時間・Blenderコンテナを除く58ファイルは前回の別実行側とも一致。Blender 4.3.2で再読込した4点の[生成0](review/receipts/0-base/inspection.json)・[修正0](review/receipts/0-B6Q/inspection.json)・[生成1](review/receipts/1-base/inspection.json)・[修正1](review/receipts/1-U5P/inspection.json)の形状IDは対応原本のNPZと一致。前回の再撮影正面の画素ハッシュも各原本の撮影と一致。ファイル全体のSHA-256と形状IDは別に管理する。
- 前回の2出力に残る各180枚のRGBA画素集計は双方とも `c50ebf1613f39061996d490e32a633e763d7aab7a891219cf6ae41ab0c3cd066`。PNGは日時などのメタデータが異なる。観測・保留40組のNPZファイル集計は双方とも `e0319d8a52478a7e3a731f508de3410db8513ed293aab7d80c3c0f619df04889`。集計は相対パス順の `[パス, SHA-256]` 配列を空白なしJSONにしたSHA-256。全中間出力は前回のCloudに保持し、Gitには既存比較図と必要な記録を収録。配布物はリポジトリ直下で `sha256sum -c docs/design/livs-skill-architecture-r01/executable-r01/SHA256SUMS` から照合できる。

## 引き渡しと未達

- 既存LIVSの両枝でスキル定義のパスは同じ22件。停止版から設計版への差は `livs-lean-engineering`、`livs-procedural-lookdev`、`livs-modeling-art-direction` の3件。今回の7件と重なる最後の1件は、将来の統合時に設計枝の全領域向け追記も保持する。設計枝やmainは変更していない。
- [外部42＋2の対応資料](https://github.com/mereep11001zzz-sketch/livs/blob/7686527db6632b309fd15a655722c565543e7dd7/docs/design/livs-skill-architecture-r01/README.md#L190-L216)は資料のみ参照。制作順・局所制御・固定撮影・独立評価は上の既存責務と重なる。外部スキル本体の導入・実行は行っていない。Cloudでのスキル自動選択、技能あり／なしの隔離比較と品質向上の因果は未証明。
- G2へ渡せるのは局所フレーム、固定境界、差分と復帰、校正した投影と独立評価の手順。再利用の実証は原点から各方向に交点が一つの非人体曲面2組まで。単眼原画からの奥行き、人体の作風一致、全身・個体差、ゲームは未達。G2aのP0〜P3共通生成、部位閉体積・関節と物理代理の対応、四面・断面、質量・重心・慣性の同版保存は未実施。本人の別指示まで停止。
