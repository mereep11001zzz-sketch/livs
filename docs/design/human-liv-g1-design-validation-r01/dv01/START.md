# DV01 受入記録

2026-12-24 JST。LIVS Cloud の選択済みコンテナと実行環境 ID の一致、Persistent の継続を確認した。親工程を含め同一 Cloud 内で作業し、成人男性・成人女性の造形と独立検査は各々 GPT-6.3 Astra / Persistent で分担した。

## 起点と実物

- 参照枝 `codex/livs-native-engine` の開始時先頭と指定起点はいずれも `a75259de77c13d53f226f7858a8a1692f8fa199f`。作業枝は `work/livs-g1-design-validation-r01`。既存のローカル枝 `work` を保持し、同一コンテナの独立した作業ディレクトリから開始した。
- [採用原画](../../human-liv-adult-reference-r02/original-concept.png) を開いた。1024 × 1536 px、1,864,698 bytes、Git blob `c9d777bff939f41ff35353ca043510a573b4aaa0`。上半分の着衣立位と下半分の顔で画角と拡大率を分ける。顔の原寸切り出しを全画素で突合した。男性は左上 (185,1000) から 285 × 350、女性は (515,1030) から 340 × 340。顔観測は男性37点・女性33点、遮蔽または未観測は4点・8点。
- [入力のハッシュと検査結果](inputs.json) に起点と一致した26ファイルを記録した。体験115件、SA18項目、GI10部位、V18図版を確認した。旧仮骨や外接範囲の資料は不足と検査方法を確認するための参照に限定した。新しい設計値は [取り決め](CONTRACT.md) に従う。

## 実行経路

|実動作|結果と限界|
|---|---|
|Blender MCP の stdio 起動、初期化、一覧、関節用試験体の変形と GLB|[実行記録](probe/stdio.log.txt)。試験体60頂点。重み総和確認、最大変位0.248563 m。人体の造形には使わない。|
|既存 MCP の Geometry Nodes 試験|[結果](probe/fence.json)。基準、複製、高さのみ、個数のみ、間隔のみの5件。編集状態保存と各 GLB を検査。専用の柵のレシピであり人体のノード評価と分ける。|
|Blender 4.3.2 ヘッドレス|Cycles CPU で [128 px 試写](probe/test.png) を読み直した。Cycles が列挙した実行デバイスは CPU のみ。GPUは未試験。|
|人体の編集・検査|既存 MCP の試験形状に人体生成機能はない。許可された Cloud 内の Blender CLI と bpy で独立造形と検証を行う。MCP サーバーは変更しない。|

Blender 内 Python 3.13.5、NumPy 2.2.4、SciPy 1.15.3。外部処理は Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Pillow 13.0.0。自作の連続スカラー場から等値面を得るため作業先だけに scikit-image 0.25.2 と lazy_loader 0.4 を追加し、marching_cubes の読込を確認した。技術参照は [同版の関数仕様](https://scikit-image.org/docs/0.25.x/api/skimage.measure.html#skimage.measure.marching_cubes)。モデル入力や環境設定を追加する操作はない。

## 再確認

起点が読めるチェックアウトのルートで実行。出力先に旧原本は不要。

```sh
python3 -B docs/design/human-liv-g1-design-validation-r01/dv01/shared/check_inputs.py
env -u LIVS_GODOT python3 -B tools/cloud/mcp/test_stdio.py
python3 -B tools/cloud/mcp/test_geometry_nodes.py
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 --python-expr 'import bpy as b; s=b.context.scene; s.render.engine="CYCLES"; s.cycles.device="CPU"; s.cycles.samples=3; s.cycles.use_denoising=False; s.render.resolution_x=s.render.resolution_y=128; s.render.resolution_percentage=100; s.render.filepath="//test.png"; b.ops.render.render(write_still=True)'
```

この時点の確認範囲は入力と実行経路まで。原本の造形判定、技術判定、採用判断は別に記録する。
