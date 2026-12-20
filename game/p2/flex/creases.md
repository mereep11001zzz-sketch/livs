# P2.40　膝の鋭い折れと拡大表示の端

[P2.39の保存点](https://github.com/mereep11001zzz-sketch/livs/tree/12c6df6682cbf8efeef6c947b68b49cd7959f3af/game/p2)とレビュー用のリモート、手元のHEADが一致。未コミットなし。基準は[前版の95 mm域](README.md)。確認済みの623画面のうち延べ614膝に隣接面の法線角90度超があり、全件がMだった。最大は378画面の左膝で122.1183度。P2-01、02、03、06とH02、H04、H09を対象とする。

## 参照・適用・権利

- [Müllerほか、Position Based Dynamics、Eurographics 2006](https://matthias-research.github.io/pages/publications/posBasedDyn.pdf) の図4、4.1節に対応するPDF第6頁の本文と数式。隣接した三角面が成す角度と辺長の変化を別々に制約する。今回の計算は余弦と上限を使った形状調整で、実時間の布のシミュレーションや生体組織のモデルではない。
- [Bridson・Marino・Fedkiw、Simulation of Clothing with Folds and Wrinkles、2003](https://www.cs.ubc.ca/~rbridson/docs/cloth2003.pdf) の図1と共通辺のまわりの変形についてのPDF第4頁の説明。辺の両側の三角面、法線、面積から4頂点に補正を配る。図と数式はPDFのテキスト抽出で確認。両文献とも形状計算を考えるための参照のみ。論文・図・実装や素材を同梱しない。
- [Godot 4.5 spatial shader](https://docs.godotengine.org/en/4.5/tutorials/shaders/shader_reference/spatial_shader.html) の Vertex built-ins、VERTEXのモデル座標を使用。動作中の関節支点と頂点の座標系を揃え、拡大表示の境界を切る。公式リファレンスの参照のみ。

## 制作中の比較

[生成処理](../src/flexion.py)でMと専用前腕MXの中間・終端のシェイプをそれぞれ最終姿勢で修正し、逆変換して保存。静止形状や骨の数、ゲーム中の補正の数は維持した。F・FXは既存の入力結果を保持。膝裏だけの予備試験では軽量版の外側に約98度の折れが残った。外側も対象に含め、膝蓋骨正面と遠位への影響は減衰させた。

旧版と同じ操作、体型、速度、関節角で、90度を超える隣接面をなくす。[伸縮の基準](README.md)と[骨・腱の検査](../knee/README.md)も維持する。90度は造形上の折れを見つける目安。生体の正常範囲を表さない。追加の[ヘッドレス検査](folds.py)は同じ頂点を追跡するため、体型編集前の安静形状で支点から95 mm、140 mm以内に重心がある面を抽出。実行版の面積と角度は編集後の安静時に選んだ面を使う。

[拡大画面](../app/actor.gd)では皮膚と骨・腱に同じ平面を使う。最終姿勢の膝から股関節と足関節へそれぞれ140 mmの位置で軸に垂直に切る。旧版の静止時の高さによる切り口では、深い曲げや軽量化で端が斜めに突き出た。[画面検査](cuts.py)は横から見た皮膚の433画面で、各端の中央40 mmを横切る41本の測線を投影し、実画像の境界と照合する。視線方向の傾きによるずれを分けるため、中心線からの偏りと端ごとの中央値からのばらつきを併記する。

開発版の予備検査では隣接面の法線角が最大62.875度未満、辺長比は0.709〜1.463。体型変更1,496膝で140 mm域の最大71.63度未満。

## Win64と再取得

[検証ソース](https://github.com/mereep11001zzz-sketch/livs/tree/8e00c4dc6efce5761ebc311b17d10024249b652e/game/p2)からBlender 4.4.0、Godot 4.5.1 stableと同版テンプレートで出力した[固定成果物](https://github.com/mereep11001zzz-sketch/livs/tree/d0c20636e432ed60f245fef4a83e72f7a500da8e/game/p2)。実行版は試験専用の D ドライブで旧版から一式を差し替えた。[開始前](../evidence/crease40/before.png)・[終了後](../evidence/crease40/after.png)で矢印と文字選択カーソルの実描画が一致。[同じショートカット](../evidence/crease40/full-result.json)で起動した6プロセスの実行先、EXE・PCK、画面の版と終了を確認。[自動試験・負荷18条件](../evidence/crease40/audit.log)で予算超過なし。本人の試遊は未検証。

| 検査 | 結果 |
|---|---|
| [左右の膝の実機記録](../evidence/crease40/area.csv) | 623画面で延べ2,492膝。最大角122.1183度から62.8741度。90度超は614膝から0膝。[辺長](../evidence/crease40/strain.csv)は安静時の0.7091〜1.4624倍。下位5％点の最小0.8155、上位5％点の最大1.2639 |
| [骨と腱](../evidence/crease40/live.csv) | 対象と外皮との交差0。膝蓋骨の頂点から外皮まで最小3.81868 mm、付着誤差は最大0.22603 mm。面間の最小距離や自然な形状の保証には使わない。[足の回帰](../evidence/crease40/foot.csv)も実施 |
| 140 mmまで広げた検査 | [基本664膝](../evidence/crease40/pose-folds.csv)で最大64.70度、[境界1,496膝](../evidence/crease40/edge-folds.csv)で71.63度、[固定後480膝](../evidence/crease40/extra-folds.csv)で69.78度、[複合1,536膝](../evidence/crease40/combined-folds.csv)で62.64度。ヘッドレスの別試験 |
| 画面端のばらつき | 各切り口の41点で求めた中央値からの最大偏差を、1,732か所で比較。測定漏れなし。[前版](../evidence/crease40/prior-cuts.csv)から[新版](../evidence/crease40/cuts.csv)へ、中央値は3→1 px、最大5→3 px。[MP4からの再測定](video_cuts.py)では中央値3→1 px、最大5→4 px。圧縮後の画素に差がある |

### 再現手順

[試験先の分離・ビルドと再取り込み](../knee/README.md)に従い、版を P2.40 にする。リポジトリ直下で `python game/p2/build.py --godot $godot --out $out`。画面操作の前後にはカーソルの実描画を確認し、異常または未確認なら開始しない。補助ポインターを停止しない。試験用リンクと保存先に限定する。

元のJPEG全連番は試験先でのみ使用。新旧で同一の操作とフレーム番号にそろえ、新版の切断面を双方に投影した。$run は新版、$old は前版の試験先。

```powershell
python game/p2/flex/cuts.py "$run/body/knee/run.jsonl" "$run/body/knee" cuts.csv
python game/p2/flex/cuts.py "$run/body/knee/run.jsonl" "$old/body/knee" prior-cuts.csv
```

[再取得ログ](../evidence/crease40/retrieval.log)と[ハッシュ一覧](../evidence/crease40/media.sha256)。固定ソースの5原本から生成し直した12ファイルを $bake に置き、実行版の記録と照合。以下の再検査はWindowsの画面操作不要。動画の試験では同じブランチのP2.39とP2.40の両方の knee.mp4 を使用する。

```powershell
python game/p2/knee/audit.py $ff --crease
python game/p2/knee/check.py $bake --godot $godot --jobs 4 --gait --crease
python game/p2/flex/video_cuts.py $ff
```

次の課題は[親指の屈曲](../thumb/README.md)。膝の試験は対象姿勢での鋭い折れに限定し、全身の組織や皮膚の自然さ、体型の全組合せを合格としない。
