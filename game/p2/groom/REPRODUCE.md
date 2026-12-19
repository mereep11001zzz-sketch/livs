# P2.13 頭髪検証の再現手順

この章は[P2.13時点の手順と結果](https://github.com/mereep11001zzz-sketch/livs/tree/8e0f52ddbb9cb1637ca6d040e161794dbb3e3377/game/p2/groom)。現行の変換には口腔原本も必要。[P2.14での再現と回帰結果](../face/README.md)を参照。

編集原本は [Hair.blend](../master/Hair.blend)。M1・F1は短髪、M2・F2は長髪、M3・F3はカール。各720本の曲線、1本17点。112本は頭皮に沿う下層用で、72本は額とこめかみの短い毛。軽量版は314本、各9点。頭部と髪の形態は別々に管理し、実行時に内部組織から毎フレーム毛髪を生成しない。外部の毛髪モデル・写真・動画は同梱していない。

- 成人頭部から作った曲線の始点を頭皮の面に固定。編集データには頭皮オブジェクト名、UVレイヤー名、始点の面番号を保存。現在は固定時の情報で、UV編集後の自動追従はない。髪型を変更したときは再変換する。既存の曲線を手で編集した場合、生成スクリプトで上書きしない。
- 肩にかかる毛束は前後に分ける。頭部から離れた部分ほど回転を打ち消す2形状と、頭の角速度に応じた遅れの2形状を用意。下地と毛束の色、頂点の接線と質感の反射を分ける。これは形状補間による近似で、個々の毛を物理計算していない。
- P2.11では下地が頭皮に入り、長髪で外皮から内側への端点距離が最大63.62 mm。初回修正後に毛先の折れを緩和すると肩や耳との交差が再発した。[旧版](before.csv)、[中間版](shoulder.csv)、[修正後](after.csv)を比較できる。ゲーム用の面で毛根を再計算し、軽量外皮にも専用の始点を与えた。
- [眉の失敗](brow-failure.log)では、軽量Mと軽量MXの眉を低くすると表面の候補が足りず、眉生成が失敗した。候補範囲を広げ、眉とまぶたの組合せを各体の近遠で[再検査](brow-fixed.log)。造形の自然さや全表情での接触は別判定。

## ツールと再変換

Godot 4.5.1.stable.official.f62fdbde1 と同版のWindows releaseテンプレート、Blender 4.4.0、Python 3.12、NumPy、Pillow、FFmpeg 7.1。PowerShellでリポジトリ直下から実行。変換先は新しい作業コピーを使う。

```powershell
$g = (Resolve-Path game/p2).Path
$scratch = (New-Item -ItemType Directory ../groom13-stage).FullName
Copy-Item "$g/app/*" $scratch -Exclude *.bin,*.uid,*.import,.godot
foreach ($m in 'Adults','Forearm','Growth') {
  blender --factory-startup -b -Y "$g/master/$m.blend" --python-exit-code 1 --python "$g/src/bake.py" -- $scratch
}
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/src/correct.py" -- $scratch
blender --factory-startup -b -Y "$g/master/Hair.blend" --python-exit-code 1 --python "$g/src/hair_bake.py" -- $scratch
& $godot --headless --path $scratch -s "$g/groom/brows.gd"
python "$g/build.py" --godot $godot --out ../export13
```

初期曲線を作り直す場合だけ次のコマンドで新規ファイルに出力する。

```powershell
blender --factory-startup -b -Y "$g/master/Adults.blend" --python-exit-code 1 --python "$g/src/groom.py" -- ../Hair-study.blend
```

## 実行前後と自動操作

[専用リンクと安全手順](../REPRODUCE.md)で常設先から隔離する。標準の矢印とI字の実描画を白黒両背景で読み取り専用確認する。未確認・異常なら画面操作しない。補助ポインターは維持し、終了時にも確認する。実行ファイルとデータを同じZIPから一式で配置する。負荷測定は他の生成・試験を止め、先に実行した。

```powershell
foreach ($s in 'bench','groom','full','restore','pinch') {
  python "$g/play_win.py" $link $exe P2.13 "../runs13/$s" --suite $s
}
```

## 体表と毛束の再検査

ダミー描画のGodot 4.5.1では描画後にモーフを取得すると件数エラーになった。作業コピーだけを計測用に変更し、描画用メッシュに渡す直前の差分を退避。元頂点、面、モーフ係数、頭部のグローバル位置・基底、骨の最終変換、表情の差分を用いて同じ姿勢を再構成する。

```powershell
python "$g/groom/instrument.py" $scratch
$env:LIVS_GROOM_OUT=(New-Item -ItemType Directory ../trace13).FullName
Remove-Item Env:LIVS_REPLAY -ErrorAction SilentlyContinue
& $godot --headless --path $scratch -s "$g/groom/capture.gd" --quit-after 50
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/groom/intersect.py" -- $env:LIVS_GROOM_OUT ../after.csv
$env:LIVS_REPLAY=(Resolve-Path "$g/evidence/groom13/groom-run.jsonl").Path
$env:LIVS_GROOM_OUT=(New-Item -ItemType Directory ../trace13-replay).FullName
& $godot --headless --path $scratch -s "$g/groom/capture.gd" --quit-after 50
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/groom/intersect.py" -- --replay $env:LIVS_GROOM_OUT ../replay.csv
python "$g/groom/summary.py" ../replay.csv
python "$g/grip/audit.py" $ffmpeg
```

再生時は3種類の頭部比率ごとに同じ入力列を使い、全髪型・両LODについて実行ログと照合。試験は頭部1体ごとの座標系で行い、比較パネル上の左右への平行移動を省く。始点は幅方向の中点。binding_pairs は地肌から出る最初の区間、shaft_pairs はそれ以降、lining_pairs は下地との交差組数。近遠で1区間の長さは異なる。最初の区間を除くため、生え際の全頂点が完全に外側とは断定できない。眼球、眉、毛束どうし、全ての形態の組合せ、画像上の目隠しはこの検査の対象外。

## 画面と透過検査の追加手順

実機の解像度は1152×648。上のカーソル検査と同じ条件で、濃度見本の描画にはゲームの作業コピーを使う。P2.12の失敗を再現する場合は5ff455cのactor.gdを使った別コピーで実行する。

```powershell
$env:LIVS_COVERAGE=(New-Item -ItemType Directory ../cover13).FullName
& $godot --path $scratch -s "$g/groom/coverage.gd" --quit-after 60
python "$g/groom/coverage.py" $env:LIVS_COVERAGE
```

収録直後のオリジナルPNGを使う処理は [optics.py](optics.py)。同一角度の通常・逆順36枚をGitに保存し、16段階の比較と逆順の採用分306枚のハッシュも保存。時系列の全静止画は重複保存していない。動画は非可逆圧縮のため、2階差分の再測定はWin64の自動収録から行う。保存済み36枚は再取得して検算できる。

```powershell
New-Item -ItemType Directory ../optical
python "$g/groom/optics.py" ../runs13/groom ../optical
```

新規収録を提出用にまとめるときのみ、別の作業コピーにある空のevidence/groom13へ、開始・終了画像とcoverage検査の結果を用意し、`python game/p2/grip/collect.py ../runs13 $ffmpeg` を実行する。既存の提出動画は上書きしない。FFmpegで30 fps、無音のH.264を作成。動画は撮影中の固定ステップに対応し、実時間の描画負荷は撮影しないbenchで測る。
