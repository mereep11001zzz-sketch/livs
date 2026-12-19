# 肩から前腕の断面と筋の経路

開始時のレビュー枝 codex/hl-00-review と作業コピーは [343ad15](https://github.com/mereep11001zzz-sketch/livs/tree/343ad155e02a4071e432c8e298f4caafc3a6d9ca/game/p2) で一致。未コミットの変更なし。対象はP2-01・02・03・06、H02〜05。旧版の[肘と指の検査](../elbow/README.md)を維持する。

## P2.23での対照

[cut.py](cut.py) と [測定値](before.csv)。男女と左右それぞれ、肩から肘、肘から手首を結ぶ線の30・40・50・60・70%の位置で軸に直交する面を作る。面上で軸から48方向に線を伸ばし、外皮との最初の交点と、対象区間の骨・筋・支持の125 mm以内の最遠の交点を比較する。各組織の三角形は区間の主な重みが対応するものに絞る。外皮より0.1 mm以上外に出る方向を記録。メッシュ全体の交差数や人の統計ではない。

| 左右の合計 | 方向 | 骨が外 | 筋が外 | 支持層に当たった方向 |
|---|---:|---:|---:|---:|
| 上腕 | 960 | 12 | 414 | 884 |
| 前腕 | 960 | 32 | 574 | 0 |

同じ静止条件で骨・筋・支持が外に出る方向0を目標とする。支持層の欠落は別に検査する。基準、単独入力、複合、近景・軽量と運動を区別する。筋量によって無関係な指・反対の個体・骨長を動かさない。体表と組織の交差のほか、組織間の隙間や重なりも残す。比較断面だけで全身の成立とは判定しない。

## 資料と適用

2026-12-20 JST。上腕と前腕の付着、前後の筋区画を deltoid tuberosity、biceps、triceps olecranon、forearm compartments で照合。[BCcampus・Unit 15、Muscle Anatomy and Movement 第2版](https://pressbooks.bccampus.ca/dcbiol110311092nded/chapter/unit-15-muscle-anatomy-and-movement/) の図14と表5、図15と表6の説明。三角筋の上腕への収束、上腕二頭筋の前面から橈骨側、上腕三頭筋の後面から尺骨側への区別を検査する。利用は記述参照のみ。図版、文章、外部データやコードは同梱しない。NCBI Bookshelf の一部ページは確認画面のため根拠に含めなかった。男女は[前段で確認した別標本と別原本](../PROTOCOL.md)をもとに個別に調整。寸法はLIVSの編集用の値。


## P2.24　編集と再取り込み

成人男女の [Adults.blend](../master/Adults.blend) で SkinM/F・StructureM/F・MuscleM/F・SupportM/F を分離。隠れた物体はBlenderのアウトライナーで表示する。上腕は男女別に骨と外周の中心位置を11点、前腕も11点で設定。肩と肘に向かう筋束は端の16頂点を別の骨に追従させる。上腕骨、橈骨、尺骨の計3本、上腕7群と前腕4群、皮下組織の内外面を片腕ごとに追加。旧版の腕の代理形状は取り除いた。筋の起始・停止は近似。前腕の回内外は従来の補助骨の重みを使い、橈骨と尺骨の正しい交差運動は未達。

[生成コード](../src/arm.py) は旧版から一度だけ適用。既存の皮膚と関節をもとに内部を合わせた段階。骨格、筋腱、脂肪から全身の皮膚を生成する条件は未達。肘の姿勢補正と新規の筋量は別のシェイプキー。X用の[専用前腕](../master/Forearm.blend)は皮膚形状の変更だけを引き継ぐ。基準体とXで同じキーを使う。局所変更の対象と試験は次の通り。

| 操作 | 変える形状 | 固定と検査 |
|---|---|---|
| Biceps・Triceps | 上腕の前側・後側の筋腹、支持と外皮 | 肩と肘の支点、骨の形、指と他個体を維持。前後の半径を別々に測る |
| Flexors・Extensors | 前腕の屈筋側・伸筋側を局所的に変える | 肘と手首、手指を維持。前腕中央の内外の半径を別々に測る |
| Deltoid | 肩の外側、上腕近位 | 上腕骨の形を固定し、体表との交差を検査 |
| Fat・ArmShare | 皮下の外面と外皮 | 筋の頂点と支点を維持。筋力や握力は連動させない |
| F・N | 左上腕34%・56%と左前腕45%の断面、近遠切替 | 軸と垂直な面、前が上、外側が右。1目盛20 mm。支持・骨・筋は比較用の共通解像度。Fは安静時の断面に固定 |

[断面表示](../app/arm_chart.gd)はゲーム内メッシュの三角形と平面が交わる辺を共有インデックスでつなぐ。開いた線や表示域外の断面は塗らない。支持の中空部を引き、その上に筋、骨を重ねる。組織が重なる場合は手前の色が優先されるため数値検査を併用。通常の皮膚表示中は内部の形状更新を保留し、Lまたは断面を開いた時に反映。支持層の補正は近景の皮膚上の3頂点から配分し、腕上げと把持の補正を共有。姿勢ごとの支持層の法線再計算は未実装。

### 同条件での再試験

リポジトリ直下からPowerShellで実行。Python 3.12、NumPy、Pillow、Blender 4.4.0、Godot 4.5.1 stable、同版Windowsテンプレート、動画検査にはffmpeg。出力先は空の検査用ディレクトリを使う。下の処理は既存のサンプルや常設版を上書きしない。

```powershell
$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $true
$g = "game/p2"
$godot = "godot"
$root = (New-Item -ItemType Directory out-arm24).FullName
$stage = (New-Item -ItemType Directory "$root/stage").FullName
$env:LIVS_ARM = (New-Item -ItemType Directory "$root/samples").FullName
Copy-Item "$g/app/*" $stage -Exclude .godot,*.uid,*.import
foreach ($m in "Adults","Forearm","Growth") {
    blender --factory-startup -b -Y "$g/master/$m.blend" --python-exit-code 1 --python "$g/src/bake.py" -- $stage
}
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/src/correct.py" -- $stage
foreach ($m in "Hair","Oral") {
    $name = $m.ToLowerInvariant()
    blender --factory-startup -b -Y "$g/master/$m.blend" --python-exit-code 1 --python "$g/src/${name}_bake.py" -- $stage
}
python "$g/arm/cut.py" $stage > "$root/static.csv"
foreach ($test in "chart","sample","motion","../grip/scan","../measure/travel") {
    if ($test -eq "../measure/travel") { $env:LIVS_TRAVEL = (New-Item -ItemType Directory "$root/travel").FullName }
    & $godot --headless --path $stage -s (Resolve-Path "$g/arm/$test.gd") --quit-after 120
}
foreach ($test in "report","motion") {
    blender --factory-startup -b -Y --python-exit-code 1 --python "$g/arm/$test.py" -- $stage $env:LIVS_ARM
}
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/measure/travel.py" -- $stage $env:LIVS_TRAVEL "$root/travel.csv"
python "$g/build.py" --godot $godot --out "$root/export"
```

編集原本を旧版から再生成する場合だけ、[343ad15の原本](https://github.com/mereep11001zzz-sketch/livs/tree/343ad155e02a4071e432c8e298f4caafc3a6d9ca/game/p2/master)を別の場所に置き、各ファイルに `blender --factory-startup -b -Y 旧版/Adults.blend --python-exit-code 1 --python game/p2/src/arm.py -- 新規/Adults.blend` を実行。Forearm.blend も同様。保存済みの新しい原本に重ねて適用しない。再取り込みの照合対象は実行用データ。

### 失敗例と残る範囲

[初回の静止条件](first.csv)では肩近くの男性の支持層が外に出た。支持の上端を下げ、上腕の厚みを調整。二頭筋と上腕筋の端が交差したため橈骨側と尺骨側に分けた。[姿勢補正前](before-motion.csv)では支持層に皮膚の補正が伝わらなかった。皮膚の重みを取り込み、近遠共通の補正を追加した後も[途中の動作](intermediate-motion.csv)で男性の軽量版の三角筋・前腕、[途中の静止](intermediate.csv)で低脂肪の上腕が皮膚を通過。三角筋の深さと二頭筋の停止に向かう角度、支持層の範囲を見直した。

- [腕の再測定](after.csv)で1,920方向すべて支持層に当たり、皮膚から出た骨・筋・支持は0。筋束間と肘・肩の周囲に空隙あり。前腕の支持層は区間の22.5〜75.1%、上腕の支持層は28.1〜78.8%に限る。
- [Godot 4.5.1の静止検査](report.csv)は男女各52体型、近遠で208条件。bone・muscle・support は腕の各組織と全身の皮膚の交差三角形ペア数。selfは頂点を共有しない皮膚同士。bb・mm・ssは各内部層内、mb・sb・smは筋と骨、支持と骨、支持と筋。すべて0。交差の欠如だけでは組織の密着や内包を証明できない。
- [姿勢の再検査](motion.csv)は男女・近遠・基準と筋量脂肪最大の2形態・9姿勢で72件。Godotの最終骨変換、重み、皮膚と支持の補正から同じ局所座標系に戻して三角形を照合。各内部層と外皮の交差は0。骨同士12件、筋同士10件、筋と骨36件、支持と筋38件で交差を検出。特に女性の肘の把持と男性の腕上げが未達。次は肘の支点と前腕骨の回転、筋の停止と滑りを確認。検査対象は追加した腕の組織で、手や体幹の旧内部モデルは除外。

### Windowsでの再生と検算

[実行用の照合表](../dist/LIVS-P2.24-Win64.json)は原本5点、ゲーム用12点、Win64同梱物5点の容量とSHA-256を記録。変換前の成人と専用前腕、変換後のM・F・MX・FXと、Mの軽量頭皮の固定位置3点分のファイルがP2.23から変更された。腕周辺の簡略化を抑えると他の部位の簡略化も変わり、Mの軽量用の根元が最大約1.73 mm移動した。頭髪の編集原本に変更はない。

[前版と同じ手順](../groom/REPRODUCE.md)で変換済みの作業用コピーに instrument.py を適用。LIVS_CHEST_STRESS を 0 と 1 に設定して capture.gd と intersect.py を再実行。[通常時](groom.csv)と[胸部拡大](groom-wide.csv)で合計864件。毛根の頭皮からの距離は最大0.00013 mm。毛幹と裏面の交差は0。根元の固定領域の交差は除外し、binding_pairs に残した。頭蓋幅・奥行き・耳の設定を同時に同じ値にした試験で、写実性の判定は含まない。[体節と姿勢](travel.csv)の588件は外皮同士と小物内部への交差0、[手の回帰](grip.log)は標準と専用前腕の男女・近遠・8体型で各81段階。全64系列で失敗段階なし。

[実機試験前](../evidence/arm24/before.png)と[終了後](../evidence/arm24/after.png)に矢印とI字の実描画を白黒背景で確認。専用試験先のP2.23の全同梱物とリンクを照合し、一式を入れ替えた。Dドライブの専用試験リンクから5プロセスを起動。F12とEscは対象プロセスへの入力、試験中の比較はゲームの入力経路を自動操作。本人の試遊は未検証。補助ポインター、常設版、本人のセーブは変更していない。

同じ試験を行う場合は[専用試験先とカーソル確認](../REPRODUCE.md)を参照。標準矢印・I字の実描画が未確認・異常なら画面操作を始めない。下の `$link`、`$exe` はこの試験専用のリンクと実行ファイル、`$runs` は未使用の結果保存先。通常の保存先と分ける。終了後も実描画を確認する。

```powershell
foreach ($s in "bench","arm","restore") {
    python "$g/play_win.py" $link $exe P2.24 "$runs/body/$s" --suite $s
}
foreach ($s in "full","restore") {
    python "$g/play_win.py" $link $exe P2.24 "$runs/$s" --suite $s
}
```

[集計処理](collect.py)は新規の作業用コピーに証拠用の空フォルダーと開始・終了時のカーソル画像を用意し、`python game/p2/arm/collect.py $runs ffmpeg $stage` を実行。既存の証拠は保持する。30 fpsでゲーム内の記録フレームを順番に収録。実際のパフォーマンスは画像保存なしの独立試験で測定。保存した頂点は各ステージ終端の安静形状と姿勢反映後の筋端位置で、全フレームの外皮ではない。

[再取得した証拠の検算結果](../evidence/arm24/retrieval.log)。`python game/p2/arm/audit.py ffmpeg` で取得済みのZIP、ログ、頂点差分、保存、動画を再照合できる。Win64の再起動は行わない。1,763フレームをデコードし62枚の静止画と照合。ソースと証拠の固定コミットは[試遊版のREADME](../README.md)に記載。
