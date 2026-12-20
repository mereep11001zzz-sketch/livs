# P2.56c　上腕骨に固定した左上腕筋

起点は [P2.55d](https://github.com/mereep11001zzz-sketch/livs/tree/25d2749ab67b4af966586fa452946f6879df2500/game/p2)。[BF9](heads.md)で上腕筋の起始側16点が上腕骨から最大6.42 mm浮き、浅頭は肩から約30%、深頭は約43%の高さにあった。

## BF10　資料と判断

|原著・版・参照部位|適用|権利・区分|
|---|---|---|
|[Washington大学放射線科 Muscle Atlas](https://rad.uw.edu/muscle-atlas/brachialis) Brachialis の Origin、Insertion、2026-12-20 JST閲覧版|上腕骨の前側で遠位半分に起始を移し、肘側の停止は尺骨に保つ。|大学の資料を参照。図・本文・モデルの同梱なし。|
|[UAMS 筋表](https://medicine.uams.edu/neuroscience/education/medical-school-courses/human-structure-module/anatomy-tables/muscle-tables/muscles-of-the-upper-limb/) brachialis 行、同日閲覧版|筋間中隔も含む解剖学的な起始と、骨に固定した試作面を区別する。|大学の資料を参照。転載・同梱なし。|
|[Leonelloほか 2007](https://pubmed.ncbi.nlm.nih.gov/17545433/) 原著抄録のResults・Conclusions、[BF8台帳](heads.md)|前外側で始まる長い浅頭とより遠位に始まる深頭を分け、尺骨での順序も維持。|原著側の権利を保持。参照のみ。|

[原本更新スクリプト](../src/humerus.py)は既存の男女の原本それぞれの上腕骨から支持面を求める。前回に続いて対象は左のみ。浅頭は第6〜7列間の1.5〜23.5%、深頭は34〜55%を使い、周方向も一列ずらした。各14面を6枚の骨三角形に分割して固定し、近位の断面を結び直した。体型キー40件、骨の姿勢と収縮補正後に同じ面を追跡する。上腕の長さや肩幅を変更しても最近傍の面に付け替えない。右腕は旧形状で、人体の左右差を表現したものではない。

[原本の位置](../evidence/humerus56/region.csv)は最初の断面の重心から上腕骨へ下ろした点で測定。肩から肘を1とすると両個体とも浅頭約0.542、深頭約0.600。曲がった骨面上の16点を平均した重心は骨の内側にあり、重心から表面への距離は剥離量を示さない。[16点の最近接距離](../evidence/humerus56/origins.csv)と[固定した面に対するずれ](../evidence/humerus56/grid.csv)を別々に測る。

## 失敗と修正

- [a](trials/humerus-a.csv) は筋腹を幅方向へ広げたところ、二頭間で1,817標本、二頭筋との間で598標本に交差を検出した。
- [b](trials/humerus-b.csv) は深さ方向へ体積を配分して交差を解消したが、F深頭の体積が運搬中に最大4.08%縮んだ。
- [c](../evidence/humerus56/grid.csv) は収縮キーと肘の屈曲を別に調整。11条件×134標本×男女で、安静時からの各頭の体積差は最大1.73%。骨・二頭筋・二頭間・自己の意図しない交差は検査した範囲で0。[別の100姿勢](trials/humerus-control.csv)では上腕の三角筋を含む隣の筋、支持層と皮膚も検査。[原本の比較](trials/humerus-unchanged.log)と全経路の検算で骨、二頭筋、上腕筋の肘側4列の位置は維持した。
- 同じ姿勢の接触面を含む生の交差数はゼロにならない。面ごとに三角形の重心座標、面までの距離、裏表、面積を照合し、それ以外の壁は端の区間を0.1%だけ内側に戻して交差検査した。0.002 mmと法線内積−0.9999は演算誤差を調べる仮の境界。この微小な帯、標本の間、全動作の無交差は未保証。

**未達**　安静時の左上腕筋の合計体積はMで16.81→8.76 mL、Fで5.15→2.64 mL。起始の変更と断面の再配置で約半分になった。いずれも代理形状で、実際の筋量や筋力を示さない。筋間中隔、上腕骨側の付着範囲と厚み、尺骨の骨性指標と腱、右側は要検証。末端2区間には最大約19%の短縮が残る。
## BF11　筋量を決める前の対照

[Holzbaurほか 2007、Journal of Biomechanics、Table 1・2 と Methods](https://mobl.wordpress.ncsu.edu/files/2018/06/Holzbaur2007b.pdf) および[著者側の版](https://nmbl.stanford.edu/publications/pdf/Holzbaur2007a.pdf)を参照。DOI 10.1016/j.jbiomech.2006.11.011。© Elsevier。論文・画像・原データ・モデルを同梱しない。成人10名を対象にしたMRI研究の集計では上腕二頭筋と上腕筋の平均体積は同程度だった。男女別の規定寸法や合格閾値には採用せず、モデル内での配分の偏りを検出する対照だけに使った。

[モデル内で計算した体積比](../evidence/humerus56/balance.csv)は上腕筋の浅頭と深頭の合計を、二頭筋の長頭と短頭の合計で割ったもの。中立形状はM 13.39→6.97%、F 14.37→7.38%。腱の代理部を含むため論文の測定境界とは異なる。起始の固定後も体積配分は不十分。[肩からの距離ごとの比較](../evidence/humerus56/section.csv)では上腕の50%の位置に上腕筋は現れなくなり、70%の断面でも筋腹が細くなった。支持層は上腕の一部に限られ、断面積0は面が届いていない場合もある。

ゲームへ反映する前に、両成人それぞれ11条件×7姿勢の最終頂点を使って次の処理を比較した。

- [上腕筋だけを拡大](../evidence/humerus56/widen.csv)すると、半径を最大5%広げただけでFの77標本中29標本に二頭筋との交差が出た。
- [二頭筋の深い側も同時に動かす](../evidence/humerus56/share.csv)試算では4 mmの設定で四筋束間の交差が両者とも0。中立時の上腕筋合計はM 13.05 mL、F 5.08 mLになった。Mを6 mmにすると9標本が失敗。姿勢ごとの座標上の比較で、他の筋・支持層・皮膚や全動作を検査していない。両案とも原本・試遊版には未適用。次は二頭筋と上腕筋を同時に配分し、筋全体の体積、起始・停止、皮膚との間隔を同じ姿勢で測る。

## 再現と検算

[ビルド入力](https://github.com/mereep11001zzz-sketch/livs/tree/da61f639a2e911a8326c8745ead43fee853ff5e8/game/p2)を利用。G→4で比較を開き、3でHUMERUS（上腕骨）とULNA（尺骨）を切り替える。黄色は付着面で常に重ねて表示する。数値は投影前の面積。Mで収縮補正、Lで層、Kで運搬、Gで解放。骨からのずれは重ね描きと別に最終座標から判定する。表示切替用の3以外は前版と同じ把持試験を行う。

```powershell
# p は game/p2、old は P2.55d の master。生成先は空にする。
blender --factory-startup -b -Y old/Adults.blend --python-exit-code 1 --python "$p/src/humerus.py" -- new/Adults.blend
blender --factory-startup -b -Y old/Adults.blend --python-exit-code 1 --python "$p/contraction/unchanged.py" -- new/Adults.blend
blender --factory-startup -b -Y "$p/master/Adults.blend" --python-exit-code 1 --python "$p/contraction/verify.py"
python "$p/build.py" --godot $godot --out export56c
# stage は app に同順で12点をベイクしたコピー。grid55d は前版の同じ経路。
$ev="$p/evidence/humerus56"
$env:LIVS_ENDS=(New-Item -ItemType Directory grid56c).FullName
& $godot --headless --path stage -s (Resolve-Path "$p/contraction/paths_heads.gd")
$env:LIVS_FLEX=(New-Item -ItemType Directory check56c).FullName
& $godot --headless --path stage -s (Resolve-Path "$p/contraction/probe.gd")
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/measure.py" -- --insertion --heads --origins check56c control.csv
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/attachment.py" -- --origins grid grid56c "$ev/grid.csv"
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/origins.py" -- --origins grid55d grid56c "$ev/origins.csv"
blender --factory-startup -b -Y "$p/master/Adults.blend" --python-exit-code 1 --python "$p/contraction/map_origin.py" -- "$ev/region.csv"
blender --factory-startup -b -Y old/Adults.blend --python-exit-code 1 --python "$p/contraction/section_area.py" -- "$p/master/Adults.blend" "$ev/section.csv"
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/flexor_volume.py" -- grid55d grid56c "$ev/balance.csv"
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/widen.py" -- grid56c "$ev/widen.csv"
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/redistribute.py" -- grid56c "$ev/share.csv"
```
前回と同じく初回と最後の2回、負荷を測定する。以下は試験専用D先の旧ファイルと新ZIPのハッシュを照合し、フォルダーを差し替えた後の例。試験前後に矢印とI字の実描画を確認。常設版と本人のセーブは変更しない。

```powershell
# ff は ffmpeg
foreach($s in 'bench','full','restore','flexor'){
    $out=if($s -in 'bench','flexor'){"runs56c/body/$s"}else{"runs56c/$s"}
    python "$p/play_win.py" trial/LIVS.lnk trial/Playtest/LIVS.exe P2.56c $out --suite $s
}
python "$p/play_win.py" trial/LIVS.lnk trial/Playtest/LIVS.exe P2.56c runs56c/repeat/bench --suite bench
foreach($file in 'os.json','result.json','run.jsonl'){Copy-Item "runs56c/repeat/bench/$file" "$ev/repeat-$file"}
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/measure.py" -- --insertion --heads --origins runs56c/body/flexor "$ev/geometry.csv"
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/attachment.py" -- --origins win runs56c/body/flexor "$ev/patch.csv"
python -B "$p/contraction/collect.py" runs56c $ff --origins
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/replay_heads.py" -- --heads --insertion --origins --copy runs56c/body/flexor
# 固定コミットからの検算はここから
python -B "$p/contraction/audit.py" $ff --origins
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/replay_heads.py" -- --heads --insertion --origins
```

[実機で測定した736件と同姿勢の補正なし対照](../evidence/humerus56/patch.csv)で、指定位置からのずれは上腕骨側最大0.000301 mm、尺骨側最大0.000366 mm。画面の面積表示と三角形から計算した値との差は最大0.000007 mm²。端面を含めたまま数えた[生の重なり](../evidence/humerus56/geometry.csv)と、端面の一致および自由面の交差判定を分けた。前版からの表示変更は運搬前に3を押すこと。静止画 [M](../evidence/humerus56/M0-0-muscle.jpg) と [F](../evidence/humerus56/F0-0-muscle.jpg) のフレームに対応する未圧縮の [M頂点](../evidence/humerus56/0060.flex) と [F頂点](../evidence/humerus56/1430.flex) は [再検算](../evidence/humerus56/replay.log) できる。全フレームの生の頂点列をGitには含めず、採取した列のハッシュと検算結果を残した。
