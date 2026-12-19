# H02・H03 体節と幅の検査

開始時の codex/hl-00-review と作業ツリーは fa3ef318e3ddf8d17782b442066efe708ea5b541 で一致し未コミット変更なし。[P2.19保存点](https://github.com/mereep11001zzz-sketch/livs/tree/fa3ef318e3ddf8d17782b442066efe708ea5b541/game/p2)を対照にする。P2起点 bb2e74f66a2e0e174a323995937794d650efd16d。既存成人の男女と専用前腕が対象。成長計測用の表示を年齢別原本の合格に使わない。

### 測定前の取り決め

[旧版で値を渡した結果](before.log)は個体、入力、全高、最大頂点変位、肩から肘、肘から手首、膝高、足首高の順で単位はmm。UIにない値も直接渡して対照を作った。P2.19は上腕・前腕の入力や手首・足首の太さが変形に使われず、肩幅を変えると左右の上腕が平行移動した。全高は裸足で床から外皮最高点まで、支点はモデルに定義した骨の始点。医学的な骨長や人口平均には換算しない。

- H02。全高と体節の交換を区別。頭、首、胸郭、胴、骨盤、大腿、下腿の間で長さを移した時の安静全高差は同一LODで1 mm以内とする。規格化した操作値ごとに増減する相手を明記。上腕と前腕は各関節間の距離で独立に測る。肩幅変更で腕の長さ、骨盤幅変更で脚の長さが0.1 mmを超えて変わったら失敗。
- H03。手首・足首は関節の近くで骨軸に垂直な断面の周長を比較。遠位の指や足先を太さの入力で動かさない。胸郭は[内部断面の前回検査](../thorax/README.md)を使用し、頭蓋・骨盤の幅と奥行きは別々に操作する。
- 基準、±0.5と±1、複合、境界、補正に使わない例を区別。安静と入力時の両方で、近景と軽量の外皮、肩と腰の支点、支持足の床差、他個体の不変性を測る。接地は[既定の2 mm](../PROTOCOL.md)、握りは両側の指腹各6 mm²以上、符号付き隙間±2 mm以内、固定小物への貫通0。腕が届かない場合は運搬を拒否し、届いた条件とは分ける。
- Windowsでは同一試験先の一式を入れ替えて形態を編集し、歩行・しゃがみ・把持と別プロセスでの復元を試す。実行パス、ビルドID、ファイルのハッシュを確認。画面操作前後に標準矢印とI字を実描画で確認。常設先と本人のセーブは使用しない。

### 参照記録

- [OpenSim 3.3 How Scaling Works](https://opensimconfluence.atlassian.net/wiki/spaces/OpenSim33/pages/53674051)（Jennifer Hicks、2018-06-27）の係数計算と部位別の適用。骨の長さ、関節位置、筋の付着と表示形状を分け、同一姿勢での差を取る。H02・H03。質量の推定には使用しない。
- [Standards for anthropometry assessment、第4版第4章](https://www.researchgate.net/publication/328150335_Standards_for_anthropometry_assessment_Chapter_4_in_Kinanthropometry_and_Exercise_Physiology_4th_ed_pp_68-137) の図4.53、4.60〜62の測定説明。上腕と前腕の区間を分け、手首と足首には軸に沿った幅とは別に断面の周長を使う。ここでの基準点はゲームの骨と皮膚による近似で、実験参加者の人体計測点とは違う。
- [Godot 4.5 Skeleton3D](https://docs.godotengine.org/en/4.5/classes/class_skeleton3d.html) の set_bone_rest、reset_bone_poses、create_skin_from_rest_transforms、get_bone_global_pose。個別の静止姿勢と一時姿勢を別にし、世界座標で関節と接触点を照合。P2-02、03、04。
- 以上は参照のみ。本文・図・モデルや実装の複製は同梱しない。既存モデルの利用条件は[資料台帳](../PROTOCOL.md)参照。

- [In vivo 3D kinematics of normal forearms、2010、PMID 20696507](https://europepmc.org/article/MED/20696507)の抄録。橈骨と尺骨の相対運動を手首だけで処理しないため、肘に近い頂点を残して前腕の遠位ほど回旋を増やす。男性対象の値を女性側へ転用せず、角度や解剖形状の再現を主張しない。H02・P2-03、参照のみ。
- [Godot Camera3D 4.5](https://docs.godotengine.org/en/4.5/classes/class_camera3d.html) の unproject_position と is_position_behind。Mで実カメラに最終支点を投影。H02、参照のみ。

### 変更点と中間検査

[segments.py](../src/segments.py) はP2.19の成人と前腕原本を一度だけ加工する。出力の形態キーと segment_offsets を原本に保存。書き出し時に [bake.py](../src/bake.py) で簡略化後の頂点上に変位場の差を戻し、接触部の面を保護。前腕に回旋補助骨を追加し、手首までの17〜84%で重みを滑らかに移す。腕の長さは元の支点間で計算。ゲームの [actor.gd](../app/actor.gd) で基準姿勢を更新し、各個体のスキンを作り直す。

| +1の操作 | 主な変化、単位 mm | 対になる変化 |
|---|---|---|
| HeadHeight / NeckLength | 頭 +14 / 首 +12 | 胸郭区間 −14 / −12 |
| ThoraxLength | 胸郭 +18 | 胴 −18 |
| TrunkLength / PelvicHeight | 胴 +22 / 骨盤 +12 | 大腿と下腿をそれぞれ −11 / −6 |
| Femur / Shin | 大腿 +34 / 下腿 +22 | 下腿 −34 / 胴 −22 |
| UpperArm / Forearm | M +25 / +22、F +20 / +18 | 肘と手、または手のみ移動 |
| Shoulders / Pelvis | 両側支点間で M +62 / +36、F +52 / +34 | 各側の腕または脚の長さを保持 |
| Wrist / Ankle | 手首・足首の太さ | 指先・つま先を維持。手首の負方向は交差を避けるため係数0.58 |
| Skull / SkullDepth、Pelvis / PelvisDepth | 幅と前後径を別々に調整 | 頭の高さは HeadHeight。旧保存形式のSkullは奥行きにも引継ぎ |
| Height | 鉛直方向 +10% | 全高を変える。斜めの腕などの実長も変化する |

[初回の到達試験](reach-before.csv)では最短の腕と高身長を組み合わせたときに小物との貫通が発生。目標に届かない個体は閉じる手順へ進めない。[旧変形](travel-before.csv)では588姿勢の38件で交差。[前腕を一括で回旋](travel-rigid.csv)すると肘に交差が増加。新しい分布と簡略化後の再評価を[同じ588姿勢](travel.csv)で再試験。隣接頂点を共有しない三角形のBVH交差を計測する。面の圧縮や隣接面の折り返し、サンプル間を保証しない。

### 検査結果と限界

- [680件の安静計測](after.csv)は M・F と右前腕専用版 MX・FX、各2段階、各85条件。基準1、19項目の−1、−0.5、0.5、1、複合6、到達境界2。Heightを変える条件以外の最大高低差0.0606 mm、非隣接面の交差0。外皮の最高点を使い、髪は含まない。腕の短い8件を除く672件で指腹の小さい側の最小接触面積54.39 mm²、最大絶対隙間0.00036 mm。各条件で接近から運搬まで21時点の抜き取り。最短の8件は未把持が期待値。
- [断面計測](metrics.py)は手首支点から肘へ17 mm、足首支点から膝へ20 mm。三角形と平面の交線の全長を足し、交点の奇数出現を監視。近景で下限・基準・上限の手首は M 157.2 / 169.9 / 191.7、F 145.7 / 157.5 / 177.8 mm。足首は M 188.6 / 221.8 / 255.1、F 130.2 / 153.2 / 176.1 mm。支点の移動に伴って切断位置の形状も変わる。頭部と骨盤の幅と前後径は測定帯の外接幅。
- [通常の頭部](groom.csv)・[胸部拡大](groom-wide.csv)で、各432件の毛幹と裏面の交差0。頭蓋幅・奥行き・耳を同時に−1、0、1とする限定条件。固定部の交差は binding_pairs に分離。独立した比率の全組合せ、透過のちらつきや写実性の判定は残る。
- P2.20は[保存直後](../evidence/measure20/saved.jpg)と[再起動時](../evidence/measure20/restart.jpg)が不一致。[JSONの数値仕様](https://docs.godotengine.org/en/4.5/classes/class_json.html)を参照し、[読み取り対照](../evidence/measure20/schema.log)で正しい版まで弾くことを確認。P2.21では有限な整数値の確認後に版番号を整数で照合。[再試験](schema-fixed.log)で2・3を受理し、2.5、4、文字列、null を拒否。P2-04、仕様参照のみ。失敗版は[ビルド記録](../evidence/measure20/failed-manifest.json)とソースを保存した。
- [Win64の再計測](real.csv)は操作段階末尾の座標。世界座標の頂点列は[world.npz](../evidence/measure21/world.npz)にSHA-256をキーとして保存。表示層を替えた場面も皮膚を計測。骨・筋・支持物の表面検査には使用しない。[画像と時点の対応](../evidence/measure21/body-stills.json)は動画の先頭を0とし、画像名に seg- を付ける。支点の確認には正面11場面の左右の肩・肘・手首と股・膝・足首、計264点の投影先で画像の色も照合する。
- 再調査は2026-12-20 JST。検索・照合の項目は OpenSim How Scaling Works、anthropometry wrist girth ankle girth、forearm pronation in vivo 3D kinematics、Godot 4.5 Skeleton3D / Camera3D / JSON。前腕の剛体回旋案は肘の交差が増えたため見送った。人の平均寸法の推定や診療目的の評価には使わない。

### 再現

Blender 4.4.0、Godot 4.5.1 stable と同版のテンプレート、Python 3.12、NumPy、Pillow、FFmpeg を使った。以下はリポジトリ直下で専用の空作業先を指定したPowerShell。ビルドはソース `6db6e86d81229398e987d0e06362c2a0001dbdde` で行い、監査は証拠を含むコミットで行う。Godotはコンソール版。エクスポートの再生成時はその回の版情報と比較する。

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$g = (Resolve-Path game/p2).Path
$work = (New-Item -ItemType Directory 'p2-local-check').FullName
$stage = "$work/stage"
Copy-Item -Recurse "$g/app" $stage
foreach ($m in 'Adults','Forearm','Growth') {
  blender --factory-startup -b -Y "$g/master/$m.blend" --python-exit-code 1 --python "$g/src/bake.py" -- $stage
}
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/src/correct.py" -- $stage
foreach ($m in 'Hair','Oral') {
  $script = $m.ToLowerInvariant() + '_bake.py'
  blender --factory-startup -b -Y "$g/master/$m.blend" --python-exit-code 1 --python "$g/src/$script" -- $stage
}
$env:LIVS_MEASURE = (New-Item -ItemType Directory "$work/static").FullName
$env:LIVS_MEASURE_QUICK = '0'
$env:LIVS_TRAVEL = (New-Item -ItemType Directory "$work/moving").FullName
$env:LIVS_PROFILE_TEST = (New-Item -ItemType Directory "$work/profile/capture").FullName.Replace('\','/')
foreach ($test in 'profile','scan','travel') {
  & $godot --headless --path $stage -s "$g/measure/$test.gd" --quit-after 100
}
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/measure/metrics.py" -- $stage $env:LIVS_MEASURE "$work/after.csv"
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/measure/travel.py" -- $stage $env:LIVS_TRAVEL "$work/travel.csv"
python "$g/build.py" --godot $godot --out "$work/export"
```

P2.19から形態キーを作り直す場合だけ、旧版の Adults.blend、Forearm.blend のそれぞれに対し `blender --factory-startup -b -Y <旧原本> --python-exit-code 1 --python game/p2/src/segments.py -- <別ディレクトリの同名ファイル>` を使う。現原本に二重適用しない。髪は[手順](../groom/REPRODUCE.md)に従い作業コピーで instrument.py を実行し、LIVS_CHEST_STRESS を0と1に切り替えて capture.gd と intersect.py で再検査する。

- 実機の133件には顔・耳・手の寄り16件を含む。これらの画面では比較点を合わせるため人物が上下に移動する。最初の監査は寄りにも床判定を適用したため失敗した。再計測では全高を Y の最大値と最小値の差とし、floor列に表示時の最小Yを残した。共通の床を使う117件で外皮の最低点を検証し、寄りの16件では接地を判定しない。全133件で非隣接面の交差0。手の形と手首の曲げ方、股関節の圧縮、層間の厚みは引き続き確認が必要。

### Windowsでの再試験と証拠

Dの試験専用フォルダーで旧版5ファイルとリンクのハッシュを照合。隣に新版ZIPを展開し5ファイルを検査後、終了済みの旧版を退避しフォルダーを入れ替えた。実行した場所は `D:\LIVS-P2-bb2e74f\trial\Playtest\LIVS.exe`。常設先には置かない。各実行群の前後に [cursors.py](../../p0/tests/cursors.py) を別作業先で実行し、[前](../evidence/measure21/before.png)・[後](../evidence/measure21/after.png) の矢印と文字カーソルを目視し、既存の正常描画と照合。異常や未確認の場合は画面操作しない。補助ポインターは停止しない。

許可済み専用リンクを $link、検証EXEを $exe、空の記録先を $run とした。自動試験用の保存先は各記録先の親。下の2群で保存を分け、本人の設定を使わない。F12とEscは対象ウィンドウへ送信し、動作はテスト内で入力イベントを通した。本人による試遊は未確認。

```powershell
foreach ($s in 'bench','measure','restore') {
  python "$g/play_win.py" $link $exe P2.21 "$run/body/$s" --suite $s
}
foreach ($s in 'full','restore') {
  python "$g/play_win.py" $link $exe P2.21 "$run/$s" --suite $s
}
```

作成時は証拠の作業コピーで `python game/p2/measure/collect.py <記録先> <ffmpeg> <stage>` を実行。既存の動画がある場合は上書きしない。取得した証拠を確認する場合は次を実行。後者はゲームを起動せず、ZIP・画像・動画・計測ログを再検算する。

```powershell
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/measure/runtime.py" -- "$work/real.csv"
python "$g/measure/audit.py" ffmpeg
```
