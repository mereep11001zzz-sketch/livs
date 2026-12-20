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

`--` の後の引数がゲーム側の引数。試験は `--slot=` で未使用の英数字名を選び、再開と復元では同名を使う。試験データは `%APPDATA%\LIVS-Reunion01\tests\<名前>\` に分離する。`--dummy` は開発時の代理表示専用で、画面と記録に明示する。通常のリリースでは実モデルがなければ起動試験を失敗させる。

```powershell
.\LIVS.exe -- --test=trace-M01 --slot=trialM --shots
.\LIVS.exe -- --test=restore --slot=trialM
.\LIVS.exe -- --test=trace-F01 --slot=trialF --shots
.\LIVS.exe -- --test=restore --slot=trialF
.\LIVS.exe -- --test=controls --slot=trialKeys
.\LIVS.exe -- --test=camera --slot=trialCamera
```

上の各プロセスの終了を待って次へ進む。両方の `trace.json` には初期状態、全命令、19 箇所の状態と床高さ、各イベントでの遮蔽、計測値を記録する。`restore.json` は次の起動の最初に読んだ状態。通常の通し試験に加え、`pause-M01` → `resume-M01` → `restore` を一つの新規スロットで順に実行すると、相手が角の向こうを歩いている tick 840 で保存し、別プロセスで同じ命令列を完走できる。F01 も同様。

`controls` は Godot の入力イベントを注入して選択・交替・歩行・旋回・停止・左右の壁・カメラ・履歴・足音切替・保存・終了を検査する。`camera` は道上 13 地点で各 36 方位から既定ズームの画角と障害物を調べる。これらは自動検査で、本人の試遊は別途判定する。

独立した保存・効果音データ検査と、共通シナリオの照合には、同じソースの Godot プロジェクトで次を実行する。

```powershell
& $Godot --headless --path game/reunion --script res://tests/host/store_test.gd
$folder = "$env:APPDATA\LIVS-Reunion01\tests\trialM"
& $Godot --headless --path game/reunion --script res://tests/world/run.gd -- "--trace=$folder\trace.json" "--restore=$folder\restore.json" "--expect-build=$BuildId" --expect-models
```

`$Godot` には使用した Godot 実行ファイル、`$BuildId` には画面と一致する版を入れる。F01 も別スロットを指定して照合する。補助画像はログと同じスロット内に出力する。
