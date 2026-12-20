# P2.54b　上腕筋の変形を肘まで追う

開始は [P2.53h の保存点](https://github.com/mereep11001zzz-sketch/livs/tree/1ad03864bbd4c369efb9c51a310b170986ad6baa/game/p2)。左上腕筋の収縮で一部の区間が伸び、その先が強く縮む。骨格の支点、スキンウェイト、安静時の形状と最終列の位置を保ち、[原本の収縮キー](../src/loadpath.py)を作り直した。二頭筋の長頭・短頭のキーは維持。皮膚と支持層は内側から再計算する。

## BF6 資料と試験

|参照元・版・箇所|利用区分・権利|判断・試験|
|---|---|---|
|[Pratscher, Coleman, Laszlo, Singh, 2005](https://www.dgp.toronto.edu/~patrick/papers/anatomySca2005/anatomySca2005.pdf) §3.2 図3、4d、5|© The Eurographics Association 2005。参照のみ。図・データ・実装の同梱なし|体積を保つ筋腹と固定長の腱を区別するモデルを参考に、閉曲面の体積、各断面間の距離、末端2区間の合計を別々に測定。生体の合格閾値には使わない。|
|[Leonello ほか 2007](https://pubmed.ncbi.nlm.nih.gov/17545433/) 抄録 Results、[既存台帳](README.md)|参照のみ。図や標本を同梱しない|尺骨側の終端を維持。現状は左上腕筋の単一の代理形状。浅頭・深頭の別々の停止面を再現できていない。|

Gで手を伸ばし、4で断面を表示する。グラフは現在の個体の安静形状に対する断面重心間の変化率。左が肩側で右が尺骨側。下向きの緑が短縮、上向きの橙が伸長。Mで収縮補正を切り替え、Kで運ぶ。断面図とグラフの計算はこの比較画面に限る。生体の筋線維の測定値ではない。

試作aでは肘側の経路と厚みを同時に調整し、[全経路](trials/arm-54a.csv)で上腕骨に6標本、二頭筋に663標本の交差。[100姿勢](trials/control-54a.csv)でもFの12件が失敗。bではMの12〜13列を上腕骨と短頭の間に通し、Fの体積補償は前側から近位の幅方向に変更。[100姿勢の再試験](trials/control-54b.csv)で対象の交差ゼロ。準備段階のbは頂点変位だけを差し替えて検査した。提出する版は全データを再生成して再試験する。

```powershell
# 原本更新は上記保存点の Adults.blend から1回。生成先は空にする
blender --factory-startup -b -Y old/Adults.blend --python-exit-code 1 --python "$p/src/loadpath.py" -- new/Adults.blend
blender --factory-startup -b -Y "$p/master/Adults.blend" --python-exit-code 1 --python "$p/contraction/verify.py"
python "$p/build.py" --godot $godot --out export54b
# stage は app のコピーに build.py と同順でベイクした12ファイルを追加したもの
$env:LIVS_FLEX=(New-Item -ItemType Directory control54b).FullName
& $godot --headless --path stage -s (Resolve-Path "$p/contraction/probe.gd")
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/measure.py" -- --insertion control54b check54b.csv
$env:LIVS_ENDS=(New-Item -ItemType Directory end54b).FullName
& $godot --headless --path stage -s (Resolve-Path "$p/contraction/paths.gd")
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/extended.py" -- end54b
```
