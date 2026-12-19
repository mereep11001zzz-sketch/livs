# P1-LAB.05 再現と検算

## 固定点

2026-12-19 JST、`codex/hl-00-review`。開始時のリモート先端は `e380f6032431262618dd0721a840a7de8b837e28`。分岐した既存作業ツリーを維持し、新規の限定取得を使った。[起点の確認と各不具合](evidence/start.md)、[P1の判定基準](../../docs/implementation/phase-spec.md)、[根拠資料](../../docs/implementation/phase-evidence.md)、[P0合格時の原本](https://github.com/mereep11001zzz-sketch/livs/tree/9d54e36248e511843869dceeba95f041195f1040/game/p0)を参照。P0のプロジェクトは合格時と同一。

| 保存点 | 用途・次の検査 |
|---|---|
| 7dbff96、d1b4bf1 | .03の終了時RID残留を修正し初回配置。[顔の重なり](evidence/03-face.png)を改善する |
| 8c1a3d3 | 比較、計測、入力試験。[接近](evidence/04-approach-before.jpg)・[解放](evidence/04-release-before.jpg)の貫通を修正。次に[不正保存の診断](evidence/04-invalid-before.log)を解消する |
| 76d864c | 保存の型検査を修正。.04の[Cloud出力](evidence/04-cloud.log)とD側の更新を実施。[反対の手の見切れ](evidence/04-hand-before.jpg)を修正する |
| 2f06969 | F7の両手を正面に配置。.05の全試験と両環境の書き出しを再実行 |
| d2809c1f3df674c19589b3d86feaab1807fe31db | 最終成果物。ZIP・動画・画像・実行証拠を固定。別の取得先で[再検査](evidence/retrieval.log) |

## 配布物を再検査する

Git、Python 3.12.14、Pillow、FFmpeg 7.1を使用。次のコマンドは新規フォルダーで実行する。Pythonの最適化は無効にする。検算は提出した記録に対するもので、実機を操作しない。

```sh
git clone --filter=blob:none --sparse --single-branch --branch codex/hl-00-review https://github.com/mereep11001zzz-sketch/livs.git proof
cd proof
git sparse-checkout set game/p1
git checkout --detach d2809c1f3df674c19589b3d86feaab1807fe31db
python game/p1/audit.py
python game/p1/verify_media.py ffmpeg
(cd game/p1/evidence && sha256sum -c media.sha256)
```

[検算コード](audit.py)は全同梱物、Cloudの出力記録、プロセス、接触、足裏、体型と保存を調べる。[動画検査](verify_media.py)は全フレームを復号し、JPEGと動画の対応を輝度で比較する。再取得ではGitに加えて固定SHAのraw URLからもZIP、MP4、Aの両手画像を取得し、バイト単位のハッシュを照合した。

## CloudとWindowsで再ビルドする

公式Godot 4.5.1.stable.official.f62fdbde1と同版のエクスポートテンプレートを用意する。Linuxでは実行ファイルの絶対パスを `GODOT` に指定する。前節の取得先から次を実行する。出力先は新規とする。

```sh
git sparse-checkout set --no-cone '/game/p0/project/' '/game/p0/LICENSE-Godot.txt' '/game/p0/COPYRIGHT-Godot.txt' '/game/p1/'
sha=2f069691978376ed517cf828a51db59ac40b517f
git checkout --detach "$sha"
test "$(git rev-parse HEAD)" = "$sha" && test -z "$(git status --porcelain)" &&
python3 game/p1/build.py --godot "$GODOT" --source "$sha" --dist ../release05
sha256sum ../release05/LIVS-P1-LAB.05-Win64.zip
```

Windowsでは同じソースからPowerShellで次を実行する。`GODOT` は4.5.1のコンソール版の絶対パス。

```powershell
$sha = '2f069691978376ed517cf828a51db59ac40b517f'
if ((git rev-parse HEAD) -ne $sha -or (git status --porcelain)) { throw 'Check source' }
python game/p1/build.py --godot $env:GODOT --source $sha --dist ../release05
Get-FileHash ../release05/LIVS-P1-LAB.05-Win64.zip -Algorithm SHA256
```

[build.py](build.py) が空の作業先に [assemble.py](assemble.py) でP0を複製し、取込、`test_compare.gd`、`test_actions.gd`、別プロセスの `--write-probe` と `--read-probe` を実行。試験スクリプトを外して Windows Desktop のreleaseを出力し、展開検算する。[Windows出力ログ](evidence/05-build.log)と[Codex Cloudの実行コマンド・生ログ](evidence/P1-LAB05-Cloud-Logs.zip)を保存。CloudではDebian 13 x86_64上で公式Linux実行ファイルと `windows_release_x86_64.exe` のSHA-256も照合した。CloudのZIPと同じハッシュを持つ実機側のZIPを1本だけ登録した。

## D側の再現

1. 許可済みWindowsのみで行う。画面操作前に [P0の読み取り専用検査](https://github.com/mereep11001zzz-sketch/livs/blob/9d54e36248e511843869dceeba95f041195f1040/game/p0/tests/cursors.py) を空の作業先で実行。生成された `system.png` の上2段で標準の矢印と文字選択I字の白黒背景への実描画を確認する。異常・未確認なら操作を開始しない。補助ポインターはそのまま維持し、終了後も別の空の場所で同じ検査をする。
2. リポジトリと同階層のD上に使い捨ての `trial` と `runs` を新設する。常設版や既存リンクを使わない。[.03](evidence/03-manifest.json) と [.04](evidence/04-manifest.json) は各JSONの `source` を別の空の作業ツリーでチェックアウトし、その時点のbuild.pyへ同じコミットと別々の新規出力先を渡して復元できる。試験実行には最終版の [play_win.py](play_win.py) を使う。
3. 初回は .03 一式を `trial\Playtest` に展開し、`trial\LIVS.lnk` を新規作成。対象はその中の `LIVS.exe`、作業フォルダーも同じ。下の初回コマンドを実行する。
4. 終了を確認し、.04 一式を `trial\Incoming` に展開。全ファイル名、サイズ、SHA-256を対応するJSONと照合後、旧フォルダーを `Previous` として退避してIncomingをPlaytestへ改名。リンクは作り直さず .04 の2回を実行する。.05も同様に入れ替え、.04の退避名だけ `Previous04` に変える。不一致なら起動せず、一式で旧フォルダーへ戻す。各段階の実測は [swap.log](evidence/swap.log) にある。

```powershell
$link = '..\trial\LIVS.lnk'
$exe = '..\trial\Playtest\LIVS.exe'
python game/p1/play_win.py $link $exe P1-LAB.03 ../runs/03
# .04 一式に差し替え後
python game/p1/play_win.py $link $exe P1-LAB.04 ../runs/full --suite full
python game/p1/play_win.py $link $exe P1-LAB.04 ../runs/restore --suite restore
# .05 一式に差し替え後
python game/p1/play_win.py $link $exe P1-LAB.05 ../runs/final --suite full
python game/p1/play_win.py $link $exe P1-LAB.05 ../runs/restart --suite restore
python game/p1/movie.py ../runs/final ../runs/restart ../new-proof --ffmpeg ffmpeg
```

Windows 11 Pro、GeForce RTX 2070 SUPER、OpenGLで実行。リンク起動後にPIDから実行パスを照会し、ゲーム内のパスと照合。初回はTab、C、R、J、Escを対象のウィンドウへ送った。.04以降は対象にF12を送り、[収録コード](capture.gd)でキーとマウスの入力イベントを再生。終了はウィンドウ宛のEsc。F12での収録は試験環境変数を設定したときだけ有効。通常起動の保存先名 `LIVS P1 Lab 04` は更新をまたいで共通。試験では `LIVS_P1_PROFILE` に専用の `runs` を指定し、`runs\p1-comparison.json` を引き継いだ。各実行の描画枚数は実機の速度で変わりうる。

## 計測方法と使用資料

2026-12-19参照。Godot 4.5の公式文書（Godot Engine contributors、CC BY 3.0）を参照し、以下を実装した。

- [Camera3D](https://docs.godotengine.org/en/4.5/classes/class_camera3d.html) を [compare.gd](compare.gd) に適用。正投影の全身4方向は2.60 m、顔1.37 m、手0.94 m、足0.86 m。向き、投影サイズ、オフセット、2灯、床の基準をA/B間で照合。接触用F9は小物に合わせて範囲を調整する。顔や両手の見切れはWin64の実画像で確認した。
- [Skeleton3D](https://docs.godotengine.org/en/4.5/classes/class_skeleton3d.html)、[Mesh](https://docs.godotengine.org/en/4.5/classes/class_mesh.html)、[Skin](https://docs.godotengine.org/en/4.5/classes/class_skin.html) に基づき、[actions.gd](actions.gd) で骨の最終姿勢にスケルトンのワールド変換を左から掛けた。靴は原本のYが0.26 m以下、対象脚への重みが0.9999以上の頂点にバインド行列を適用した後、各脚の最終変換を掛けて床Y=0との差を測った。この抽出条件はPip専用。
- [AABB](https://docs.godotengine.org/en/4.5/classes/class_aabb.html) の端点からワールド軸に平行な直方体を検査。パッドは0.034 × 0.12 × 0.20 m。左の隙間は小物の最小Xから左パッドの最大Xを引き、右は右パッドの最小Xから小物の最大Xを引く。両方の絶対値が0.00002 m以下、各面のYとZの重複長の積が0.012 m²超、支持部材に干渉なし、かつ到達範囲内で把持成立。独立検算は記録した中心と寸法から再計算した。リヴだけ動かした場合は両パッドとも小物の片側にあり、片方の符号が負でもX区間が分離している。貫通は3軸同時の重なりで判定した。
- [RenderingServer](https://docs.godotengine.org/en/4.5/classes/class_renderingserver.html) と [Input](https://docs.godotengine.org/en/4.5/classes/class_input.html) を収録に適用。入力を `parse_input_event` に通し、`frame_pre_draw` で座標を採取、`frame_post_draw` で同じ番号の描画を保存。動画化はFFmpeg 7.1（imageio-ffmpeg 0.6.0経由、ツールのみ）。
- [JSON](https://docs.godotengine.org/en/4.5/classes/class_json.html) の解析結果と型・範囲を検査。[保存試験](test_compare.gd)では正常ファイルの内容も再比較した。
- [Windows出力仕様](https://docs.godotengine.org/en/4.5/tutorials/export/exporting_for_windows.html) に従い、同版のx86_64テンプレートと外部PCKを一緒に配布。Godot 4.5.1はMIT。エンジンと依存の権利表記を同梱。[クレジット](CREDITS.txt)にはP0から引き継いだ移動の参考例 Godot Kinematic Character 3D（MIT、52e3004）も記した。
- [Blender StudioのDOGWALK制作講演](https://media.ccc.de/v/godotfest2025-making-of-dogwalk-blender-studio-s-game-project)（GodotFest 2025、CC BY 4.0）の講演概要にあるglTF制作工程を参考に、編集原本とゲーム用コピーを分離。Pip、動作、部屋、小物はLIVSの仮素材。講演の映像・素材や外部デモのコードは収録していない。
