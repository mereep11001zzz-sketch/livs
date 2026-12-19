# 肘の曲げ補正と把持時の指

開始時は codex/hl-00-review のリモート、作業先とも [297375d](https://github.com/mereep11001zzz-sketch/livs/tree/297375db7ea5446da0776b923f9588f046f991f9/game/p2) で一致。未コミットの変更なし。P2-03、H02、H08と軽量版のP2-06を検査する。

## 対照と出典

2026-12-20 JST。調査語は skinning elbow example-based deformation、grasp finger postural synergies。資料は参照のみ。外部の図、形状、数値データ、コードは同梱していない。

- [Mohr & Gleicher, Building Efficient, Accurate Character Skins from Examples, 2003](https://research.cs.wisc.edu/graphics/Gallery/SkinFromExamples/skin-from-examples.pdf) の図2・5、4.1節。曲げによる体積の減少と内側の食い込みを分けて見る。補助関節を増やす案も検討し、既存の支点を使い、角度の異なる二姿勢を基準に局所の頂点差分を作る方法を試した。
- [Santello・Flanders・Soechting, Postural Hand Synergies for Tool Use, 1998](https://doi.org/10.1523/JNEUROSCI.18-23-10105.1998) の抄録をEurope PMCで確認。指の運動の連動と道具による調整を分ける。右手の静的な模倣姿勢の研究から左手の把持力を算出しない。親指と人差し指の向き、圧縮と摩擦は[P2.22の判定](../wrist/README.md)を維持し、中指・薬指・小指を段階的に曲げる。関節角度と補正係数はこのゲームの試作用。
- [P2.22の運搬時の絵](../evidence/wrist22/M0-arm.jpg)で肘の外側に尖りがある。近景Mのステップ74では頂点4280と4352を結ぶ辺が安静時の約1.85倍まで伸びた。まず[旧版](previous.csv)、[長さと平滑化を優先した試作](collapse.csv)、[曲げた状態の厚みも補正した案](sections.csv)を同じ条件で比較した。

## 何を測ったか

[手の経路](../wrist/probe.gd)の男女各9設定と近景・軽量の各75時点で[角度・関節長・隙間・皮膚の辺長比](after.csv)を確認。そのうち各26時点で[外皮同士の交差](after-skin.csv)と[肘断面](sections.py)を測った。肩から肘と肘から手首の単位方向の和に垂直な面を肘支点に通し、最も近い連続した閉じた輪郭で面積を計算。broken は交線の接続数が2でない箇所。fold は支点から85 mm内にある隣接三角形の法線間の角度。middle、ring、little は各末節が主に動かす頂点から小物までの最小距離で単位はmm。面同士の最短距離ではない。面の貫通は別の試験で判定する。

| 936件のうち各468件 | M 最小面積比 | M 最大の折れ | F 最小面積比 | F 最大の折れ |
|---|---:|---:|---:|---:|
| P2.22 | 74.52% | 116.98° | 73.40% | 98.46° |
| 長さと平滑化を優先 | 47.59% | 102.03° | 48.83% | 147.66° |
| P2.23 | 75.35% | 83.46° | 80.42% | 63.89° |

到達可能な8設定で肘の辺長比の95パーセンタイルの最大は M 1.599 → 1.326、F 1.355 → 1.202。面積比は個々の安静時を100%とした。抽出した領域と姿勢に限った形状の比較で、解剖学上の合格基準ではない。面積70〜115%、非接触の3本の指の頂点から物体まで3 mm超という[再発検出用の目安](audit.py)は試作結果を見て設定した。試作に使用した組合せの再試験を独立な評価に含めない。

## 編集と実行用データ

1. [成人](../master/Adults.blend)・[専用前腕](../master/Forearm.blend)の別コピーで SkinM または SkinF を選ぶ。形状キー SculptReach は手を伸ばしている姿勢、SculptCarry は運搬終端。一度に一方だけを1にして左肘を編集する。他の形状キーは0。姿勢表示には左肩から手までが含まれる。編集可能範囲は基準メッシュで左肘支点から125 mm内。範囲外の変更は変換時に検出する。両キーを0に戻して保存する。
2. 形状キーは [elbow_sculpt.py](../src/elbow_sculpt.py) でP2.22原本に一度だけ追加した。ゲームで得た姿勢を表示用の基準として頂点属性にも保存した。[bake.py](../src/bake.py) は手で編集した分を抽出し、軽量版にも対応付ける。[elbow.py](../src/elbow.py) は接近と運搬を別々に解き、辺の長さと向きを調整して、内側と外側の膨らみを変える。編集差分は姿勢を戻す変換を通して加算。位置と法線の補正を実行データに焼く。処理の対象は左肘で、全身の組織を毎フレーム最適化しない。
3. [actor.gd](../app/actor.gd) は前腕の局所回転で補正の強さを決める。安静時の補正は0。中指、薬指、小指は順に深く曲げる。親指・人差し指の逆算と接触面の計算は維持する。2関節の簡略指であり、人のすべての指節や握力を再現したものではない。
4. [試験用の一時コピー](edit_trial.py)で男性の頂点4280を運搬時だけX方向に1 mm移し、再変換後に[Godotの実変形](edit_trial.gd)を比較。[結果](edit.log)は近景0.999510 mm、軽量版最大0.999689 mm。安静・接近および女性の全試験姿勢で差0。提出原本は変更前のものを使った。

## 再現

ソースは [382931b](https://github.com/mereep11001zzz-sketch/livs/tree/382931bf78e3c1b30631ec0635511b02e5cdb856/game/p2)。通常の変換には新しい原本を使い、[原本変換とWin64書き出し](../measure/README.md#再現)と同様に、Blender 4.4.0 の bake.py → correct.py → hair_bake.py → oral_bake.py を適用する。correct.py から elbow.py が呼ばれる。Godotは 4.5.1 stable、Win64テンプレートも同版。Python 3.12、NumPy、Pillow、FFmpeg を使用。下記はPowerShellで、$g は game/p2 の絶対パス、$stage は変換済みの作業コピー、$work は新規の空作業先。$godot はコンソール版、$ff はFFmpeg。

```powershell
$env:LIVS_WRIST = (New-Item -ItemType Directory "$work/elbow").FullName
$env:LIVS_WRIST_QUICK = '0'
& $godot --headless --path $stage -s "$g/elbow/angles.gd" --quit-after 100
& $godot --headless --path $stage -s "$g/wrist/probe.gd" --quit-after 100
& $godot --headless --path $stage -s "$g/elbow/points.gd" --quit-after 100
python "$g/elbow/sections.py" $stage $env:LIVS_WRIST
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/wrist/skin.py" -- $stage $env:LIVS_WRIST "$env:LIVS_WRIST/skin.csv"
& $godot --headless --path $stage -s "$g/grip/scan.gd" --quit-after 120
```

P2.22との比較では変換済みの旧版に同じ入力を渡す。試作は elbow.py の solve で trial=True として長さ・平滑化案の係数を指定。指の曲げ係数も試作時は男女共通。新たに形状キーを作成する時だけ、上の検査の頂点を使って旧原本のコピーへ `blender --factory-startup -b -Y <P2.22原本> --python-exit-code 1 --python game/p2/src/elbow_sculpt.py -- <stage> <LIVS_WRIST> <別ディレクトリの同名ファイル>` を適用する。既に編集可能な原本に重ねて適用しない。

編集差分の対照は次の手順で作成。変更した試験用原本をリポジトリの master へ戻さない。

```powershell
$trial = (New-Item -ItemType Directory "$work/changed").FullName
blender --factory-startup -b -Y "$g/master/Adults.blend" --python-exit-code 1 --python "$g/elbow/edit_trial.py" -- "$trial/Adults.blend"
Copy-Item -Recurse $stage "$work/test"
foreach ($src in "$trial/Adults.blend","$g/master/Forearm.blend") {
  blender --factory-startup -b -Y $src --python-exit-code 1 --python "$g/src/bake.py" -- "$work/test"
}
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/src/correct.py" -- "$work/test"
foreach ($k in $stage,"$work/test") {
  $env:LIVS_ELBOW_TEST = (New-Item -ItemType Directory "$k-read").FullName
  & $godot --headless --path $k -s "$g/elbow/edit_trial.gd" --quit-after 100
}
python "$g/elbow/check_edit.py" "$stage-read" "$work/test-read"
```

## 実機の比較

Win64の試験ではDの使い捨て先で既存ファイルと新しい5ファイルのハッシュをそれぞれ検査してフォルダーを差し替え、同じ試験用ショートカットから起動した。常設版と本人のセーブを使用していない。操作前後に別の記録フォルダーで [cursors.py](../../p0/tests/cursors.py) により標準矢印とI字の実描画を読み取り、[前](../evidence/elbow23/before.png)と[後](../evidence/elbow23/after.png)を目視およびハッシュで確認。異常・未確認時は操作しない。補助ポインターの変更なし。本人の試遊は未確認。

G で把持開始、K で運搬。D で肘、E で腕と手元、M で支点を切り替える。Z で肘と中指以降の補正を両方まとめて切り替える。BASE は同一ビルドでの無補正表示。CORRECTED が通常の表示。補正切替は保存しない。下表は運搬終端の肘付近の辺長比の95パーセンタイル。安静姿勢と同じ長さなら1。

| 個体 | 近景・無補正 | 近景・補正 | 軽量・無補正 | 軽量・補正 |
|---|---:|---:|---:|---:|
| M | 1.497 | 1.245 | 1.586 | 1.272 |
| F | 1.344 | 1.181 | 1.344 | 1.190 |

[入力と座標の記録](../evidence/elbow23/wrist-run.jsonl)・[静止画のフレーム番号](../evidence/elbow23/wrist-stills.json)・[実機の外皮検査](real.csv)。接触と表情はフレーム記録の該当する段階で判定。各段階末尾の外皮は、描画用の骨・重み・補正値からCPUで再計算したもの。固定寸法の小物の内部に入る三角形と、非隣接面の交差を独立に検査する。共有頂点のある面の折り返しやサンプル間のすべての状態は保証しない。

以下は許可済み試験専用の $link と $exe、空の試験先 $run を使用。F12とEscを対象ウィンドウへ送り、ゲーム内では入力イベントを経由した。証拠の収集は別作業コピーで実行。取得した証拠を再検算するときは最後の行だけでよい。

```powershell
foreach ($s in 'bench','wrist') {
  python "$g/play_win.py" $link $exe P2.23 "$run/body/$s" --suite $s
}
foreach ($s in 'full','restore') {
  python "$g/play_win.py" $link $exe P2.23 "$run/$s" --suite $s
}
python "$g/elbow/collect.py" $run $ff $stage
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/elbow/runtime.py" -- "$g/elbow/real.csv"
python "$g/elbow/audit.py" $ff
```

次の検査は、側面で見える肩と前腕の厚み、上腕の筋端、体型によって変わる内部の支持と外皮のつながり。今回の補正は左手で固定小物を運ぶ条件に限定され、左右の手での任意の操作や全身の組織を検証したものではない。
