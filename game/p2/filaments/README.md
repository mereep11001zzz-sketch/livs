# P2.43 毛流れと透過の検証

起点はレビュー枝の `9400f96976425509c07c47d796f7eceaed6e0129`。P2.42 の成人頭部、表情、身体、照明を維持。短髪・長髪・カールの成人男女別ガイドを Blender 4.4.0 で作り直し、ゲーム用には各17点と遠景用の根を出力する。顔・頭頂の二人表示では長髪が隣の輪郭と混ざるため、方位ごとの余白を増やした。髪型、性別、LOD では画角を変えない。

## 先に固定する検査

- FL-1。顔 F6 または頭頂 O で 8 を押すと、鏡面反射だけを切替。設定保存からは除外。通常・軽量の各髪型で同じカメラ、光、形状を照合し、両頭の暖色域で明度変化を見る。つやの自然さは画像で別判定。
- FL-2。通常720本、軽量416本。短・長・巻の順に通常16・24・36区間、軽量12・16・28区間。軽量化で各髪型の帯の三角形を半分以下にし、正面と毛先を比較する。背景・肌を除く暖色マスクの一致度は輪郭差の手掛かり。眉や影を含むので生え際の合格には使わない。
- FL-3。P2.31 と同じ4方式、各16フレーム、描画順反転も比較。6条件平均で Fringe の逆順明度差12超が2%以下、欠落5%以下、明度二階差が Cutout 未満を候補条件とする。動作の72フレームは最終頭部姿勢を記録し、同一入力の再構成で根の距離1 mm以下、固定区間以外の交差と裏地の交差0を確認する。固定区間の交差数は別記。
- FL-4。従来の1152×648、18条件、各140標本。中央値16.67 ms、p95 25 ms、最大50 ms、RAM 1536 MiB、GPU 1024 MiBを上限とし、変更フレームも別記する。

## 失敗と変更

長髪の胸前で小頭条件の試作 c は4例、カールの耳まわりで試作 d は基本・胸変更各24例に交差。頭皮から耳の外へ抜ける曲線と、胸前・首の後ろへ降りる軌跡を修正した。光沢方向の試作では縦に垂らした束の縦成分が画面でほぼ消えたため、帯の前後点差から得た方向を RGB float の CUSTOM0 に格納しビュー空間へ変換。頭部回転には追従するが、垂れた先の揺れによる接線の変形までは再計算していない。暖色の強い光沢を抑え、束の外周・根の暗さと細線を角度や画面微分で調整した。方向は編集原本から作ったガイドによる近似。

## 参照台帳

|試験|出典と箇所|判断と利用区分|
|---|---|---|
|FL-1|Godot 4.5 [Mesh・ARRAY_CUSTOM_RGB_FLOAT](https://docs.godotengine.org/en/4.5/classes/class_mesh.html), [ArrayMesh・add_surface_from_arrays](https://docs.godotengine.org/en/4.5/classes/class_arraymesh.html), [空間シェーダー・Vertex built-ins](https://docs.godotengine.org/en/4.5/tutorials/shaders/shader_reference/spatial_shader.html)|自作ガイド方向を CUSTOM0.xyz で読む。公式文書 CC BY 3.0、参照のみ。|
|FL-1〜3|Epic [Photorealistic Character 4.27](https://dev.epicgames.com/documentation/en-us/unreal-engine/photorealistic-character?application_version=4.27) の Hair Shader、Edge Masking、Root / Depth / ID|視線に対する帯の向き、根・深さ・束別の変化を独自計算。Epic 著作物、閲覧参照のみ。サンプル・画像・コードの同梱なし。|
|FL-2〜4|[既存の髪の台帳](../locks/README.md) と [透過の比較](../locks/coverage.md)|頭皮固定、原本分離、比較条件を継承。ガイドとテクスチャは本プロジェクト内で生成。|
