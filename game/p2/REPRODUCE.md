# P2.08 再現手順

[資料と判定の事前条件](PROTOCOL.md) · [変更履歴・失敗例](CHECKPOINTS.md) · [5ファイル・原本・再取込データのハッシュ](dist/LIVS-P2.08-Win64.json)

- レビュー用ブランチは `codex/hl-00-review`。起点は `bb2e74f66a2e0e174a323995937794d650efd16d`、実機試験に用いたソースは `1622a4a700175d9fc2be9f948887699fe38c3dea`。P0とP1は変更しない。P1-LAB.05の正投影とライトの向き、キー、姿勢の描画前採取、描画後の収録、Dの実プロセス検査を引き継いだ。新しい人体には個別の支点、接触計測、保存形式を使う。Pipの合格は人体に持ち越さない。
- 試験環境は Windows、Core i9-10850K、GeForce RTX 2070 SUPER 8 GiB、Godot 4.5.1.stable.official.f62fdbde1、OpenGL Compatibility、1152×648。Python 3.12.14とNumPy 2.3.5、Blender 4.4.0、同じ版のGodot Win64 releaseテンプレート。配布版を遊ぶときは制作ツール不要。
- Windowsで生成・実行。P2ではCloud再現を実施していない。生成したZIPのハッシュはこの保存点の成果物用。別環境のGodot再書き出しでPCKのバイト一致は保証しない。

## 編集原本と再取り込み

[Adults.blend](master/Adults.blend) の Adult M / F に外皮、Drive、Structure、Muscle、Support がある。内部層は既定で隠している。アウトライナーで目とレンダーの状態を切り替える。編集する場合は別作業コピーを使う。疎な形状差分は皮膚と骨を別管理し、動作の補正は軽量化後に毎回計算する。ゲーム用の交差緩和が入るため、ケージと描画面の局所形状は異なる。

[Hair.blend](master/Hair.blend) の M1〜3、F1〜3 は各720本のカーブ。1は短髪、2は長髪、3はカール。各17点のガイドで、カーブに対応先の表面名・UV名・根の面番号を記録した。根は頭部からのレイと外皮の交点で、実行時は頭ボーンの座標へ変換する。UV変更時に自動再バインドする機能はない。頭蓋や外皮を編集したときは再生成して測り直す。再生成すると手修正した毛束は置き換わる。

[Forearm.blend](master/Forearm.blend) は右手・指の骨を外し、前腕端に新しい面を作った専用ケージ。[Growth.blend](master/Growth.blend) は成長比率の仮説を確認する青い全身計測モデル。身長ごとの解剖基準には使わない。

### 保存済み原本からのビルド

新規限定取得のリポジトリ直下から実行。以下の `$godot` はGodotコンソール版の絶対パス。生成先は未使用のフォルダーとする。

```powershell
git clone --filter=blob:none --sparse --single-branch --branch codex/hl-00-review https://github.com/mereep11001zzz-sketch/livs.git P2-Proof
Set-Location P2-Proof
git sparse-checkout set --no-cone '/game/p2/' '/game/p0/tests/' '/game/p0/*.txt'
git checkout --detach 1622a4a700175d9fc2be9f948887699fe38c3dea
python game/p2/build.py --godot $godot --out ../export08
```

[build.py](build.py) は空の作業先にゲームを複製し、Blenderをバックグラウンド起動。4つの原本をそれぞれ開き直し、[bake.py](src/bake.py) と [hair_bake.py](src/hair_bake.py) で実行用データを再構成。[correct.py](src/correct.py) は肩・脚の骨変換を与えた後の辺を緩和し、逆変換した差分を挙上としゃがみの補正として追加する。Godotのプロジェクト取込、Win64出力、EXE照合、ZIPの再読込とCRC・全ファイルの照合まで行う。[出力記録](evidence/08-build.log)

### 原本を作り直す場合

上のビルドには不要。新しい作業コピーでのみ行う。`$bundle` は[台帳](PROTOCOL.md)の1.3.0に含まれる `human_base_meshes_bundle.blend` のフルパス。配布元のPythonドライバーは実行しない。

```powershell
blender --factory-startup -b -Y --python-exit-code 1 --python game/p2/src/author.py -- $bundle
foreach ($name in 'variant','growth','groom','check_groom') {
    blender --factory-startup -b -Y game/p2/master/Adults.blend --python-exit-code 1 --python "game/p2/src/$name.py"
}
```

