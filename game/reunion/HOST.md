# LIVS 再会試遊の Godot 側

Godot 4.5.1 stable（f62fdbde1）の GL Compatibility を使用。P2.57b の検証室と従来の保存場所は変更しない。P2 と同じ Windows Desktop、x86_64、独立した PCK、リソース変更なしの経路で書き出す。起動画面右上の版は `build.gd` の `Build.ID`。

## 試す手順

1. ZIPを空の試験フォルダに展開し、同じフォルダにある `LIVS.exe` と `LIVS.pck` を組にして起動する。最初は数字キーか画面のボタンで操作するリヴを選ぶ。
2. 最初の視点のまま、M01 なら D、F01 なら A で相手に少し近づく。「出会った」が出たら W で黄色い布に向かう。
3. 建物の角を越えたら D で右の道へ入る。「ここで少し待つ」と出るまで進み、相手が道の先に着くのを待つ。H で履歴を確認できる。
4. A で角まで戻り、S で元の場所を通り過ぎる。相手は青い布のそばにいる。再会したら H を押し、出発・到着・再会の時刻と個体 ID を確認する。
5. F10 で保存し、Esc で終了する。もう一度起動し、H で履歴が残っていることを確認してから Enter で続ける。開始前は世界時間を進めない。

| 操作 | 入力 |
|---|---|
| 男性 M01 / 女性 F01 を選ぶ | 1 / 2 または起動画面のボタン |
| 操作を交替する | Tab または 1 / 2 |
| カメラに対して歩く、向きを変える | WASD または矢印キー。離すと停止 |
| 視点・距離を変える | 右ドラッグ、Q / E、ホイール |
| 最初の視点方向に戻す | Space |
| 履歴を開閉する | H。過去の記録は PageUp / PageDown またはホイール |
| ゲーム内の足音を切り替える | M |
| 保存する | F10 |
| 保存して終了する | Esc またはウィンドウを閉じる |
| 保存時の個体から再開する | 起動画面で Enter |

## データの流れ

- `core/world.gd` が 60 Hz で全個体の意図を返す。`host/walker.gd` は半径 0.33 m のカプセルで衝突を解決し、実座標・進行の阻害・接地結果を同じ tick 内で中核へ戻す。押し戻しを歩行扱いしないため、中核が非歩行とした tick の視覚用移動量は 0。
- `actors/liv.gd` の `setup(id)`、`animate_step(delta, travel, facing, grounded)` を使用。モデルは +Z 前、Y 上。足音は俳優の `footfall(side)` に応じて再生する短い雑音の効果音。別音源は使用せず、再生位置によって減衰する。M が切り替えるのはゲーム内の足音だけ。
- `lane/` は道、建物、遮蔽物、植生、布、木、石の手続き生成。背景は試験用。カメラ専用の境界と歩行の衝突は別レイヤー。接地位置は平坦な床の y=0 を基準にし、敷石上面は床から 0.5〜3 mm 下に置く。
- `host/metrics.gd` は中核更新・衝突処理・姿勢適用をマイクロ秒/step で計測する。描画はビューポートの CPU と GPU をミリ秒/frame で個別に記録する。計測できない描画時間は null。値にフレーム待ちや録画ファイルの符号化時間は含めない。
- `host/store.gd` は `%APPDATA%\LIVS-Reunion01\progress.json` に外側の形式番号 `format=1`、中核の全状態 `world`、カメラ `camera`、足音設定 `sound` を保存する。書き込み前に別起動による変更を照合する。新規データは .tmp を読戻し検証し、以前のファイルを .bak に退避して差し替える。破損時は正常な世代を探す。全世代の読取りに失敗した場合は上書きを止め、画面に案内を出す。

## 統合試験

