# H06 胸郭、胸筋、乳房の支持と腹部

対象は成人M・F。P2起点 bb2e74f66a2e0e174a323995937794d650efd16d。再開時は作業ツリーと codex/hl-00-review が 59c0f46f1230958c03e4c2e18fb8afa7c63d225b で一致。未コミット変更なし。P2.16の[画像と原本](https://github.com/mereep11001zzz-sketch/livs/tree/59c0f46f1230958c03e4c2e18fb8afa7c63d225b/game/p2)を対照にする。P0・P1には変更を加えない。

## 参照した箇所

- [UCLA Radiology, Breast Anatomy](https://www.uclahealth.org/departments/radiology/education/breast-imaging-teaching-resources/screening-mammogram/breast-anatomy) の解剖、間質と大胸筋の解説、内外側像の説明。公開ページの版番号は不明。乳房の支持領域と大胸筋を別層にし、前後の順序、胸壁との関係を検査する。P2-01、H06。参照のみ。画像・文面を取り込まない。
- [StatPearls 2023、PMID 30252247](https://europepmc.org/article/MED/30252247) の冒頭の大胸筋の形、鎖骨部・胸肋部と上腕側の付着についての記述をEurope PMCの抄録から確認。扇形の線維を別経路に分け、上腕骨の動きに関係する端と胸壁側を分ける。H04、H06、P2-03。参照のみ。外部モデルの転用なし。
- [先行台帳](../PROTOCOL.md)のNLM男女の横断とZ-Anatomyの大胸筋胸肋部を参照。男女それぞれの既存外皮・骨格の断面から位置を決める。下記の位置・許容幅は検査用の造形値で、個人の性別や実在の体格を断定する基準に使わない。

## 修正前と検査条件

[P2.16の外皮と内部](before.log)ではFの横72 mm、高さ1203 mmの線上で支持層が皮膚より前に5.46 mm突出。Mの横44 mm、高さ1262 mmで筋が前側の骨より後ろにある。ChestHeight は皮膚だけに効き、支持層の中心が追従しなかった。検査の −999 は線上の面なし、負の奥行きには背側での交点が含まれる。

- 座標は安静時のGodotモデルローカル、右手系の横・高さ・前方、単位mm。Mで横62・高さ1294、Fで横54・高さ1235を中心に、左右の前面を採取。骨は隣接する肋骨の間に空隙があるので、線で見つからない箇所を接触0と数えない。
- RibWidth と RibDepth は骨から表面まで追従。Pectoral は胸壁側の付着と上腕側の端を保ち、筋とその前の組織を動かす。Chest は出幅、ChestWidth は幅、ChestHeight は高さ、ChestSet は左右の間隔、ChestProfile は上下の量感。これら5つは骨と筋を変えず、支持と外皮が追従。Abdominal と Waist は腹前面と左右の幅を分ける。形態入力で他の個体や頭部、指、足先を動かさない。
- 基準、単独±0.5・±1、複合・各軸の境界を含む組合せ、編集に使わない組合せを分ける。近景・軽量、MとFで外皮の非隣接面の交差0を要求。前面の選定箇所で筋の前に支持、その前に皮膚があることを確認。形状の独立性は数値と同じ構図の描画を併用。隣接三角面、全域の層の厚み、動作中の交差はこの条件だけで合格にしない。
- Windowsの編集、層切替、保存と再起動、従来のカメラ・体型・動作・負荷試験を再実行。画面操作前後の矢印・I字の確認とDの専用試験領域はP2.16を引き継ぐ。

## P2.19 の検査結果

[固定ソース](https://github.com/mereep11001zzz-sketch/livs/tree/87415dc92053ae25205430e2f9798b893774c6d7/game/p2)からWindowsで作成。[Windowsの自動試験](../evidence/thorax19/audit.log)では5プロセスが同じ専用リンクを使用し、各実行パス、画面の版、EXE・PCK、Esc終了、保存後の別PIDを確認した。本人の試遊は未実施。

| 基準 | 胸郭幅 | 胸筋 | 前方への出幅 |
|---|---|---|---|
| ![基準](../evidence/thorax19/section.jpg) | ![胸郭](../evidence/thorax19/RibWidth-cut.jpg) | ![筋](../evidence/thorax19/Pectoral-cut.jpg) | ![支持](../evidence/thorax19/Chest-cut.jpg) |

Zで断面を表示する。基準体のMとFを上段は横断、下段は縦断で比較する。クリーム色は骨、赤は筋、黄は支持、青緑は外皮、薄青は形態変更前の外皮の輪郭。表示範囲の外は省く。上下段の縮尺は違い、各格子が50 mm。数値は安静時のモデル内座標で、骨の姿勢と身長スケールの適用前。Z表示中の形態変更では同じ三角面を切り直す。専用前腕と成長計測用モデルには内部層がない。

### 編集と数値の意味

- [原本の生成差分](../src/thorax.py)で既存成人の外皮の面接続を保ったまま、左右の胸筋をそれぞれ4経路に分け、鎖骨側・胸肋側から上腕に向けた。胸壁上の支持には左右独立の閉じたメッシュを使う。外皮の形状キーと支持表面を同じ三角面上の重心座標で関連付け、深部は突出の変化を減衰させる。体表に外付けの球体は使わない。
- [Adults.blend](../master/Adults.blend)の Structure、Muscle、Support、Skin はM/F別。旧 Support16 は履歴用で書き出し対象外。[Forearm.blend](../master/Forearm.blend)は外皮のみ同じ制御。Skinの各形状キーは＋1を基にしている。ゲームは減少側のChestを0.34倍、Pectoralを0.5倍にする。肩の支点と腕の長さには別の制御を使用。ゲーム上の筋力は変更しない。
- 元の肌の法線を固定したままにすると量感が変わりにくいため、[変換時](../src/correct.py)に形状ごとの法線の差分も計算。実行時は形態を変更するときだけ加算・正規化する。組合せ時の法線は近似。断面と交差検査は光に依存しない。
- [実機の断面表](sections.csv)は両個体の75区間から得た150行、重複を除き95組の形態とLOD。[測定に用いた頂点と面](../evidence/thorax19/layers.npz)は基準座標、変更した頂点の番号と変更後の値の形で保存。実際のゲームから得た各メッシュの配列226種類を復元し、実機ログのハッシュと照合した。区間は[入力・骨・髪の記録](../evidence/thorax19/thorax-run.jsonl)と[静止画の時点](../evidence/thorax19/body-stills.json)の0始まり番号で対応する。

| 操作項目 | 測定位置・指標 | Mの−1 → ＋1 | Fの−1 → ＋1 |
|---|---|---:|---:|
| RibDepth | 中心線上の外皮の前方座標 | 145.45 → 179.22 | 133.50 → 162.31 |
| RibWidth | 前方35 mmより前かつ中心高±40 mmの骨頂点の左右幅 | 236.40 → 280.32 | 171.28 → 203.10 |
| Pectoral | 中心線上の筋の前方座標 | 114.70 → 123.84 | 88.31 → 97.84 |
| Chest | 中心線上の外皮の前方座標 | 153.87 → 187.25 | 137.84 → 177.51 |
| ChestWidth | 片側の支持層の左右幅 | 79.38 → 100.62 | 60.87 → 79.13 |
| ChestHeight | 同層の上下端の中点の高さ | 1284.54 → 1303.46 | 1224.92 → 1245.08 |
| ChestSet | 同層の左右端の中点の横座標 | 57.57 → 66.43 | 49.02 → 58.98 |
| ChestProfile | 中心の下23 mmと上23 mmの外皮の前方座標差 | −10.42 → 5.45 | −17.92 → 0.17 |
| Abdominal | 正中の腹部前方座標 | 117.41 → 145.25 | 96.56 → 124.41 |
| Waist | 腹部±22 mmにある胴体頂点の左右幅 | 223.02 → 280.73 | 261.99 → 280.52 |

単位mm。腹部の測定高はMが1070、Fが1015。中央の線上で筋・支持・皮膚の前後順を確認。横方向の位置と幅を個別のキーで操作しても周囲の面と滑らかにつながるため、幅変更で支持域の中点が最大約1.22 mmずれ、間隔変更でも幅は少し動く。独立した幾何寸法の完全な拘束は未達。Z画面には層間の空白があり、すべての組織・支持靱帯や実際の胸筋の厚さを表していない。解剖の妥当性、日常姿勢と外観の自然さは引き続き別に評価する。

### 失敗と再検証

1. [初回](first.log)は腕の付け根で胸筋が体表に出た。胸郭横断と脇下の断面を使って線維経路を変更。[途中](axilla.csv)では軽量外皮で支持層が表に出る面もあった。前面の頂点を簡略化の対象から一部除外し、支持層と外皮の変位を対応させた。
2. [境界での折れ](fold.csv)はFの8条件。出幅を抑えた時に支持層裏側の移動を増やした。[再試験](corners.csv)は2体 ×（基準1＋単独40＋2の10乗の境界1,024）。外皮の自己交差、骨と胸筋、胸筋と支持、支持の自己交差、胸筋・支持と外皮の交差は対象領域で0。外皮は高さ720〜1620 mm・左右310 mm内に頂点がある面、骨は前面周辺、筋は指定8経路、支持は追加した左右の領域。頂点を共有する面の組は除く。連続範囲すべての検証ではない。
3. [旧版の腕上げ](raise-before.csv)では88姿勢中56姿勢で胸筋が外皮に達した。両端を保って途中の2列を[肩帯に再配分](../src/girdle.py)。[新しい腕上げ](raise-after.csv)では基準・複合、近遠、両者の挙上11段階で全身外皮、胸筋と皮膚・骨・支持、胸の支持と皮膚の交差0。複合はゲームで使用した10項目の設定を使用し、修正後は既知の試験例に含める。[再変換の比較](equivalence.log)で各体の胸筋160頂点の重みのみが変更されたことを確認し、安静形態の境界、[1,512件の配分](regional.csv)、[基準体の244姿勢](motion.log)の結果を引き継いだ。
4. [最初の髪の失敗](hair-failure.csv)は長髪のM、SkullとEarが−1。毛先の端点が0.330 mm内側に達した。胸前方の変化に応じて前に垂れる帯の補正を追加。次に[実機の首振り](hair-earlier.csv)の区間内13、14枚目で最大0.414 mmの再発があったため、前方移動に対する係数を1.23から1.36に調整した。頭皮の始点は固定。画面の角度だけでは区別できないため、毛束の面と外皮で判定する。
5. [基準体](hair-base.csv)と[胸部上限](hair-large.csv)各432条件、[P2.14の入力列](hair-replay.csv)と[P2.19の入力列](hair-win.csv)各2,592時点で検査した。P2.19で実際に操作した条件は両者の長髪・小さい頭部・近遠・各72枚。残りは同じ運動の別髪型・頭部での計算による再生。毛根直後の接続区間を除く帯と下地で体表との交差0。毛束同士、すべての体型、風や物理による落下、腕の複合動作中の干渉を保証しない。写実寄りの髪として必要な密度、根元、艶と長髪の自然な流れは未達。

## 再現

[固定成果物](https://github.com/mereep11001zzz-sketch/livs/tree/bd0052d8f20be72c423c39b89ae884fdf5a746ff/game/p2)を別の作業先へ取得。リポジトリ直下のPowerShellで実行する。Godot 4.5.1.stable.official.f62fdbde1と同版Windows releaseテンプレート、Blender 4.4、Python 3.12、NumPy、Pillow、FFmpeg 7.1を使用。$godot と $ffmpeg は各実行ファイルの絶対パス。再書き出しは検証ソースで行う。Gitで管理したゲーム用の入力が一致していることを確認し、出力は空の新規試験先を使う。

```powershell
$g=(Resolve-Path game/p2).Path
python "$g/thorax/audit.py" $ffmpeg
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/thorax/sections.py" -- ../sections.csv
if ((Get-FileHash ../sections.csv).Hash -ne (Get-FileHash "$g/thorax/sections.csv").Hash) {throw "section table"}
python "$g/build.py" --godot $godot --out ../export19
```

audit は取得した成果物を検査し、再出力したZIPは別マニフェストで照合する。同じ原本から作るゲーム用データ12点の照合結果を[再取得記録](../evidence/thorax19/retrieval.log)に保存した。ZIPやPCKの再生成時のバイト一致は保証しない。

### 検査用データ

```powershell
$s=(New-Item -ItemType Directory ../stage19).FullName
Copy-Item "$g/app/*" $s -Exclude *.bin,*.uid,*.import,.godot
foreach ($m in 'Adults','Forearm','Growth') {
  blender --factory-startup -b -Y "$g/master/$m.blend" --python-exit-code 1 --python "$g/src/bake.py" -- $s
}
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/src/correct.py" -- $s
foreach ($m in 'Hair','Oral') {
  $script=$m.ToLower()+'_bake.py'
  blender --factory-startup -b -Y "$g/master/$m.blend" --python-exit-code 1 --python "$g/src/$script" -- $s
}
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/thorax/layers.py" -- $s
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/thorax/sweep.py" -- $s ../corners.csv
$env:LIVS_THORAX_OUT=(New-Item -ItemType Directory ../raise19).FullName
& $godot --headless --path $s -s "$g/thorax/raise.gd" --quit-after 40
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/thorax/raise.py" -- $s $env:LIVS_THORAX_OUT ../raise.csv
```

[全身](../motion/README.md)と[部位別](../volume/README.md)は $scratch=$s としてそれぞれの計測手順を使用する。correct.py は変換直後の4体に一度だけ適用する。途中で片方の原本だけを試作した際、既に補正済みの専用前腕への重複適用を検出して停止した。最終ビルドは全原本を新しい作業先で変換。比較には `python game/p2/thorax/equivalence.py <P2.18の変換先> <P2.19の変換先>` を使う。

### Windowsと頭髪

[隔離手順](../REPRODUCE.md)に従いDの使い捨て領域で新旧全5ファイルとリンクを照合し一括で入れ替える。$link と $exe は専用リンクと専用パス。常設先・本人の設定には触れない。試験ごとに空の作業先で game/p0/tests/cursors.py を使い、[画面操作前](../evidence/thorax19/before.png)と[終了後](../evidence/thorax19/after.png)に標準矢印とI字両方を白黒背景の実描画で確認。未確認・異常なら画面操作せず補助ポインターは維持。

```powershell
foreach ($mode in 'bench','thorax','restore') {
  python "$g/play_win.py" $link $exe P2.19 "../runs19/body/$mode" --suite $mode
}
foreach ($mode in 'full','restore') {
  python "$g/play_win.py" $link $exe P2.19 "../runs19/$mode" --suite $mode
}
```

新規収録時だけ別コピーの空の evidence/thorax19 に before.png と after.png を置き、dist に新規マニフェストを置く。`python game/p2/thorax/collect.py ../runs19 $ffmpeg $s`。30 fps、無音。操作区間の末尾からメッシュ配列と静止画を採取し、頭部回転と髪の遅れは毎フレーム記録した。

```powershell
$h=(Join-Path (Split-Path $s) 'groom-study')
Copy-Item -Recurse $s $h
python "$g/groom/instrument.py" $h
foreach ($test in 'base','large','replay','win') {
  $env:LIVS_CHEST_TRACE=if ($test -eq 'win') {'1'} else {'0'}
  $env:LIVS_CHEST_STRESS=if ($test -in 'large','win') {'1'} else {'0'}
  $env:LIVS_REPLAY=if ($test -eq 'win') {"$g/evidence/thorax19/thorax-run.jsonl"} elseif ($test -eq 'replay') {"$g/evidence/face14/groom-run.jsonl"} else {''}
  $env:LIVS_GROOM_OUT=(New-Item -ItemType Directory "../hair19-$test").FullName
  & $godot --headless --path $h -s "$g/groom/capture.gd" --quit-after 50
  $opt=@()
  if ($env:LIVS_REPLAY) {$opt+=@('--replay')}
  blender --factory-startup -b -Y --python-exit-code 1 --python "$g/groom/intersect.py" -- @opt $env:LIVS_GROOM_OUT "../hair19-$test.csv"
}
```

### 編集原本の生成履歴

通常の編集と再出力には保存した5原本を直接使う。H06の形状変更自体を再現する場合のみ、$prev にP2.16の game/p2 を設定する。P2.19へ重ねて適用すると変形が二重になる。

```powershell
$initial=(New-Item -ItemType Directory ../chest-edit).FullName
$final=(New-Item -ItemType Directory ../shoulder-edit).FullName
foreach ($m in 'Adults','Forearm') {
  blender --factory-startup -b -Y "$prev/master/$m.blend" --python-exit-code 1 --python "$g/src/thorax.py" -- "$initial/$m.blend"
}
blender --factory-startup -b -Y "$initial/Adults.blend" --python-exit-code 1 --python "$g/src/girdle.py" -- "$final/Adults.blend"
Copy-Item "$initial/Forearm.blend" $final
```
