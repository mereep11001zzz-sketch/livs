# LIVS P1｜検証室の最初の動くチェックポイント

P0のSunroom、仮リグつきPip、小物、歩行・視点コードを作業先に複製して使い、P0は変更していない。A/Bは同一仮素材の比率違いで、骨格差・人体の個性を採用したという意味ではない。UIはA/B、6視点、回転・ズーム・視点リセット、歩行モード、保存・読込。作風は未採用。

## 再現

レビュー用ブランチのリポジトリ直下から実行する。アプリ専用の別プロフィールを使う。既存のP0保存領域には保存しない。出力先は未作成のもの。

```sh
export GODOT=godot
python3 game/p1/assemble.py game/p0/project ../livs-p1-lab
"$GODOT" --headless --path ../livs-p1-lab --import
"$GODOT" --headless --path ../livs-p1-lab --script test_compare.gd --quit-after 240
"$GODOT" --headless --path ../livs-p1-lab --script test_compare.gd --quit-after 240 -- --write-probe
"$GODOT" --headless --path ../livs-p1-lab --script test_compare.gd --quit-after 240 -- --read-probe
"$GODOT" --path ../livs-p1-lab
```

TabでA/B、F1で歩行／比較、比較時は右ドラッグとホイール。保存はユーザー領域のP1専用JSONに、仮個体と比較カメラの番号だけを書き込む。姿勢や小物の状態は含めない。空または不正な入力では有効な選択を上書きしない。

## 根拠と実測

- [Godot Camera3D 4.5](https://docs.godotengine.org/en/4.5/classes/class_camera3d.html)：正投影のカメラを操作用と分け、A/B切替で同じ姿勢・倍率を維持する。
- [Godotの保存資料](https://docs.godotengine.org/en/4.5/tutorials/io/saving_games.html)：保存値を明示してアプリ専用領域を使う。今回は別プロセスで復元し、不正値は別に拒否検査した。
- [Blender StudioのDOGWALK制作講演](https://media.ccc.de/v/godotfest2025-making-of-dogwalk-blender-studio-s-game-project)と[制作工程](https://studio.blender.org/blog/our-workflow-with-blender-and-godot/)は、原本とゲーム用作業コピーを分ける参考。コードや素材は取り込んでいない。
- [Skeleton3D 4.5](https://docs.godotengine.org/en/4.5/classes/class_skeleton3d.html)は次のP1-03の判断資料。スケルトン基準の骨姿勢を最終姿勢からワールド座標へ変換し、両者移動・リヴだけ移動の対照で測る。本チェックポイントに把持は未実装。

Dot LinuxのGodot **4.8 stable** のヘッドレス実行結果：

```text
P1_COMPARE_SMOKE_PASS 6 views, A/B, reset, test-save roundtrip, invalid-save rejection
P1_RESTART_PROBE_WRITTEN
P1_RESTART_PROBE_PASS
```

P1-01のカメラ不変・切替とP1-04の仮設定保存をロジックで確認。画面の見え方、P0と同じ4.5.1での再確認、しゃがみ・顔、実接地・把持、Win64出力とDからの試遊は未検証または未実装。P1全体は未完了。次は実描画を確認し、独立した道具への把持・保持・解放と身体操作を同じ検証室へ加える。
