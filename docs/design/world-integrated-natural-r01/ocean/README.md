# WORLD109｜新地形・海岸の表層海流＋水温候補の再計算

固定入力 `8b298edab8733e044cf81ce68df84f2ab5e67f0c`（W108）を基に、W51標高へW71ミナシロ補正、W107 C地形・海岸、今回同時設計の局所L標高補正936セルを順に適用。陸地1,664,541セル・海域2,830,193セルは変更しない。WORLD53の元スクリプトで同一の四季風計算部を実行し、WORLD54の元スクリプトで同じ表層循環・海流水温診断を全世界で再計算した。実測海流・実水温・航行可能性の証明ではない。

|比較|旧W54（W51）|C中間|L優先候補|
|---|---:|---:|---:|
|全水面・深さ20m以上・緯度83°未満の粗セル|110,748|109,416|109,416|
|解像対象の海面割合（ネイティブセル換算）|96.74278%|96.65065%|96.65065%|
|能動頂点数|106,912|105,536|105,536|
|保存則 max flux divergence|5.55e-17|5.55e-17|5.55e-17|
|陸側排除面への流束|0|0|0|
|移流による熱収支残差最大|4.66e-10|6.98e-10|4.66e-10|

旧W54の保存済み風・結果のハッシュ2件、解像セル数・極値・残差等の7項目（計9）を完全一致再現した。同一モデルの比較なので、旧版の未検証部分もそのまま引き継ぐ。

## 変化の意味
旧版で解像した粗セルのうち1,332セルが新候補では解像対象外、新たに解像したセル0。共通海域の海流由来の熱変化（海流あり−なしの差の、新旧差）は季節別RMS約0.003〜0.013℃、最大約0.79℃。変更海岸付近など局所影響の候補を確認した。図はW51旧版とL優先候補を比較する。

C→Lで水面・能動頂点マスクは完全一致するが、地形由来の風ハッシュ・海流ハッシュ・熱調整ハッシュは変わる。C→Lの最大水温影響差4.52e-7℃、陸への気温調整差2.48e-7℃。小さい差でも同一配列ではないため、Lの調整配列を必ず次の気候計算で使う。

## 保存・引継ぎ
- `old-review.json`：元モデル再実行。 `new-review.json`：C中間。 `L-review.json`：今回の優先L候補。各9検査合格。
- `old-C-comparison.json` と `old-new-comparison.json`：旧版完全再現の9検査＋比較差指標。後者がL比較。
- `C-L-comparison.json`：L地形原本とのハッシュ一致、CとLの海マスク及び配列の差。
- `wet-mask.npz`：完全水面・頂点・陸海比率（L）。
- 四季別 `ocean-season-{0,1,2,3}.npz.part000/001` はLの確定比較データ。調整値 `ocean_air_adjustment`, `land_air_adjustment` は**元計算float64の丸めなし**。表層流束 `fx`, `fy` と `sst`, `sst_control`, `sst_delta` は図示・診断用float32（量子化後の最大閉合残差2.98e-8、丸め前の保存則はL-review参照）。元計算の水温変化・閉合の復元は再計算スクリプトを使う。
- `season-chunk-manifest.json` に元4ファイル・各8分割blobのSHA256と配列形状・型・配列ハッシュを記録。3,600,000 byte以下の8分割にし、別作業フォルダへの組立・元NPZのバイト一致を確認。
- `materialize-seasons.py --data <このフォルダ> --dest <別フォルダ>` で検証・復元後、season0〜3の調整値を順にnp.stackすれば四季入力。L-reviewの全四季連結配列ハッシュと照合可能。Cと旧版の巨大配列は再計算で取得し重複保存しない。
- `source-manifest.json` の9入力の固定SHAと参照先を使用。今回のLパッチだけは同じWORLD109成果物内のterrain/L-from-C-height-patch.npzを使用。

## 再計算
入力basenameをsource-manifestの固定コミット（docs/design配下）及びLパッチから回収。環境Python 3＋NumPy/SciPy。次の順序を独立作業フォルダで実行。
1. `python build-ocean-comparison.py --source <input> --out <output> --work <work> --mode both`（Cと旧標高）
2. `python compare-and-draw.py --source <input> --out <output> --work <work> --new-tag new`（C比較を必要なら別名に保存）
3. `python build-ocean-comparison.py --source <input> --out <output> --work <work> --mode L`（L優先比較・出力を置換）
4. `python compare-and-draw.py --source <input> --out <output> --work <work> --new-tag L`（L比較）
5. `python materialize-seasons.py --split --data <output> --dest <output>`。分割を検証復元してから元NPZを別作業フォルダに保存する。

## 限界
沿岸・混合セル、狭い海峡、極域、潮汐、深層循環、流速m/s、現実時間単位、海底・港湾の可航水深、海氷の相互作用を証明しない。海域未解像分にも近隣熱影響の診断値を設定しているため、海峡を通る実流や熱輸送と混同しない。大気の降水・水分収支・河川・湖・土壌・生態再評価はこの調整値を別計算に渡し、それぞれ検証する。正式採用・ゲーム実装未実施。
