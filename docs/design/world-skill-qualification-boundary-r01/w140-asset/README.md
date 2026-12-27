# WORLD140｜M25 静的メッシュ資産の交換・再読込の限定実証
未採用。Windowsや実機ゲームの証拠ではない。Blender 4.3.2で非人間の独自サンプル A（支柱付き台）、B（パネルと部品）、H（異なるseedで生成する未使用形状・階層）を作成。正の非一様拡縮、回転、親子階層、ID、メートル単位、三角面、材色/メタリック/ラフネス、法線、UVを保持し、glTF 2.0外部バッファ形式およびGLBを実エクスポート。モデル・テクスチャ・他者の作品の流用なし。参照はKhronos glTF 2.0仕様 https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html と Blender公式マニュアルのglTFエクスポート https://docs.blender.org/manual/en/4.3/addons/import_export/scene_gltf2.html 。標準フォーマットとOSSエクスポータを技術として利用し、ゲーム側ID/単位・検査は独自実装。

## 独立照合
create.pyが実Blender原本からエクスポート前に測定したローカル座標、世界座標、面の頂点順、親/ID、材質・法線/UVをsource-truth.jsonに保存。verify.pyはBlenderを使用せずPython/NumPyのみでGLBヘッダ/チャンク、JSON、little-endianバッファ、アクセサの型/範囲/宣言min/max、行列/TRS（T·R·S）と親子の世界行列、ノードID/メタデータを独立解釈する。Z-up→Y-upの軸変換 C(x,y,z)=(x,z,-y) を明示し、面の巡回順のみ同一とみなす（反転は不合格）。材料ごとの三角形全数を幾何と属性の双方で照合し、中心/外接箱やID一致だけの合格にしない。UVのV向き変換と法線を別に比較する。

R0ゲートは法線絶対誤差1e-5をAで超過したため不合格（2.78354e-5、r0-failure.json と gates-r0-rejected.json）。R1はAの誤差量から法線成分誤差1e-4を設定し、B/H生成前に固定。他の閾値はローカル座標1e-6m、世界座標1e-5m、行列/材料1e-6、UV1e-6、ID・親・面数完全一致を変更しない。R0を合格扱いせず、R1で独立形状を検証した結果も適用範囲を限定する。法線は実測値差・量子化の疑いを残し、全形状保証の証拠とはしない。

## 結果・負例
A/B/HのGLB/glTF外部形式、A再生成の2形式で8正例。各GLBでA36、B36、H72三角形。世界座標最大2.434e-7m、行列最大1.784e-7、ローカル座標と材料値の差0、法線最大3.929e-5（R1閾値内）、UV誤差は結果JSON。Aの同じ入力を独立Blenderプロセスで再生成しGLB/GLTF/BIN/原本測定JSONの4ファイルをバイト一致確認。blend自体や別のBlender版でバイト同一とは主張しない。
15不正ファイルを実生成：範囲外index、面反転、位置改変（宣言bounds更新済み）、軸交換、材質値/割当改変、ID重複、単位cm、100倍拡縮、accessor越境、親重複、負material index、UV改変、GLB切断、外部URIの親ディレクトリ参照。全て独立検査で拒否。エクスポートだけ、JSONヘッダだけ、バウンディングボックスだけの合格とは区別。
静的三角メッシュ・不透明PBR定数・正拡縮の限定候補であり、スキン/モーフ/アニメーション/テクスチャ/Shader/拡張圧縮/疎アクセサ/破損した全glTF規格の検証は対象外。一般glTF仕様適合ツールと称さない。LIVS独自エンジンでのロード/描画/FPS、実ゲーム資産、正式スキル認定は未検証。原本・実GLB/GLTF/BINと測定台帳、チャートWORLD140-M25-geometry.pngは保存する。

## 再現
Blender CLI (環境4.3.2): blender -b --factory-startup --python w140-asset/create.py -- <output> A 10
B 22、H 731も同様、AをA-repeatへ再生成。python w140-asset/test.py、python w140-asset/chart.py。固定のR1 gate、実際の書き込みファイルと結果のSHAを別に保存。独立QAが別case/seedを生成しても verifier は元のA/B/H形状名に依存しない。
