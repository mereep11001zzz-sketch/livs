# Sunroom 検証手順

[判定記録](README.md) · [動画](evidence/win64.mp4)

リポジトリ直下から実行します。実機試験の対象は固定コミット `444eb1aae109e413d3ef52af5e758ce84dfcd88f` の配布物です。再ビルドは別の出力先を使用します。

## Cloud

**実行済み**。対象は `73433a3ff07abe9d072f8de7ab4ccd8d4f3d8567`。[実行時のログと補助スクリプト](evidence/LIVS-P0-01-Logs.zip)を参照。Codex Cloudの新規Default environmentで行います。未取得の場合は次の範囲で足ります。

```bash
export GIT_LFS_SKIP_SMUDGE=1
git clone --filter=blob:none --single-branch --sparse --branch codex/hl-00-review https://github.com/mereep11001zzz-sketch/livs.git livs-p0
cd livs-p0
git sparse-checkout set --no-cone '/README.md' '/docs/implementation/' '/docs/design/01-human-liv.md' '/tools/' '/game/'
git status -sb
git rev-parse HEAD
```

Python 3、Blender、Godot 4.5.1 stable、同版Win64 releaseテンプレートを許可済みの経路で用意します。下記の[実行スクリプト](tests/cloud.py)はGodotが未準備でも先にBlender試験を行います。作業先・ログはリポジトリの外に置きます。

```bash
set -eo pipefail
rev=73433a3ff07abe9d072f8de7ab4ccd8d4f3d8567
git checkout --detach "$rev"
git merge-base --is-ancestor 444eb1aae109e413d3ef52af5e758ce84dfcd88f "$rev"
export GODOT=godot
python3 game/p0/tests/cloud.py ../p0-check-"$rev" "$rev" 2>&1 | tee ../p0-"$rev".log
```

環境とブランチ・SHA・変更有無を記録し、`python3 tools/p0_cloud_smoke.py --require-blender` を呼びます。`LIVS_CHECKOUT_PASS` と `LIVS_FIXTURE_PASS` が必要です。その後、作業コピーで同じパスにGLBを作り直し、Godotに再取り込みします。`REIMPORT_OK` は形状変更と中間値一致、`WIN64_EXPORT_ONLY` は書き出し完了を示します。ログ、candidateの一覧とハッシュ、失敗箇所を別記録として追加し、出力差分を確認します。

## 出典と権利

2026-12-19 JSTに[資料台帳](../../docs/implementation/phase-evidence.md)のP0指定先を確認しました。照合項目は `Godot 4.5.1 stable export templates`、`Kinematic Character 3D`、`SimpleSkin`、`AnimatedTriangle`、`Shell Links / Link Resolution` です。

