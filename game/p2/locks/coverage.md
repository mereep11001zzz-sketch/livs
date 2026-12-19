# 透過順に依存しない毛先の候補試験

P2.30、[baf8202](https://github.com/mereep11001zzz-sketch/livs/tree/baf8202c2951908ec571d842e00033a72a60dcc6/game/p2) でローカルとレビュー枝が一致、未コミットなし。初期表示のBlendは三角面順序の反転で輝度差12を超える画素が平均30.639%あった。Cutoutは1.012%、Ditherは0.777%だった。[前回の測定](../evidence/locks30/optics.csv)と同じ毛束・照明・頭部・カメラを使う。

- P2-05・06。Godot 4.5 [Spatial shaderのRender modesとFragment built-ins](https://docs.godotengine.org/en/4.5/tutorials/shaders/shader_reference/spatial_shader.html) の alpha_to_coverage、ALPHA_ANTIALIASING_EDGE と ALPHA_TEXTURE_COORDINATE、[4.5.1実装](https://github.com/godotengine/godot/blob/4.5.1-stable/drivers/gles3/shaders/scene.glsl#L1767) のしきい値処理を参照。2026-12-20 JST。仕様の参照のみ、コードや図の移植・同梱なし。
- 事前の候補選定条件は3髪型×近遠で三角面の順を反転し、輝度差12超の対象画素が平均2%以下、角度変化に対する輝度の二階差分がCutoutより低く、毛色領域の不足率が平均5%以下。前版との比較では測定領域を変えず、和集合は従来の3方式で固定する。毛色画素が増えても不足を相殺しないよう、別に既存領域の欠落も測る。測定と目視の両方で確認。近遠の差が消えたことや髪の完成はこの数値だけで判定しない。
- 初回は4倍MSAA、アルファからサンプル被覆への変換、深度の事前描画を比較する。候補の比較は同一条件の既存3方式も同時に再計測。実行版での負荷は[事前予算](../PROTOCOL.md)を維持。
