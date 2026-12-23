# LIVS｜Blender→独自エンジンの実ファイル転送契約 R01

2026-12-24 JST。起点 f0ec5d10db75c6c5d56d4ba7d5eb6b3b9ae07a5c。SA02/SA05/SA10/SA12/SA14/SA15/SA18・V-D01の制作前に必要な技術検査。**非人体の自作校正形状だけをBlenderで制作し、固定版にある独自エンジンのローダー部分を無変更・隔離コンパイルして検査。現行ゲーム本体・レンダラー・Windows .exe・ヒトリヴ実モデルは変更も実行もしていない。** 3D造形の採用やゲームの完成ではない。

![出力とローダーの実測境界](transfer-review.png)

## 1. 固定版の実際の結果
- [生成レシピ](build-fixtures.py) をBlender 4.3.2 CPUで実行。校正の非人体梁（20制御頂点の簡単なメッシュ）、人工の骨2本、形状キー、4×4自作チェッカー、簡単な骨キー、半透明などを分離し、12 GLBを生成した。 [combined.blend](fixtures/combined.blend) は複合条件の編集原本、他条件は生成レシピから再現する。人体のモデルや外部完成モデルは使用していない。
- [Khronos glTF-Validator](https://github.com/KhronosGroup/glTF-Validator) の公式npm版2.0.0-dev.3.10（Apache-2.0）をバージョン固定、ユーザー画像を外部に送らずローカル実行。npm packアーカイブSHA-256 4e03dbdc3bc0d1342afd5d2d7ae341a7e3474502ccb872b02dbbaddaee0fdec6。12/12ファイルで形式エラー0。親付きスキン（skin/clip/combined）に各1件の親変換警告、skin-rootは警告0。警告を無視した人体合格にしない。
- [source-check.json](source-check.json)：固定版の engine/src/asset.cpp（blob 43f0bd06cbe834e99ccfdb36feb1257ad3cf0d58）、asset.hpp（6a8634604b600e0cb4379db18866a57eb0b753aa）、engine/third_party/cgltf.h（78ea905f0230a36fae4b7ac69cd70a61296689f0）を取得し照合。g++14.2.0で最小の[ローダープローブ](loader-probe.cpp)と無変更ソースをリンクし、load_glb/poseだけを実行。既存APIの読取試験でありゲーム実装へ変更していない。
- [feature-matrix.csv](feature-matrix.csv)、[probe-result.json](probe-result.json)、[validator-result.json](validator-result.json) の17/17は想定した対応・非対応の判別を通過した意味。ローダーは12件中6受理・6拒否（GLBの用途として非対応のものを正しく拒否）。形式合格とゲーム対応を混同しない。
- [別Blender起動で原本を開き直し、複合GLBを再インポート](reopen-result.json)。骨2本、WidenTopキー、画像1、骨アクション、実メッシュ1個とスキンが保持された。初回はインポーターが作るglTF_not_exportedコレクションのIcosphere補助表示をメッシュとして誤集計し、実資産/補助表示を分離して再試験。既存ローダーは複合GLBを拒否しており、ゲームで利用できる証拠ではない。

| 試験ファイル | Validatorエラー | 現行ローダー |
|---|---:|---|
| plain | 0 | 36三角形を受理 |
| pbr-factors | 0 | 受理するが三角形の色和はplainと同じ。金属度/粗さの表示はこのローダーが保持しない |
| skin | 0（警告1） | 骨2・スキン頂点72（UV/法線境界の分離後）、簡易姿勢差あり |
| skin-root | 0 | 骨2・スキン頂点72、簡易姿勢差0.183468m（非人体の任意骨角）。警告なし |
| axis-default / axis-canonical | 0/0 | 受理、向きの正しさは別検査 |
| morph（疎） | 0 | アクセサ範囲/構造検査で拒否 |
| morph-dense（密） | 0 | モーフ契約外として拒否 |
| texture | 0 | 画像/テクスチャ非対応 |
| clip | 0（警告1） | クリップ非対応 |
| alpha | 0 | 不透明三角形のみの条件で拒否 |
| combined | 0（警告1） | 画像/クリップ等の非対応条件で拒否 |

固定版のプレビュー上限：GLB 32MiB、ノード256、スキン8、各スキン関節64、頂点60000、三角形100000、ボーン影響1組4本、疎アクセサ・要求拡張・Draco・Meshopt・インスタンス・モーフ・画像・アニメーション・非不透明材質に制約。これは**現在の試験用制限**で、最終人体の品質/性能の採用上限ではない。描画では実頂点法線/UV/PBRの全情報を現行Partに保持せず、面方向に基づく色の簡易表示。motion_scaleは骨名で限定的に回転を合成する仮処理であり、ヒトリヴの自然な全身制御ではない。

## 2. 軸の実証
[glTF 2.0仕様](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html) は右手系、+Y上、+Z前、−X右を定義。 [Blender 4.3公式glTF出力](https://docs.blender.org/manual/en/4.3/addons/import_export/scene_gltf2.html) はスキン、モーフ、テクスチャ、アニメーション等を形式化するが、ゲームの制御や描画自体を保証しない。

LIVS設計座標（右+X、前+Y、上+Z）を今回のBlender既定出力に与えると、実ファイルの独立3マーカーは右(+0.2,0,0)、前(0,0,−0.3)、上(0,+0.4,0)になった。つまり既定の変換 (x,z,−y) はこの設計前方向を−Zへ送る。校正でBlender上のZ軸まわり180°に相当する正回転を1回加えたファイルは (-x,z,y) となり、右(−0.2,0,0)、前(0,0,+0.3)、上(0,+0.4,0)が一致した（3点の誤差<10^-6m）。鏡像・負スケールによる代用ではなく行列式+1の回転である。
- 固定版 win32.cpp が移動方向から atan2(dx,dz) でyawを計算し、renderer.cppがrawのglTF x,y,zを使用するため、向きの取扱いは実歩行の受け渡しに必要。ゲームの実機で逆向きに歩いたことを観測したわけではない。今回の補正方式は校正候補。実制作では変換をエクスポートまたはランタイムのどちらか一箇所に定義し、二重適用や過去資産の無差別変換を禁止する。
- M01/F01の原画・解剖ローカル軸・体節寸法・関節・髪根・衣服接触・メッシュ・モーフ/アニメーション・物理用座標を同じ変換に従わせる。実ゲームで左右・前向き・接地・ターン・アセットIDを照合。

## 3. 制作工程の具体的な分担・合格条件
[機能別12試験](production-tests.csv) は実制作側の必要証拠。既存の小型試験を保全し、本番の造形を縮退させて旧ローダーに合わせない。
- 造形/ボーン/リグ担当：採用原画・同一原本から静止と補正形状、個体別関節、名前とID、ウェイト/バインド、入力の座標・単位・変形比較、同じ原本で材質を外した確認。既存の人工骨名を本番の関節名/形状の唯一の方式としない。旧/外部完成モデルを流用しない。
- 材質/髪/布担当：Blenderのシェーダーノード・Geometry Nodesの制作原本を保持。表面とUV、色空間、法線、粗さ、透過/マスク等は必要なゲーム表現へ変換。髪の細い繊維・毛流れ、物理と切断/再成長/施術は材質と別状態として扱う。曲線/カード/ストランド等の方式は採用A原画と実機性能から選定し、半透明GLBが唯一の解ではない。
- 独自エンジン担当：疎/密モーフ、実際の頂点法線・UV/PBR/テクスチャ、必要な透過/マスク、スキンとアニメーションデータ、LOD・品質/性能・失敗時の明示を独立して実装検証。参照クリップ再生は変換校正の比較手段、ゲーム本番の自然なモーションは身体・目標・接触・技能から生成し、固定クリップだけで合格としない。
- 統合/ゲーム/QA担当：同じ実原本・版の灰色/材質比較と実際のWindowsゲームの画面・短い動画、接地/歩行/手/表情/髪/布、近遠LOD・保存/再開、フレーム時間とメモリ、拒否条件と回帰試験を保存。基準物体の生データと実描画を区別する。
- 全作業はCodex Cloudの独自エンジン制作へ渡す。GPU・Windows動作・合格人モデルの読み込みを未実施のまま合格としない。

## 4. 再現手順
固定コミットからsource/engine/src/asset.cpp とasset.hpp、source/engine/third_party/cgltf.hを取得（元ファイルをリポジトリ内で編集/再配布せず、パスを保って隔離した試験ディレクトリのみで使用）。source-check.jsonでSHA照合。Blender 4.3.2、g++14.2.0、Python 3、Node.js（Validator実行）。
```
blender -b --factory-startup --disable-autoexec --python-exit-code 1 --python build-fixtures.py
npm --cache /tmp/livs-npm-cache pack gltf-validator@2.0.0-dev.3.10 --ignore-scripts --pack-destination validator
tar -xzf validator/gltf-validator-2.0.0-dev.3.10.tgz -C validator
g++ -std=c++17 -O2 -Isource/engine/src loader-probe.cpp source/engine/src/asset.cpp -o loader-probe
node run-validator.cjs
blender -b fixtures/combined.blend --disable-autoexec --python-exit-code 1 --python reopen-check.py
python analyze.py
python draw.py
```
Validator/コンパイラ本体は公開リポジトリへ同梱しない。図版生成はPillowとNoto Sans CJK。新規実行のファイルハッシュは再取得し、元の校正データのSHAを偽って流用しない。実素材の本制作・ゲームの機能追加・公開リリースは別。
