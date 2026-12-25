# LIVS G2a　骨盤から脚への接続検証

**P0で停止。12項目中、合格5、不合格1、未検証6。** 2026-12-25 10:22 JST の本人許可範囲。校正とP0の物理量・接続検査は通った。方式名を伏せた[独立目視](stage1/review/matched-visual.md)では、両方式とも骨盤の下に大腿の付け根を縁取る段差が残った。個体差の生成、編集・復帰、未見入力の開封には進んでいない。対象は人工の静止形状。人体の作風・製品採用・実運動・ゲームの評価は対象外。

[比較図を開く](comparison.jpg)　•　[技術判定](stage1/matched-technical.md)　•　[実測差](stage1/diagnosis.json)　•　[固定ファイルの再読込](retrieval.json)

![同一倍率の正面、背面斜め、実断面。左は共有断面、右は局所再構成](comparison.jpg)

## 判定と入力

[固定設計 §19](https://github.com/mereep11001zzz-sketch/livs/blob/bd20f8ccd9f9900c6c469a0641542889522753d7/docs/design/livs-skill-architecture-r01/executable-integration-design-r01.md#L866) に従った。[事前登録](registration.md)は [aca9009c](https://github.com/mereep11001zzz-sketch/livs/commit/aca9009cae434b5fad06cbc6644a736e243c5547)。[入力](../../../../tools/cloud/g2a/registered.json)と[単位・閾値・カメラ](../../../../tools/cloud/g2a/protocol.json)は不変。全P0の正規化入力 SHA-256 は `416a3c60bdc7fcb3ab16a3cb5a5ac05ac84362c41ecf39aa36d309d2db504af7`。[初回](stage1/technical-review.md)と[条件をそろえた比較](stage1/matched-plan.md)を分け、制作側は独立担当の判定を維持した。

|G2A|結果|実測・根拠または未実施の理由|
|---|---|---|
|01|合格|[校正](stage0/README.md)・[独立検算](stage0/independent.md)。2 kgの箱5条件、非対角符号と慣性変換、12負例を拒否。楕円台の質量差は面積補間1.062 g、半径補間158.849 g。後者を棄却した。|
|02|合格|[P0入力](stage1/field-local/input.json)と[対応表](stage1/field-local/graph.json)。24基準点、16部位×4組織、左右・単位・接続・代理7部位を照合。|
|03|合格|[Kの積分](stage1/direct/measure.json)・[Mの積分](stage1/field-local/measure.json)。区画・部位・組織別総量・全体の質量差はいずれも10 g以内。最大は全体0.414 g。|
|04|合格|[Kの交差](stage1/direct/contact.json)・[Mの交差](stage1/field-local/contact.json)。共有11面、1,344頂点対。42断面の最大寸法差0.0613 mm以下。足底Z=0、意図しない重なりの検出0。外観は12で判定。|
|05|合格|[独立積分と座標変換](stage1/matched-technical.md)。重心差 ≤ 3.4×10⁻¹⁵ m、慣性成分差 ≤ 1.14×10⁻¹³ kg·m²。中立姿勢の同一版に限定。|
|06|未検証|P0外観未達のためP1〜3を生成せず。P2相当の校正楕円台は身体生成に数えない。|
|07|未検証|右大腿の筋・脂肪、自動候補、固定体重の4編集を未実行。|
|08|未検証|P0右大腿に診断点はあるが、左右・固定部位を伴う編集後の追跡は未実施。|
|09|未検証|E-LOCK、誤ID、旧版混入等の拒否と復帰は未実施。校正用負例とは別。|
|10|未検証|別担当が成立2件と不成立1件を[事前に封印](holdout-seal.json)。制作側は具体値を取得せず。|
|11|未検証|P0の固定ファイル取得と原本再読込を確認。同一生成器による別出力先への反復生成と全ケース照合は次段のため未実施。|
|12|不合格|[匿名K/Mの識別と理由](stage1/review/matched-visual.md)。局所負例の側は[対照図](stage1/review/M-control.jpg)のAと正しく識別。両案とも骨盤外周の折れが別照明と実断面に残る。|

## 原本と実レンダーの比較

|P0の記号と方式|編集原本・数値形状|四面・上下・斜め|別照明・寄り|閉面を切った断面|
|---|---|---|---|---|
|K　共有断面|[Blender](stage1/direct/model.blend) / [NPZ](stage1/direct/geometry.npz)|[8方向](stage1/review/K-views.jpg)|[6図](stage1/review/K-local.jpg)|[縦横](stage1/review/K-cuts.png)|
|M　局所再構成、補間条件を統一|[Blender](stage1/field-local/model.blend) / [NPZ](stage1/field-local/geometry.npz)|[8方向](stage1/review/M-views.jpg)|[6図](stage1/review/M-local.jpg)|[縦横](stage1/review/M-cuts.png)|
|V　同じ再構成の初回、参考のみ|[Blender](stage1/field/model.blend) / [NPZ](stage1/field/geometry.npz)|[8方向](stage1/review/V-views.jpg)|[6図](stage1/review/V-local.jpg)|[縦横](stage1/review/V-cuts.png)|

外包は67,994頂点、135,968三角面。原本では `Envelope` を非表示にし、`Tissue partitions` コレクションの表示を有効にすると排他的な64区画を編集できる。入力と構造表はテキストとして内蔵。外包と内部区画の直接編集は自動連動しない。測定値は保存時点のもの。NPZは内側から骨・その他・筋・脂肪までの累積閉殻を持つ。隣接殻の差を1回ずつ数え、表皮は質量0。頭頸、左右の上腕・前腕・手は質量と慣性を持つ代理。手首は点接触、足底は規定の矩形支持板。

|数値|解析目標|K 実測|M 実測|
|---|---:|---:|---:|
|質量 kg|70|69.999587|69.999586|
|閉体積 L|68.118618|68.118217|68.118217|
|膝高 mm|520|520|520|
|大腿中点幅 mm|164.378|164.437|164.437|
|右股共有辺の最大法線角|診断値|65.76°|37.85°|
|骨盤中央192辺の法線角中央値|診断値|57.56°|61.23°|

### 判定を左右した箇所

1. [初版](stage1/initial)では胸郭と上腕代理の三角面が片側144組／154組交差。両案で骨格・端面・中点を固定し、上腕の近位軟部だけを断面内で外にずらした。[初回の修正前後と負例](stage1/review/controls.jpg)の破綻側は上からB・A・A・Bで[匿名判定](stage1/review/visual.md)と[対応表](stage1/review/key.json)が一致。修正後の同じ高さでのX方向最小間隔はKが8.819 mm、Vが8.918 mm。交差検査は単精度BVH候補、倍精度の交差判定、代表点の包含検査。接線・同一平面・分解能以下の重なりは見逃し得る。
2. Vは初回の目視で接続のみ合格。しかし端・中央・体積を保ちながら、骨盤以外にも接線を丸める補間を使った。胸郭の正規高さ0.90625で面積線形の幅との差が−17.08 mmある。Vは分岐単独の合格根拠から除いた。
3. [KとMの比較](stage1/review/matched-key.json)は骨盤以外の15部位400配列と部位一覧、骨格、規定断面の座標が同一。Mは左右楕円の接続を局所的な体積場の等値面で解き、股中央を丸めた。閉メッシュの離散化と体積補正を含め、骨盤外包の区分線形面積からの最大差はKが0.07085%、Mが0.07905%。全高で解析値に完全一致するとは扱わない。
4. **残る原因**は分岐の中央と骨盤外周で異なる。高さ950→1,015→1,080 mmの面積は0.044→0.087998→0.050 m²。中央の前後で面積の傾きが +0.677 から −0.585 m²/mへ急変する。股中央が丸くなっても外側の張り出しと、その下で細くなり再び広がる輪郭は残った。法線角に事後の合格閾値は設けていない。次の検討箇所は、固定断面・閉体積を守りながら骨盤中央と大腿外側の接線を両立できる補間条件。設計変更・再制作は行っていない。

## 固定版と読み出し手順

[証拠版 48ba9013](https://github.com/mereep11001zzz-sketch/livs/commit/48ba9013cb0a5257e9ea60c9cbdc4c6bc79b6de9)を GitHub からローカルオブジェクト共有なしの別ディレクトリへ取得。変更対象89ファイル、69,249,054 bytesが制作側と一致した。[ファイル別 SHA-256](evidence.sha256)はこの証拠版を対象とし、この索引・照合記録・一覧自身を含めない。[再読込結果](retrieval.json)は3保存版の入力・形状・物理量・原本・確認記録の識別値を持つ。初回 K/V は [67683797](https://github.com/mereep11001zzz-sketch/livs/commit/676837970a51d3f4d50b91f0b0acefc9c545c306)、M は [4997ece4](https://github.com/mereep11001zzz-sketch/livs/commit/4997ece41c4e76505ebb40837acec1ed57225383)。校正も [701d810b](https://github.com/mereep11001zzz-sketch/livs/commit/701d810b3132ffdb3e11f0806c64e3789162b99b) の14ファイルを再取得照合した。

以下は保存版の読取り専用の検査。リポジトリ直下で、[記録した環境](registration.md)を使用する。出力先は同一ファイルシステム上の新規ファイル。新規形状・画像を作らない。Cloud内の Blender 4.3.2 を別起動し、CLIで全メッシュ・14カメラと参照を、既存のMCP `inspect_approved` でメッシュ一覧を照合する。浮動小数点のエクスポート差は最大0.000060 mm未満。

```bash
set -eu
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
P=tools/cloud/g2a
E=docs/design/livs-skill-architecture-r01/g2a-r01
sha256sum --check --quiet "$E/evidence.sha256"
for mode in direct field-local field; do
  python3 "$P/study.py" read "$E/stage1/$mode"
done
out=$(mktemp -d "$PWD/p0-check.XXXXXX")
python3 "$P/check_saved.py" "$out/retrieval.json"
cmp "$E/retrieval.json" "$out/retrieval.json"
```

### 実行経路の記録

[校正コマンド](stage0/README.md)の後、[生成入口](../../../../tools/cloud/g2a/study.py)の `p0 MODE OUT` → `measure OUT` → Blender 背景起動で [contact_audit.py](../../../../tools/cloud/g2a/contact_audit.py) に `-- OUT/geometry.npz OUT/contact.json` → `image OUT`。各版に新規の OUT を使った。K/V の生成器識別値の再現には上記の初回版が必要。M では補間選択を明示した同じ実装を使用した。[共通断面](../../../../tools/cloud/g2a/surfaces.py)・[分岐](../../../../tools/cloud/g2a/branch.py)・[構造](../../../../tools/cloud/g2a/structure.py)・[組立](../../../../tools/cloud/g2a/build.py)・[計測](../../../../tools/cloud/g2a/audit.py)を参照。

各原本フォルダの `generation.json`、`measurement-time.json`、`images.json` に時間と識別値を保存。K/Mの生成は1.21/1.15秒、数値計測は0.73/0.73秒、撮影工程は8.72/8.15秒、再読込・一覧照合は2.72/2.84秒。撮影工程には背景起動と保存も含み、交差検査や人の確認を含む総時間ではない。正投影・Cycles CPU・無地・粗さ0.88・6サンプル・seed 121925。局所負例は右大腿の一時複製だけを絞った。原画像の識別値を残し、公開は[初回の図版](../../../../tools/cloud/g2a/proof.py)と[条件統一後の図版](../../../../tools/cloud/g2a/matched_proof.py)に集約した。撮影時刻入りの全PNGのバイト再現は未検証。[診断と表紙](../../../../tools/cloud/g2a/diagnosis.py)は保存済みNPZと図版から読み取った。

[既存G1の回収記録](https://github.com/mereep11001zzz-sketch/livs/blob/cfd50235efca968d9a875535bb905f657554b108/docs/design/livs-skill-architecture-r01/executable-r01/recovery.md)と150件の台帳を照合。利用したのは正投影基底、意味ID、固定境界と版保全の考え方。旧人体メッシュ・外部モデル・新規依存を使用していない。[作風正本](https://github.com/mereep11001zzz-sketch/livs/blob/f48fd0528723ecd6815457de84b65175b2553ede/docs/design/livs-style-guide.md)と既存枝は変更していない。
