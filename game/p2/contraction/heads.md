# P2.55d　左上腕筋の浅頭・深頭と尺骨

起点は [P2.54b](https://github.com/mereep11001zzz-sketch/livs/tree/8dce401f58960948f4bf0310a66dcdd53f67f66f/game/p2)。前版の[BF7](loadpath.md)は尺骨まで最も近い点が1 mm以内でも遠い点は3 mm以上離れ、連続した停止面を確認できなかった。

## BF8 資料台帳

|参照元と箇所|判断・試験|利用条件|
|---|---|---|
|[Leonelloほか 2007](https://pubmed.ncbi.nlm.nih.gov/17545433/) 原著抄録 Results、Conclusions|浅頭を長く遠位へ、深頭をより短く近位へ。二つの起点と終端を区別し、同一の尺骨面を奪い合わないようにした。|論文の権利は原著側。参照のみ。図、データ、コードの同梱なし。|
|[Maほか 2010, Chinese Journal of Clinical Anatomy 28(5), 490](https://www.chjcana.com/EN/Y2010/V28/I5/490) 原著抄録 Methods、Results|二頭の付着は幅を持つ。各々の端を面にし、長さに加え面積、向きと骨への固定を測る。成人8標本から男女の基準寸法を推定しない。|原著側の権利を保持。参照のみ。素材利用なし。|
|[Pratscherほか 2005](https://www.dgp.toronto.edu/~patrick/papers/anatomySca2005/anatomySca2005.pdf) §§3.3、4.1、図4〜5|前回のBF6に続き収縮キー単体と肘の運動後で閉曲面の体積を分けて検査。|© The Eurographics Association。参照のみ。|

## 編集と判定範囲

両成人の `MuscleM`、`MuscleF` の左側を個別に更新した。[heads.py](../src/heads.py) は旧断面の表側と骨側を対応付け、長い浅頭（Brachialis、15断面）と、3列下から始まる深頭（BrachialisDeep、12断面）を作る。各断面16頂点。右側と他の筋束を保存。浅頭の外側から支持・皮膚の補正を再生成する。元の単一形状との体積総量の一致は保証しない。

尺骨の近位の6三角形を軸方向に切り、深頭は列間の8〜43%、浅頭は61〜94%に固定。表面の各点を骨上の三角形の重心座標で追跡する。停止面は各14三角形。スキニングと体型キー適用後の面上で滑り、剥離、表裏、面積を測る。指定した骨側の面への誤差は0.002 mm未満、法線の内積は−0.9999未満を数値上の一致とした。骨の解剖学的な寸法の許容値には使わない。

[attachment.py](attachment.py) では停止面と骨の重なり自体を意図した接触として扱う。三角形の全頂点を対応する面に対して検査し、停止面以外の壁は最後の区間の0.1%だけ骨から退いてから交差を調べる。その微小な帯での貫通、連続時間、他の動作での無交差は未保証。上腕骨、橈骨、二頭筋、二頭間と自己交差は別に測る。旧版と同じ11体型条件×134標本×男女。動作と時間刻みは[経路](paths_heads.gd)を参照。

**未達**　現在の尺骨は簡略形状で、鉤状突起と尺骨粗面のランドマークを独立に彫り分けていない。二つの付着面はその近位側と遠位側を使った代理。深頭の広がり、浅頭の腱線維、上腕骨側の起始と左右の再現は別途必要。生体の平均や解剖学的な付着部位の合格とは区別する。

## 修正の経過

1. 原本から二つの断面列を作り尺骨の前側へ延ばした試案では、橈骨および二頭間の交差があり、停止面を内側へ移した。肘寄りの3列は互いの向きに応じて離した。
2. [a](trials/heads-a.csv) はMの深頭が最大4.90%膨張。[b](trials/heads-b.csv) は収縮キーの体積を各頭で独立に合わせたが、Fの深頭が最大4.86%縮小した。
3. [c](trials/heads-c.csv) はFの肘角補正で体積を戻したが、二頭間の交差が272標本。対向する面を抑え、外側に配分した[d](../evidence/heads55/grid.csv)で同じ経路を検査。二頭間の交差は0。[100姿勢](trials/heads-control-d.csv)でも皮膚、支持層、隣接筋への交差は0。深頭の安静時からの体積差はMで−1.68〜+0.21%、Fで−0.66〜+1.40%。
4. [比較用スクリプト](unchanged.py)で骨構成、上腕筋以外の筋メッシュ、皮膚と支持層の収縮補正以外のキーを照合。[編集原本の照合結果](trials/heads-unchanged.log)を記録した。

```powershell
# p は game/p2。原本再生成だけは旧版の Adults.blend から1回。
blender --factory-startup -b -Y old/Adults.blend --python-exit-code 1 --python "$p/src/heads.py" -- new/Adults.blend
blender --factory-startup -b -Y old/Adults.blend --python-exit-code 1 --python "$p/contraction/unchanged.py" -- new/Adults.blend
blender --factory-startup -b -Y "$p/master/Adults.blend" --python-exit-code 1 --python "$p/contraction/verify.py"
python "$p/build.py" --godot $godot --out export55d
# stage は app コピーへ build.py と同順で12点をベイクしたもの
$env:LIVS_ENDS=(New-Item -ItemType Directory grid55d).FullName
& $godot --headless --path stage -s (Resolve-Path "$p/contraction/paths_heads.gd")
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/attachment.py" -- grid grid55d grid55d/patch.csv
$env:LIVS_FLEX=(New-Item -ItemType Directory check55d).FullName
& $godot --headless --path stage -s (Resolve-Path "$p/contraction/probe.gd")
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/measure.py" -- --insertion --heads check55d control.csv
```
