# 透過順に依存しない毛先の候補試験

P2.30、[baf8202](https://github.com/mereep11001zzz-sketch/livs/tree/baf8202c2951908ec571d842e00033a72a60dcc6/game/p2) でローカルとレビュー枝が一致、未コミットなし。初期表示のBlendは三角面順序の反転で輝度差12を超える画素が平均30.639%あった。Cutoutは1.012%、Ditherは0.777%だった。[前回の測定](../evidence/locks30/optics.csv)と同じ毛束・照明・頭部・カメラを使う。

- P2-05・06。Godot 4.5 [Spatial shaderのRender modesとFragment built-ins](https://docs.godotengine.org/en/4.5/tutorials/shaders/shader_reference/spatial_shader.html) の alpha_to_coverage、ALPHA_ANTIALIASING_EDGE と ALPHA_TEXTURE_COORDINATE、[4.5.1実装](https://github.com/godotengine/godot/blob/4.5.1-stable/drivers/gles3/shaders/scene.glsl#L1767) のしきい値処理を参照。2026-12-20 JST。仕様の参照のみ、コードや図の移植・同梱なし。
- 事前の候補選定条件は3髪型×近遠で三角面の順を反転し、輝度差12超の対象画素が平均2%以下、角度変化に対する輝度の二階差分がCutoutより低く、毛色領域の不足率が平均5%以下。前版との比較では測定領域を変えず、和集合は従来の3方式で固定する。毛色画素が増えても不足を相殺しないよう、別に既存領域の欠落も測る。測定と目視の両方で確認。近遠の差が消えたことや髪の完成はこの数値だけで判定しない。
- 初回は4倍MSAA、アルファからサンプル被覆への変換、深度の事前描画を比較する。候補の比較は同一条件の既存3方式も同時に再計測。実行版での負荷は[事前予算](../PROTOCOL.md)を維持。

## 操作と選定

P2.30のデータをGodot 4.5.1 stableのCompatibilityで読み込み、短髪・長髪・カール、近遠、5方式、各16枚＋逆順2枚。3回とも矢印とI字の実描画を前後に確認。試作時の画面は P2.31-test。比較スロット3と4の仮表示は全試行で MSAA と Prepass に固定されているため、実際に適用した処理は下表と[再現用の差分](prepare.py)を参照。これらは開発時の描画。配布版の検査は別途記録。

| 試行・番号 | 処理 | 二階差分 | 描画順で輝度差12超 | 従来領域の欠落 |
|---|---|---:|---:|---:|
| [x](x.csv) 0 | Cutout | 6.434 | 1.012% | 3.924% |
| x 1 | Dither | 5.798 | 0.777% | 4.673% |
| x 2 | Blend | 1.913 | 30.640% | 3.610% |
| x 3 | alpha_to_coverage | 6.524 | 0.995% | 4.514% |
| x 4 | 深度を先に描画 | 1.913 | 30.638% | 3.610% |
| [y](y.csv) 3 | 深度、0.035〜0.48で不透明化 | 3.918 | 7.032% | 1.072% |
| y 4 | 深度、0〜0.25で不透明化 | 3.579 | 4.468% | 0.214% |
| [z](z.csv) 3 | 中心と縁を分け、中心は0.34以上 | 3.510 | 1.080% | 0.886% |
| z 4 | 中心と縁を分け、中心は0.25以上 | 3.416 | 1.013% | 0.498% |

[Godot 4.5.1 GLES3の深度しきい値](https://github.com/godotengine/godot/blob/4.5.1-stable/drivers/gles3/rasterizer_scene_gles3.cpp#L3095)も参照。P2-05の処理順の検討だけに使用。元のアルファ値のままでは深度を先に描いても改善しなかった。zの4をFringeとして実機へ。3に比べて少し太くなる。アルファ0.25以上の毛束を先に描き、0.015より上で0.25未満の縁だけを後から混ぜる。毛の見かけの量が増し、逆順の影響も完全には消えない。absent_pct は従来の和集合の中で見えなくなった割合。vs_union_missing_pct は従来との差を個数だけで計算した旧指標で、増加時に負になる。

### 候補を再現する

P2.30の履歴と[12点の変換結果](README.md)を用意し、game/p2から以下を実行。x、y、zで別の空き作業先を使う。STAGE は新規作成するフォルダー。画面操作は[前後のカーソル確認](README.md)が条件。

```powershell
python locks/prepare.py BAKE STAGE z
$env:LIVS_P2_CAPTURE=(New-Item -ItemType Directory RUN/capture).FullName
$env:LIVS_P2_SUITE="groom"
& $godot --path STAGE -s (Resolve-Path locks/preview.gd) --quit-after 900
python groom/optics.py RUN/capture RUN
```

## Windows P2.31の再試験

- 実機は Core i9-10850K、GeForce RTX 2070 SUPER 8 GiB、1152×648、Compatibility、[4×MSAA](https://docs.godotengine.org/en/4.5/classes/class_viewport.html#enum-viewport-msaa)、VSync無効。Dの試験専用フォルダーに [P2.30](../evidence/locks30/groom-result.json) から5ファイルを一式で更新。原本5点と変換ファイル12点、EXEとリンクは同一。PCKと画面IDは更新。[事前](../evidence/coverage31/before.png)・[事後](../evidence/coverage31/after.png)の矢印とI字の描画も照合。本人が操作したかは未検証。
- [前回の実行手順](README.md)でバージョンは P2.31、新規記録先は RUN31 に置換。画像と動画の対象ディレクトリは evidence/coverage31。再構成する場合は locks/collect.py、locks/replay.py、locks/audit.py の引数の末尾に `--coverage` を加える。提出内容の照合は `python locks/audit.py FFMPEG --coverage`、交差の再計算は `python locks/replay.py GODOT BAKE CHECK31 --coverage`。GodotとBlenderは前回と同版。試験中は一時プロファイルを使用。初期表示のFringeは保存番号3。0〜2の既存の方式を引き続き復元し、4以上の番号は拒否する。
- 頭頂・輪郭・毛先までの静止比較はCutoutを維持し、逆順対照を含む4方式を挟んでから、首振りを新しいFringeで撮る。[動画の姿勢](../evidence/coverage31/groom-run.jsonl)と[交差の記録](../evidence/coverage31/replay.csv)は前回と同じ対応。最初の区間の接触を除き、毛幹と下地の対外皮交差0。毛束同士の前後関係や見た目の自然さを保証する値ではない。
- [過程を含む検算](../evidence/coverage31/audit.log)。[測定ログ](../evidence/coverage31/bench-run.jsonl)と[条件別のメモリ](../evidence/coverage31/os.json)。各140区間、18条件。長髪のp95は1体でCutout 2.38、Dither 2.67、Blend 2.35、Fringe 2.91 ms。異体型4体ではCutout 7.12、Fringe 7.47 ms。カールのFringeは1体で近2.25、遠1.39、異体型4体7.27、画面外4体を加えて12.91 ms。変更試験は長髪のCutout。編集時間は1体の筋量23.05、体節再設定26.97 ms。最も遅いフレームは34.22 ms。いずれも今回の[事前予算](../PROTOCOL.md)内。試行間ばらつきがあるため細かい速度の順位は確定しない。
### 描画順と初期表示

| [実行版での6条件平均](../evidence/coverage31/optics.csv) | 輝度の二階差分 | 従来領域の欠落 | 逆順で輝度差12超 |
|---|---:|---:|---:|
| Cutout | 6.434 | 3.924% | 1.012% |
| Dither | 5.798 | 4.673% | 0.777% |
| Blend | 1.913 | 3.610% | 30.640% |
| Fringe | 3.416 | 0.498% | 1.013% |

| カール近景 | 通常順 | 逆順 |
|---|---|---|
| Blend | ![通常](../evidence/coverage31/frames/1333.png) | ![逆順](../evidence/coverage31/frames/1342.png) |
| Fringe | ![通常](../evidence/coverage31/frames/1351.png) | ![逆順](../evidence/coverage31/frames/1360.png) |

新規試験の初期値はFringe。Blendは視点の動きによる輝度変化が最も小さいが、三角面の順序で前髪やつむじの位置が違って見える。Fringeでは逆順でも前髪の流れを維持できる一方、毛先が太く、角度変化で輝度も動く。特に軽量版ではカールの折れと隙間が目立つ。事前の選定条件を通過したのは描画法の候補。髪の写実感、軽量化後の外観は引き続き未達。