編集直後の原本を記録してからビルドする。実行データはステージングにのみ残す。バイナリ未生成でソースの app を直接開かない。

## 実機と記録

許可されたWindows上で、標準矢印とI字の実描画を画面操作の前後に確認。P0の tests/cursors.py はカレントフォルダーへ system.png を書くので空の試験フォルダーから実行する。先頭2行の両カーソルを白黒両背景で目視し、未確認・異常なら操作しない。補助ポインターは停止しない。

D上の新しい専用領域 trial/Playtest にZIP全体を展開し、専用の trial/LIVS.lnk をそこにある LIVS.exe へ設定する。常設版と既存のリンクは使わない。差し替え時は旧プロセスを閉じ、別フォルダーで新ZIPと全5ファイルを照合してから、旧フォルダーを退避して一式で入れ替える。この手順は .04 → .05 → .06 → .07 → .08 と同じ試験リンクで実施した。異なる版の試験プロフィールはそれぞれ独立。通常起動のセーブは `user://p2-person.json`。

```powershell
New-Item -ItemType Directory ../runs08
foreach ($suite in 'full','restore','bench') {
    python game/p2/play_win.py ../trial/LIVS.lnk ../trial/Playtest/LIVS.exe P2.08 "../runs08/$suite" --suite $suite
    if ($LASTEXITCODE) { throw $suite }
}
python game/p2/collect.py ../runs08 ../new-evidence $ffmpeg
```

[実機試験](play_win.py) は専用リンクを開き、Windowsが返した実行パスと起動ログを比較。対象PIDのウィンドウにF12とEscを送る。その間はゲーム内の [入力再生](app/lab.gd) がキーとマウスイベントを注入する。自動操作は専用の環境変数を渡したときだけ動作する。実機自動操作と本人による試遊は区別した。

各描画直前の計測と描画直後のJPEGを対応付けて30 fpsに収録。撮影中の動作刻みは1/30秒で、壁時計の時間はログの ms に残る。負荷測定は画像書き込みと固定刻みを外し、各条件42フレームを除外後に140区間を集計。中央値は中央2点の平均、p95は昇順の133番目、最大値は全区間の最大。CPUの描画完了イベント間隔で、GPU単体の処理時間ではない。RAMとVRAMは各条件の終了時点でPID別にWindowsのWorkingSet64とPDHのGPU Process Memory Dedicated Usageを取得。メモリはキャッシュや非表示の待機モデルを含み、差分を1人の費用とは扱わない。画面外モデルにも姿勢計算を実施した。

## 固定成果物の検算

[証拠の保存点](README.md)を取得して実行。リポジトリ直下で git checkout --detach 3873a412c6ba80b9c97343e3e8825be92f670620 を実行し、Pythonの最適化は無効、PillowとFFmpeg 7.1を使用。外部制作ツールや素材を試遊ZIPに追加する必要はない。

```powershell
python game/p2/audit.py $ffmpeg
```

検算は提出版のログと媒体に対するもの。動作の自然さや髪の質感を自動合格にするものではない。
### 皮膚と頭髪の追加検査

`src/overlap.py` は提出したJSONLと、マニフェストに一致する M.bin / F.bin が必要。空のディレクトリ `$scratch` を使い、証拠保存点のリポジトリ直下から以下を実行する。人物の全身頂点を復元し、実機で記録した肩・股関節・手首のワールド位置を照合後、同じ角度で近遠それぞれの非隣接面を照合する。軽量側はオフラインで対応姿勢を再構成した。全フレームのGPU頂点を直接読み取った検査ではない。

```powershell
blender --factory-startup -b -Y game/p2/master/Adults.blend --python-exit-code 1 --python game/p2/src/bake.py -- $scratch
blender --factory-startup -b -Y game/p2/master/Forearm.blend --python-exit-code 1 --python game/p2/src/bake.py -- $scratch
blender --factory-startup -b -Y --python-exit-code 1 --python game/p2/src/correct.py -- $scratch
blender --factory-startup -b -Y --python-exit-code 1 --python game/p2/src/overlap.py -- $scratch
blender --factory-startup -b -Y game/p2/master/Adults.blend --python-exit-code 1 --python game/p2/src/check_groom.py
```
