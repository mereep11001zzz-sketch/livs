# P2-05・06　頭髪の毛流れと反射

開始時はレビュー枝と作業ツリーが [4168e24](https://github.com/mereep11001zzz-sketch/livs/tree/4168e24c96fc1afe3e84ff3bd3d374a31720fb54/game/p2) で一致し作業差分なし。前版の[短髪](../evidence/shoulder29/hair-1.jpg)・[長髪](../evidence/shoulder29/hair-2.jpg)・[カール](../evidence/shoulder29/hair-3.jpg)には、額に並ぶ硬い先端、頭頂の放射状の交差、カールの先が孤立する問題が残る。肩の拡大では上腕の角度が顔と重なった。

## 先に決めた比較

- 編集用の曲線とゲーム用の帯を分け、成人の外皮や骨・顔は変えず、3髪型を同じ頭部に着脱する。正面・斜め・横・後ろ・頭頂と首振り。毛流れを変える前後で構図と光を合わせる。頭頂の分け方と毛先の輪郭、反射の位置、耳の周りを観察。頭部を覆う下地と毛の帯を別々に測る。
- [従来の検査条件](../groom/README.md)を継続。近遠と3透過方式の比較では被覆の欠け、近接角度の連続3枚の輝度の二階差分、描画順の反転前後の差を比較。毛根中心と皮膚の距離1 mm以内を目標にし、根元の固定区間と毛幹の交差を別記。頭蓋・耳・胸郭の変更、瞬きと顎の運動、停止後の揺れも確認。視覚上の自然さ、測定値、実機予算を別々に扱う。
- Sの角度表示を右の操作欄に移し、顔領域に表示されないことを実画面で確認。

## 追加資料

2026-12-20 JST、real-time hair rendering shifted highlights、clump curl guide curves で検索。[Scheuermann、SIGGRAPH 2004、Practical Real-Time Hair Rendering and Shading](https://history.siggraph.org/wp-content/uploads/2022/12/2004-Talks-Scheuermann_Practical-Real-Time-Hair-Rendering-and-Shading.pdf) 1ページの Specular lighting 節で、毛の接線と光源から位置と色の異なる二つの反射を考える方法を確認。[Godot 4.5 spatial shader](https://docs.godotengine.org/en/4.5/tutorials/shaders/shader_reference/spatial_shader.html) の light と接線・法線の仕様を参照。旧版の[原著と権利の記録](../groom/README.md)を併用。記述の参照のみ。図・動画・論文の実装を同梱しない。Blender 4.5のClumpとCurlのノード文書は今回の直接取得では開けず、確認済みに含めない。
