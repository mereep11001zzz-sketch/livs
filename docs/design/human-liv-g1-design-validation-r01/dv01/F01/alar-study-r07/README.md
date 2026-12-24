# F01 第7稿　鼻翼から頬への折り返し

鼻孔の暗部、その外側で面が最も急になる場所、さらに頬へ戻る場所を分けて比較した。第5稿と第6稿の手読みは両側で大きく違ったが、[別検査](../../qa/review-ala-r06.md)で対応する面に動きがなかった。したがって外端の読取位置そのものを変位量に使わず、鼻孔を保って面の向きが変わる区間を短くした。

| 同じカメラでの原本・試作 | 第6稿 | A | B | C | D |
|---|---|---|---|---|---|
| 保存材質・正面 | [基準](base/s-alar.png) | [A](A/s-alar.png) | [B](B/s-alar.png) | [C](C/s-alar.png) | [D](D/s-alar.png) |
| 単一材・反転光・斜め下 | [基準](base/cm-oblique.png) | [A](A/cm-oblique.png) | [B](B/cm-oblique.png) | [C](C/cm-oblique.png) | [D](D/cm-oblique.png) |

A、B は外側が縦に切れ込み、特に B は下から戻りの線が暗く見える。C は下の丸みを確保したが上の弧が長く残った。D は接線を高さごとに変え、鼻孔寄りで溝を弱めた。下側が斜めの陰に重なるため、画面右側にはまだ複数の読みが成り立つ。

| 観察 | 第6稿 | 試作 D |
|---|---|---|
| 原画角 | [顔](../r06/renders/1-art_head.png) | [顔](D/s-art_head.png) |
| 単一材・反転光で見る付け根 | [鼻翼](base/cm-alar.png) | [鼻翼](D/cm-alar.png) |
| 単一材・反転光で見る正面 | [正面](base/cm-front.png) | [正面](D/cm-front.png) |
| 右前方 | [35°](base/s-high.png) | [35°](D/s-high.png) |
| 右真横 | [側面](base/s-side.png) | [側面](D/s-side.png) |

![明度、奥行き、傾き、曲率](reportFinal/sections.png)

[実断面の標本](reportFinal/columns.csv)・[傾斜の目印](reportFinal/marks.csv)・[試作別の幅](widths.csv)を保存した。V = 209 の最急部から外へ傾きが 30° に戻るまでの原画座標は、画面左で 4.96 → 2.58 px、右で 4.78 → 2.76 px。これより外の緩い部分は U = 147.4 / 201.5 にある。原画の色、線、光の違いと混同しない。画面上の明度は形を検討する参考に使った。

局所試作は第6稿の立位をメモリ上で変更した。[D の変位](D/delta.npz)と[制作側の記録](../alar-layer.npz)は同じ配列。D と[第7稿の原画角](../r07/renders/1-art_head.png)は RGBA 全 1,000,000 画素が一致した。PNG のメタデータや .blend ファイル全体の一致を求める検査とは分けている。[両姿勢の実形](../../qa/layers/F01-r06-r07.csv)で変化した頂点は各 3,655、他の 801,484 頂点と全ての Z 成分は不変。体表全体、両眼、下着との関係は[保存後の独立検査](../r07/audit.json)を参照。

## 再現

第6稿の[固定資料](https://github.com/mereep11001zzz-sketch/livs/tree/66f6897a853653b11ad1edb7cad0d82e3e2ebd42/docs/design/human-liv-g1-design-validation-r01/dv01)の F01 ディレクトリを F06 とする。相対位置を維持し、同版の shared と docs/design 配下の原画・原寸切出しも用意する。F06 直下の build.sh に新たな出力先を渡して得た surface.npz が N6。もし第5稿の surface.npz もある場合、N5 は過去の 26,290 頂点の不変確認にだけ使う。全て絶対パス。指定する出力先は未使用とする。

```sh
bash replay.sh "$F06" "$N6" "$OUT" "$N5"
REUSE_CAPTURES=1 bash replay.sh "$F06" "$N6" "$OTHER" "$N5"
```

1 行目は Blender 4.3.2 の CPU で[固定視点](views.json)の試作を再描画する。2 行目は保存画像を再利用して制御面と断面を計算する。第5稿との比較を省くときは最後の引数を取り除く。再検査では両版の別起動生成分と保存画像を使った。D の変位、幅、最終図・2 表、[入力と検査の記録](validation.json)の計 6 ファイルがバイト単位で一致した。試作の生の奥行き配列は再実行時に出力する。実制作の再現は [F01 の手順](../README.md)に従う。

原画角は 48 サンプル。正面鼻翼と斜め下、反転光正面、35° は 14、反転光の鼻翼と真横は 18 サンプル。短い影を読む際はこの違いにも注意する。試作比較の A〜D は別々の全身モデルを作った回数には含めない。