- [Godot公式ビルド](https://github.com/godotengine/godot-builds/releases/tag/4.5.1-stable)は4.5.1 stable、f62fdbde1。[Windows出力手順](https://docs.godotengine.org/en/4.5/tutorials/export/exporting_for_windows.html)に沿ってEXEとPCKを分離。テンプレートの `templates/windows_release_x86_64.exe` を使用。Windowsはエディターの隣に `_sc_` を置き、`editor_data/export_templates/4.5.1.stable/` へ配置。標準のLinuxでは `~/.local/share/godot/export_templates/4.5.1.stable/` に置きます。ランタイムと[MITライセンス](LICENSE-Godot.txt)、[依存の権利表記](COPYRIGHT-Godot.txt)、[クレジット](CREDITS.txt)を各ZIPに同梱しました。
- [Kinematic Character 3D](https://github.com/godotengine/godot-demo-projects/tree/52e30044658448149b04e8f69b475eebbfbd8f6e/3d/kinematic_character)は公式4.3の固定版、MIT。CharacterBody3D、StaticBody3D、物理ステップの移動処理の参考です。コードや素材の転載はありません。
- [Simple Skin](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/6927e3f720516e33929f0361d564a2c075f4b3d2/Models/SimpleSkin)と[Animated Triangle](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/6927e3f720516e33929f0361d564a2c075f4b3d2/Models/AnimatedTriangle)はMarco Hutter、2017、CC0 1.0。前者は2関節のバインド、後者は骨格なしの回転の正例。[SHA-256と実測](evidence/khronos.log)。試験専用でZIPには含めません。Pip、花瓶、動作、室内は自作です。
- [Epicのパッケージ手順](https://dev.epicgames.com/documentation/en-us/unreal-engine/packaging-your-project)と[Microsoft Shell Links](https://learn.microsoft.com/en-us/windows/win32/shell/links#link-resolution)は技術資料です。UE本体、生成uasset、第三者の映像や音楽、人物原本は配布物に含めません。動画の連結と検査はimageio-ffmpeg 0.6.0のFFmpeg 7.1を使用。ツール本体は同梱しません。

| 公式配布物 | SHA-256 |
|---|---|
| Godot_v4.5.1-stable_win64.exe.zip | `defccc78669e644861b4247626b01ae362cd9f23975edf19c8bfd2eb1f6a1783` |
| Godot_v4.5.1-stable_export_templates.tpz | `1998af37f1387684e2c211cdb483daf492fc64dc6b12096bddcdca25b6910c86` |
| Godot_v4.5.1-stable_linux.x86_64.zip | `02ec53d1cc7dbb9cc6355393c61b9ab43d1244751a124f10248a4802830788cd`（Cloudで照合済み） |

## 取り込みと書き出し

WindowsのPowerShell例です。python、blender、godotは各実行ファイルに読み替えます。最後の2行で提出済みのZIPとCloud・Windows記録を検査できます。

```powershell
python tools/p0_cloud_smoke.py --require-blender
$test = Join-Path $PWD 'p0-test'
New-Item -ItemType Directory $test -ErrorAction Stop
Copy-Item game/p0/project "$test/project" -Recurse
foreach ($r in 1,2) {
  blender -b --factory-startup --disable-autoexec --python-exit-code 1 --python game/p0/make.py -- "$test/project" $r
  godot --headless --path "$test/project" --import
  godot --headless --path "$test/project" --script "$PWD/game/p0/tests/check.gd" --quit-after 300
}
python game/p0/tests/controls.py "$test/controls"
godot --headless --path "$test/controls" --import
godot --headless --path "$test/controls" --script "$PWD/game/p0/tests/controls.gd" --quit-after 300
python game/p0/build.py A --godot godot --dist "$test/build"
python game/p0/build.py B --godot godot --dist "$test/build"
python game/p0/tests/evidence.py
python game/p0/tests/cloud_records.py
```

[build.py](build.py)は提出した2版目のGLBを使用します。各版で作業コピーにID・色を設定し、取り込み・骨格試験・`--export-release "Windows Desktop"`・ZIP検査を行います。曲げクリップは試験専用です。実行版はアニメなしの仮リグと小物を含みます。再生成時のバイナリ完全一致は前提にしません。

UEでは空の試験用ディレクトリに `tests/UEProbe.uproject` をコピーし、ContentとConfigを作成します。`$ue` はUE_5.7のEngineディレクトリです。

```powershell
& "$ue\Build\BatchFiles\RunUAT.bat" Turnkey -command=VerifySdk -platform=Win64 -unattended -NoP4
$env:P0_GLB = "$PWD\game\p0\project"
& "$ue\Binaries\Win64\UnrealEditor-Cmd.exe" "$test\UEProbe.uproject" -run=pythonscript "-script=$PWD\game\p0\tests\ue_direct.py" -unattended -nop4 -NullRHI -NoSound -NoSplash -NoAnalytics -NoShaderCompile -stdout -FullStdOutLogOutput -NoCrashDialog -NoLogTimes
```

[ue.py](tests/ue.py)は失敗を調べるための旧経路です。保存あり・なしともSlateで停止しました。直接取り込み初回はプロパティ名が不正で、`is_automated` に修正後、3種の出力をAsset Registryで確認しました。

## Windowsで初回配置・更新

1. 画面操作前に `python game/p0/tests/cursors.py`（Pillow使用）で `system.png` を作成します。上2段のシステム矢印と文字選択を白黒背景で目視し、未確認・異常時は画面操作を行いません。
2. `python game/p0/build.py A --archive game/p0/dist/LIVS-P0-A.02.zip` で検証し、初回だけ空の `D:\LIVS\Playtest` に展開します。既存の設置・セーブは上書きしません。`python game/p0/build.py A --folder D:\LIVS\Playtest` で照合します。EXEへのショートカットを `D:\LIVS\LIVS.lnk` に1回だけ作成します。
3. リンクから起動し、ID、色、移動、視点、Escと再起動を確認します。`Get-Process LIVS | Select-Object Id,Path` で実行元も照合します。
4. Bも同じ検査を `B` と `LIVS-P0-B.02.zip` で行います。空きが十分なら空の `D:\LIVS\Incoming` に展開。`python game/p0/build.py B --folder D:\LIVS\Incoming` が通らない場合や空き不足時は切り替えません。
5. ゲームを終了し、退避先が未使用なのを確認。PlaytestをPreviousに改名し、IncomingをPlaytestに改名します。この間はリンクを開きません。新しいPlaytestをBの一覧で照合し、同じリンクから起動。実行パス、画面のBと青、A-only.txtの消失を確認し、再起動します。
6. 不成立なら退避したAを照合して戻します。ロック時は処理を止めて保持元の終了を待ちます。成功後だけ、今回作った退避版の内容と配布側のAの取得を確認して片付けます。セーブは設置先の外に維持します。

## 障害試験と録画

通常の設置先では行いません。D上の空の使い捨て場所 `$f` にPlaytestと専用LIVS.lnk、別の空のNTFSフォルダ `$runs` に識別文字列入りの `test-save.txt` を用意します。各回で未使用の出力名を指定します。

```powershell
python game/p0/tests/play.py "$f\LIVS.lnk" "$f\Playtest\LIVS.exe" P0-A.02 "$runs\baseline"
```

- 破損はコピーしたBのZIP末尾100バイトを除き、検査で拒否されることを確認。Aがそのまま起動することを確認します。
- 中断は正常なBを準備後、AをPriorに改名した時点で処理を終了。別のシェルでPriorを照合し、Playtestに戻します。
- 起動不能はBへ切替後、`$f` 直下に空の `disposable.flag` を用意して `python game/p0/tests/lock.py "$f\Playtest\LIVS.exe"` で再現します。実測時は同等のPowerShell FileShare.NoneとUseShellExecute=falseを使用しました。エラー32を確認後、Bを退避し、検証済みのPriorをPlaytestへ戻します。
- 各復旧後にAの全ファイルを照合し、同じ試験リンクを開きます。`play.py` はWindows APIでPIDの実行パスを取得し、対象PIDのゲーム窓だけにキーイベントを送ります。`--walk` はW、右、A、左、SとEsc、それ以外はEscのみです。試験用環境変数があるときだけ、ゲームが試験ファイルを読み、描画とイベントを記録します。更新機能はありません。
- 固定先の試験では `$f` を `D:\LIVS` とし、版ごとに `fixed-A` と `fixed-B` に `--walk` を付けて記録します。`python game/p0/tests/movie.py "$runs" win64.mp4 ffmpeg` で各フレームの時刻に沿って連結します。音声はありません。
