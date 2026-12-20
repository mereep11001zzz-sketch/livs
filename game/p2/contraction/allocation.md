# P2.57b　左上腕の体積と支持層

P2の起点は `bb2e74f66a2e0e174a323995937794d650efd16d`。この修正はレビュー枝と作業コピーが一致した [P2.56c](https://github.com/mereep11001zzz-sketch/livs/tree/a907ea64ae7000d39b742b971d3abb5ddc24e86c/game/p2) の Adults.blend（SHA-256 `bd60c18afd6e2628875f59b9f4f6c0b11aadfad9ac4613c88ff0db68f4dd8d0f`）から開始。P0・P1は変更しない。

## BF11　筋量配分は未達

[前回の資料台帳と試算](humerus.md)を継続。[Holzbaur ほか、2007年、Table 2 の BIC と BRA](https://mobl.wordpress.ncsu.edu/files/2018/06/Holzbaur2007b.pdf)を再確認。集団平均の体積は両筋とも143.7 cm³。個別の寸法・目標値には使わず、体積配分の偏りを検出する資料とした。© Elsevier、参照のみ。断面と体積はモデル上で測定した。腱を含む閉曲面の体積を使うため、男女別の人体標準値や筋力には換算できない。追加の外部データは同梱していない。

[原本の変更](../src/allocation.py)では各個体の上腕骨軸を求め、二頭筋の深部を前方へ移し、上腕筋の浅頭と深頭を別々に厚くする。起始寄り2列、停止寄り3列は変えない。BellyGrip では中間部だけ幅を調整して各筋の体積を安静時に合わせる。Support と Skin の FlexorBed は原本で値1。0にすると変更前の外層位置を見られる。ゲームでは軽量化の頂点対応を決めた後、基準形へ一度だけ焼き込み、収縮補正は両解像度で再計算する。

| 中立体型 | 上腕筋の合計 mL | 二頭筋の合計 mL | 上腕筋 / 二頭筋 | 肩から68%の上腕筋 mm² |
|---|---|---|---|---|
| M | 8.76 → 18.80 | 125.55 → 115.41 | 0.070 → 0.163 | 94.46 → 238.97 |
| F | 2.64 → 7.03 | 35.81 → 31.73 | 0.074 → 0.222 | 27.59 → 110.05 |

[安静時22体型](../evidence/allocation57/balance.csv)と[原本の断面](../evidence/allocation57/section.csv)。肩から50%では依然として上腕筋の面積が0。68%は両筋が通る比較位置。右腕は旧形状のまま。左右の整合、筋の長さと厚み、体表を押し出す量の妥当性は未達。

## BF12　外層と動作

[試作a](trials/allocation-a.csv)は女性の体型1・6で運搬姿勢の収縮補正を切ると通常・軽量とも浅頭が二頭筋短頭と交差。再現は allocation.py の `if kind==2 and gain<9.` の行だけを省く。bでは女性浅頭の停止側から4列目で移動量を46%に減らした。[同条件の再試験](../evidence/allocation57/probe.csv)で100姿勢と対照100件を検査。[外層](../evidence/allocation57/clearance.csv)の距離は、二頭筋の第5〜11列（0起算）の頂点から浅頭・内壁・皮膚の各三角形へ、支持層前方の第3〜13列で外壁から内壁・皮膚、内壁から外壁へ測った最小値。頂点の抜き取り距離は面同士の最小距離を保証しない。交差は別途三角形で判定。

[2,948姿勢の付着・交差](../evidence/allocation57/grid.csv)と[二頭筋の検査](../evidence/allocation57/biceps.csv)を分けた。二頭筋の骨との検査では両端各1列を除く。上腕筋の接着面の扱いは[前回](humerus.md)と同じ。

## BF13　皮膚の変化と脂肪配分を分離

[100姿勢の旧版と新版の比較](../evidence/allocation57/surface.csv)は骨、皮膚と支持層の三角形の頂点順、断面の軸方向を照合。両版とも新版の68%の位置を使い、軸から85 mm未満の交点で前方向の最大値を計算した。左右の差や安静時からの変化量とは意味が違う。

- 旧版から皮膚が前へ移動した量は M 9.27〜9.95 mm、F 7.16〜7.42 mm。通常版と軽量版の差は最大 M 0.77→0.49 mm、F 1.06→1.01 mm。点単位の距離や全周の輪郭差は別途検証が必要。
- 版間で0.001 mmを超えて変わった頂点に触れる三角形の法線に90度以上の反転はなかった。面積は女性の皮膚で最大約1.50倍、支持層で約1.84倍になった。これは新旧モデル間の局所的な拡張で、実在の皮膚の伸びやすさや収縮時のひずみとは異なる。支持層の厚みと勾配は見直しが必要。
- 反対側の腕にも差が出たため、[Godotで旧版の係数表を一時的に使う対照](isolate.gd)を追加した。[24件の再計算](../evidence/allocation57/isolate.csv)で、安静時に二頭筋だけを増減させるとそのキーが持つ頂点以外の変位は0。両腕で共有する脂肪量の増減を加えると右半身の版間差は最大 M 0.0994 mm、F 0.1402 mm。新版の形を保って旧版の体積係数表だけを使うと0に戻った。新しい左腕の外形に対して[同じ脂肪量を両腕へ配る計算](../app/depot.gd)の影響。体積係数を戻す処理は検査専用で、試遊版の挙動は変更していない。

## Win64での実測

試験専用の同一リンクで5回起動し、終了後も矢印とI字が一致した。ビルドID、起動先、EXE、PCK、操作、別プロセスの復元を[検算](../evidence/allocation57/audit.log)した。本人の試遊は未検証。

- [736姿勢と同じ骨姿勢の補正なし対照](../evidence/allocation57/patch.csv)で、付着の最大誤差は上腕骨側0.000301 mm、尺骨側0.000366 mm。検査した自由面の交差は0。[外層の抜き取り](../evidence/allocation57/envelope.csv)で二頭筋から支持層内壁までの最小距離は M 0.742 mm、F 1.304 mm。支持層前方から皮膚までは M 1.739 mm、F 1.760 mm。支持層の両面間は M 6.225 mm、F 3.229 mm以上。
- [実機の新旧比較](../evidence/allocation57/surface_win.csv)は筋層表示の同一フレーム M 60、F 1430 で計算。未圧縮の[M頂点](../evidence/allocation57/0060.flex)と[F頂点](../evidence/allocation57/1430.flex)から[再検算](../evidence/allocation57/replay.log)できる。他のフレームは頂点列のハッシュと計測結果を保存した。
- 前版との入力、姿勢、接触の比較は全2,740フレーム。脂肪配分によって皮膚の補正係数が変わる736フレームでは、新旧それぞれの係数を[実装](../app/belly.gd)から別計算した。最大差0.001961以下。補正を入れた時に皮膚の前端が引っ込むフレームもあり、前方向の変化は−0.497〜+1.367 mm。上腕筋の押し出し方と左右の均衡は未達。

## 再現

[固定した入力](https://github.com/mereep11001zzz-sketch/livs/tree/5bbeb55219598df434a037271502bc5457807b73/game/p2)で Blender 4.4.0 と Godot 4.5.1 stable を使用。G → 4 で断面、3 で起始と停止、M で補正、L で層、K で運搬、G で解放。旧版の stage56c は[前回の手順](humerus.md)で準備する。格納先は試験専用とし、出力を既存の記録に上書きしない。

```powershell
# p は game/p2、old は P2.56c の master。生成先は空にする。
blender --factory-startup -b -Y old/Adults.blend --python-exit-code 1 --python "$p/src/allocation.py" -- new/Adults.blend
blender --factory-startup -b -Y old/Adults.blend --python-exit-code 1 --python "$p/contraction/unchanged.py" -- --allocation new/Adults.blend
blender --factory-startup -b -Y "$p/master/Adults.blend" --python-exit-code 1 --python "$p/contraction/verify.py"
python "$p/build.py" --godot $godot --out export57b
# stage は app に同順で12点をベイクしたコピー。grid56c は前版の同じ経路。
$ev="$p/evidence/allocation57"
$env:LIVS_ENDS=(New-Item -ItemType Directory grid57b).FullName
& $godot --headless --path stage -s (Resolve-Path "$p/contraction/paths_heads.gd")
$env:LIVS_FLEX=(New-Item -ItemType Directory check57b).FullName
& $godot --headless --path stage -s (Resolve-Path "$p/contraction/probe.gd")
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/measure.py" -- --insertion --heads --origins check57b control.csv
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/attachment.py" -- --origins grid grid57b "$ev/grid.csv"
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/origins.py" -- --allocation --origins grid56c grid57b "$ev/origins.csv"
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/envelope.py" -- heads grid57b "$ev/biceps.csv"
blender --factory-startup -b -Y old/Adults.blend --python-exit-code 1 --python "$p/contraction/section_area.py" -- --allocation "$p/master/Adults.blend" "$ev/section.csv"
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/flexor_volume.py" -- --allocation grid56c grid57b "$ev/balance.csv"
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/envelope.py" -- layers check57b "$ev/clearance.csv"
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/attachment.py" -- --origins win check57b "$ev/probe.csv"
$env:LIVS_PAIR=(New-Item -ItemType Directory pair57b).FullName
& $godot --headless --path stage56c -s (Resolve-Path "$p/contraction/isolate.gd") -- --baseline
& $godot --headless --path stage -s (Resolve-Path "$p/contraction/isolate.gd")
Copy-Item pair57b/isolate.csv "$ev/"
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/paired_surface.py" -- check56c check57b "$ev/surface.csv"
```
前回と同じく初回と最後の2回、負荷を測定する。以下は試験専用D先の旧ファイルと新ZIPのハッシュを照合し、フォルダーを差し替えた後の例。試験前後に矢印とI字の実描画を確認。常設版と本人のセーブは変更しない。

```powershell
# ff は ffmpeg
foreach($s in 'bench','full','restore','flexor'){
    $out=if($s -in 'bench','flexor'){"runs57b/body/$s"}else{"runs57b/$s"}
    python "$p/play_win.py" trial/LIVS.lnk trial/Playtest/LIVS.exe P2.57b $out --suite $s
}
python "$p/play_win.py" trial/LIVS.lnk trial/Playtest/LIVS.exe P2.57b runs57b/repeat/bench --suite bench
foreach($file in 'os.json','result.json','run.jsonl'){Copy-Item "runs57b/repeat/bench/$file" "$ev/repeat-$file"}
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/measure.py" -- --insertion --heads --origins runs57b/body/flexor "$ev/geometry.csv"
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/attachment.py" -- --origins win runs57b/body/flexor "$ev/patch.csv"
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/envelope.py" -- layers runs57b/body/flexor "$ev/envelope.csv"
python -B "$p/contraction/collect.py" runs57b $ff --origins --allocation
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/replay_heads.py" -- --heads --insertion --origins --allocation --copy runs57b/body/flexor
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/paired_surface.py" -- --win "$p/evidence/humerus56" $ev "$ev/surface_win.csv"
python -B "$p/contraction/collect.py" --hashes --origins --allocation
# 固定コミットからの検算はここから
python -B "$p/contraction/audit.py" $ff --origins --allocation
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/contraction/replay_heads.py" -- --heads --insertion --origins --allocation
```
