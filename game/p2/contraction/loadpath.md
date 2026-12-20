# P2.54b　上腕筋の変形を肘まで追う

開始は [P2.53h の保存点](https://github.com/mereep11001zzz-sketch/livs/tree/1ad03864bbd4c369efb9c51a310b170986ad6baa/game/p2)。左上腕筋の収縮で一部の区間が伸び、その先が強く縮む。骨格の支点、スキンウェイト、安静時の形状と最終列の位置を保ち、[原本の収縮キー](../src/loadpath.py)を作り直した。二頭筋の長頭・短頭のキーは維持。皮膚と支持層は内側から再計算する。

## BF6 資料と試験

|参照元・版・箇所|利用区分・権利|判断・試験|
|---|---|---|
|[Pratscher, Coleman, Laszlo, Singh, 2005](https://www.dgp.toronto.edu/~patrick/papers/anatomySca2005/anatomySca2005.pdf) §§3.2、3.3、4.1、図3、4d、5|© The Eurographics Association 2005。参照のみ。図・データ・実装の同梱なし|体積を保つ筋腹と固定長の腱を区別するモデルを参考に、閉曲面の体積、各断面間の距離、末端2区間の合計を別々に測定。生体の合格閾値には使わない。|
|[Leonello ほか 2007](https://pubmed.ncbi.nlm.nih.gov/17545433/) 抄録 Results、[既存台帳](README.md)|参照のみ。図や標本を同梱しない|尺骨側の終端を維持。現状は左上腕筋の単一の代理形状。浅頭・深頭の別々の停止面を再現できていない。|

Gで手を伸ばし、4で断面を表示する。グラフは現在の個体の安静形状に対する断面重心間の変化率。左が肩側で右が尺骨側。下向きの緑が短縮、上向きの橙が伸長。Mで収縮補正を切り替え、Kで運ぶ。断面図とグラフの計算はこの比較画面に限る。生体の筋線維の測定値ではない。

試作aでは肘側の経路と厚みを同時に調整し、[全経路](trials/arm-54a.csv)で上腕骨に6標本、二頭筋に663標本の交差。[100姿勢](trials/control-54a.csv)でもFの12件が失敗。bではMの12〜13列を上腕骨と短頭の間に通し、Fの体積補償は前側から近位の幅方向に変更。[100姿勢の再試験](trials/control-54b.csv)で対象の交差ゼロ。準備段階のbは頂点変位だけを差し替えて検査した。[固定した入力](https://github.com/mereep11001zzz-sketch/livs/tree/491b5341d6c9fe03c833623c53ccd43d0bf1eed5/game/p2)から法線も含む12点を再生成し、[書き出し時と一致](../evidence/load54/rebuild.log)。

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

## BF6 再検証

[変更前後の対照](../evidence/load54/span.csv)はMとF各11条件、各134標本。安静からの14区間の変化率と同じ頂点番号を結ぶ224辺の変化率、終端2区間の合計、閉曲面の体積を集計する。単位は無次元比から1を引いた値。安静時、二頭筋、骨、最終列と回転行列は旧版と同一。接近、運搬、解放と別の時間刻みの解放を含む。全関節角での連続衝突検出は未実施。

|個体・版|中心間の変化|縦の辺の変化|末端2区間の最大短縮|体積の変化|
|---|---:|---:|---:|---:|
|M 53h|−37.65〜+24.78%|−40.07〜+24.89%|34.76%|−1.29〜+0.04%|
|M 54b|−19.87〜+0.20%|−24.12〜+1.21%|19.66%|−1.34〜+0.93%|
|F 53h|−40.73〜+25.56%|−44.16〜+25.68%|36.97%|−2.64〜+0.01%|
|F 54b|−14.65〜+3.38%|−19.34〜+6.36%|14.41%|−2.74〜+0.01%|

[交差](../evidence/load54/arm.csv)は対象の3骨・二頭筋・上腕筋の自己交差ともゼロ。両個体で伸縮の極値は減少。末端長は一定になっていない。収縮キー単独で体積が保たれても最終姿勢の体積差はわずかに悪化した。次は肘角による体積補償も分けて検査する。

## BF7 付着面の対照

[Maほか 2010, Chinese Journal of Clinical Anatomy 28(5), 490](https://www.chjcana.com/EN/Y2010/V28/I5/490) の原著抄録 Methods、Results。成人8標本で浅頭・深頭の付着の幅を別に計測している。権利は原著側、参照のみ。図・数値データを同梱しない。ここでは男女の基準寸法への転用を避け、停止部の広がりを別に検査する根拠とした。2015年の3D計測論文は本文未確認で判定に使わない。

[末端14面の検査](../evidence/load54/cap.csv)では、上腕筋の単一の端面はM約0.82 mm²、F約0.38 mm²。最も近い頂点は1 mm以内でも最も遠い頂点はMで最大3.46 mm、Fで2.19 mm離れた。尺骨まで0.1 mm未満の三角形重心はゼロ。0.1 mmはデバッグ用の距離。重心の標本で接触面積は決められない。浅頭と深頭を分け、尺骨粗面と鉤状突起にそれぞれ広がる停止部を作り、同じ動作での滑り・剥離・交差を検査する必要がある。

## Windows と再検算

P2専用の使い捨て試験先で旧5ファイルとリンクのSHA-256を確認し、新ZIPを別フォルダーに展開。5ファイルを照合してフォルダーを差し替え、同じリンクから起動した。常設版と本人のセーブは維持。起動前後に標準の矢印と文字選択を読み取り専用で確認。補助ポインターの変更なし。本人の試遊は未検証。

```powershell
# p は game/p2、ff は ffmpeg の実行ファイル。再出力時は新規の保存先を使用。
# end54prev は P2.53h で同じ paths.gd を実行したもの
$ev="$p/evidence/load54"
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/lengths.py" -- grid end54prev end54b "$ev/span.csv"
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/cap.py" -- end54b "$ev/cap.csv"
Copy-Item end54b/arm.csv "$ev/arm.csv"
foreach($s in 'bench','full','restore','flexor'){
    $out=if($s -in 'bench','flexor'){"runs54b/body/$s"}else{"runs54b/$s"}
    python "$p/play_win.py" trial/LIVS.lnk trial/Playtest/LIVS.exe P2.54b $out --suite $s
}
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/measure.py" -- --insertion runs54b/body/flexor "$ev/geometry.csv"
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/lengths.py" -- game runs53h/body/flexor "$ev/old.csv"
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/lengths.py" -- game runs54b/body/flexor "$ev/new.csv"
python -B "$p/contraction/collect.py" runs54b $ff --load
# 取得済みの記録の検算は最後の1行のみ。生の全頂点列は試験時に生成し、Gitには判定CSVと各列のSHA-256を残す。
python -B "$p/contraction/audit.py" $ff --load
```