`--` の後の引数がゲーム側の引数。試験は `--slot=` で未使用の英数字名を選び、再開と復元では同名を使う。試験データは `%APPDATA%\LIVS-Reunion01\tests\<名前>\` に分離する。`--dummy` も `--slot` が必要な開発時の代理表示専用で、画面と記録に明示する。通常のリリースでは実モデルがなければ起動試験を失敗させる。

```powershell
.\LIVS.exe -- --test=trace-M01 --slot=trialM --shots
.\LIVS.exe -- --test=restore --slot=trialM
.\LIVS.exe -- --test=trace-F01 --slot=trialF --shots
.\LIVS.exe -- --test=restore --slot=trialF
.\LIVS.exe -- --test=controls --slot=trialKeys
.\LIVS.exe -- --test=camera --slot=trialCamera
```

上の各プロセスの終了を待って次へ進む。両方の `trace.json` には初期状態、全命令、19 箇所の状態と両者の全 tick の床高さの最大偏差、各イベントでの遮蔽、計測値を記録する。`restore.json` は次の起動の最初に読んだ状態。通常の通し試験に加え、`pause-M01` → `resume-M01` → `restore` を一つの新規スロットで順に実行すると、相手が角の向こうを歩いている tick 840 で保存し、別プロセスで同じ命令列を完走できる。F01 も同様。

`controls` は Godot の入力イベントを注入して選択・交替・歩行・旋回・停止・左右の壁・カメラ・履歴・足音切替・保存・終了を検査する。`camera` は道上 13 地点で各 36 方位から既定ズームの画角と障害物を調べる。これらは自動検査で、本人の試遊は別途判定する。

`exit-M01` と `exit-F01` は描画中の開始画面にマウスボタンイベントを送り、一歩目の音が鳴ったときに Esc を押す。終了直前の `exit.json`、自動保存の `progress.json`、次回起動時の `restore.json` を照合する。終了処理では先に世界を固定して保存し、再生中や発音直後の音があれば停止要求を処理する時間を確保する。この間は世界を進めない。

独立した保存・効果音データ検査と、共通シナリオの照合には、同じソースの Godot プロジェクトで次を実行する。

```powershell
& $Godot --headless --path game/reunion --script res://tests/host/store_test.gd
$folder = "$env:APPDATA\LIVS-Reunion01\tests\trialM"
& $Godot --headless --path game/reunion --script res://tests/world/run.gd -- "--trace=$folder\trace.json" "--restore=$folder\restore.json" "--expect-build=$BuildId" --expect-models
```

`$Godot` には使用した Godot 実行ファイル、`$BuildId` には画面と一致する版を入れる。F01 も別スロットを指定して照合する。補助画像はログと同じスロット内に出力する。

## 原本とゲームのつなぎ方

モデル本体、比較用の絵、録画は非公開。専用のソース ZIP には両 GLB と取込設定を含める。展開した場合は `game/reunion/project.godot` を Godot 4.5.1 で開く。公開コードの検査だけなら、アートなしで下記の中核テストを実行できる。GLB を手元で入れ替えるときは `assets/M01.glb` と `assets/F01.glb` を配置し、インポート前に `python tools/prepare_models.py` を実行する。

- 床を y=0 とし、前は +Z。両者とも Hips を根に持つ 51 ボーン。Body は全身の連続面で、まぶたは HalfLid と Blink で変形する。試遊では Top と Shorts を表示する。衣装・下着・髪の比較は Blender 原本で行う。
- Idle、Start、Walk、Stop の切替は `motion/stride.gd` にある。大腿骨・下腿骨の実長と移動速度から一歩の長さを算出。衝突を解決した移動量で次の着地までの位相を進め、荷重足の位置を床上に保つ。踏み出し、方向転換、減速には別の踏み替えを使う。ゲームの移動量は常に Walker が受け取った接触結果で決まる。
- Blender 上の 4 アクションは同じ処理の直進例を編集用に記録したもの。60 fps の整数フレームに合わせて周期とつなぎ目を調整してある。GLB は中立姿勢で読み込み、ゲーム側が入力・衝突に合わせて毎回の姿勢を求める。

## 動作の再検査

以下は `game/reunion` からの実行例。出力用の `$Report`、展開したプレイヤーのパス `$Exe`、新規のスロット名を用意する。Python は 3.10 以降、変形後の足裏とボーンの照合には NumPy を使う。中核単体では Python 標準ライブラリと Godot の GDScript ランタイムだけを使い、ゲームシーン・モデル・物理を読み込まない。

```powershell
python tests/world/verify.py --godot $Godot --soak --out "$Report/world.json"
& $Godot --headless --path . --script res://tests/motion/sample.gd -- "$Report/actions"
$Slots = "$env:APPDATA/LIVS-Reunion01/tests"
function Invoke-LivsTrial([string[]] $Options) {
    $process = Start-Process -FilePath $Exe -ArgumentList $Options -Wait -PassThru
    if ($process.ExitCode -ne 0) { throw "LIVS exit $($process.ExitCode)" }
}
Invoke-LivsTrial @('--fixed-fps','60','--','--test=trace-M01','--slot=trace01','--shots')
Invoke-LivsTrial @('--','--test=restore','--slot=trace01')
python tests/world/verify.py --godot $Godot --slot "$Slots/trace01" --expect-build $BuildId --expect-models --out "$Report/reference.json"
Invoke-LivsTrial @('--fixed-fps','60','--','--director=ui-meet-M01','--slot=meet01','--shots','--poses')
Invoke-LivsTrial @('--fixed-fps','60','--','--director=ui-reload','--slot=meet01','--shots')
python tools/check_reunion.py M01 "$Slots/meet01" "$Slots/trace01" "$Report/reference.json" "$Report/ui.json"
Invoke-LivsTrial @('--fixed-fps','60','--','--director=walk-M01','--slot=feet01','--shots','--poses')
python tools/check_soles.py assets/M01.glb "$Slots/feet01/walk-M01.json" "$Report/feet.json"
```

M01 を F01 に替え、新規スロットを用意して同じ試験を行う。入力試験では `--director=ui-pair` で交替と視点操作を追加確認できる。`--write-movie` と空白のない AVI 出力先を `--` の前に入れると、同じ EXE のフレームを固定レートで記録する。録画の所要時間は通常描画の速度評価には使わない。

`--poses` を付けると両者のボーン姿勢を毎 tick に独立ファイルに記録する。カメラや表示範囲にかかわらず、JSON の bones 配列の順にワールド変換を 3 行 4 列、行優先、little endian float32 で書き出す。私用の形状検査で得た比較先があるときは `python tools/compare_poses.py "$Slots/feet01" walk-M01 $ProbeFolder "$Report/poses.json"` で位置と基底の差を調べられる。形状検査の姿勢との照合と、中核とゲームの異なる物理条件の照合は別の検査である。

## 配布版の再構築

レビュー枝の固定コミットをチェックアウトし、同じ Godot と Windows 用正規テンプレートを用意する。リポジトリ直下で次を実行する。`$Models` は手元の両 GLB を置いた場所、`$FreshOutput` は未作成の出力先。スクリプトはコミットの対象ファイルだけを取得し、GLB のハッシュと配布内容を記録する。ビルド結果は私用として扱い、公開枝に入れない。

```powershell
python game/reunion/tools/package.py --godot $Godot --models $Models --out $FreshOutput --commit HEAD
```
