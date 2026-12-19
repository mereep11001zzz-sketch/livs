# P2-03・06　解放時の撮影範囲

起点 [e4c7a29](https://github.com/mereep11001zzz-sketch/livs/tree/e4c7a29bd38d292653ce787fd768c662b6484c9b/game/p2) はリモート先端と同一。P2.33で[小物が床に落ちた後の頭頂](../evidence/limb33/extremities-FX1-release.jpg)が切れた。通常の解放で使用する正投影の高さが1.76 m、中心が床上0.70 mのため。小物の安静表示と同じ2.44 m・中心1.04 mに揃える。Gで解放した瞬間に小物の寄りのズームを戻す。明示的に選んだ腕・肘の拡大と解放後の手動ズームは対象外。

Godot 4.5.1の[Camera3Dの正投影とunproject_position](https://docs.godotengine.org/en/4.5/classes/class_camera3d.html#class-camera3d-method-unproject-position)の仕様を適用。参照のみ。画面座標は1152×648、人物領域は左の884×648。投影の上下左右と、実際の映像で抽出した輪郭の余白を別に計測する。上下左右24 px以上を今回の試作基準とする。把持と落下の位置、指の接触、操作と保存状態をP2.33と照合する。

## 実物を見比べる

| P2.33 専用前腕F・軽量 | P2.34 同じ条件 | P2.34 通常M・近景 |
|---|---|---|
| ![旧](../evidence/limb33/extremities-FX1-release.jpg) | ![新版](../evidence/frame34/edit-FX1-release.jpg) | ![通常](../evidence/frame34/M0-release.jpg) |

通常の操作動画では解放後の最終画面が459・545・631・717。専用前腕の動画では464・550・757・848。いずれも先頭を0とする。専用前腕の最初の41枚は2体の設定。続く808枚は[操作ログ](../evidence/frame34/extremities-run.jsonl)の番号に41を足す。末尾41枚が[保存からの復元](../evidence/frame34/reload-run.jsonl)。

- [旧版の投影](before.csv)では384件中320件で上端を超えた。[修正後](after.csv)は0件。最小で上55.13 px、下44.62 px。M・F・MX・FX、近遠、身長と頭高・頭幅を同方向に変えた3条件、髪なしと3髪型、4方向。[投影試験](project.gd)は床に置いた小物、体表頂点と髪の外接箱を扱う。届かない組合せも解放状態に設定するため、到達や毛先の描画の試験とは分けた。
- [元の通常](old-base.csv)・[元の専用前腕](old-limb.csv)では解放後の各30枚、計240枚全てに上端の切れを検出。[変更後の通常](../evidence/frame34/base.csv)は上119・下44 px以上、[専用前腕](../evidence/frame34/limb.csv)は上115・下44 px以上。人物領域内で赤が55を超え、赤と青の差が18を超える画素を外形の目安に使用。背景と似た色や透過した毛先を取り逃がすことがある。元のJPEGで測定し、提出した2本をデコードして同じ240枚の余白を再検査。各JPEGのSHA-256はCSV、抜粋の画像と動画のハッシュは[一覧](../evidence/frame34/media.sha256)を参照。
- [操作と負荷の検算](../evidence/frame34/audit.log)。実機の通常1,229枚と専用前腕808枚で姿勢入力、小物の座標、把持段階、接触の記録は旧版と一致。専用前腕の手足の頂点記録のハッシュも全て一致し、[同じ頂点の保存用データ](../evidence/limb33/poses.npz)を共用。カメラの変更で指の自然さや組織の課題は解消していない。
- [拡大後の対照](zoom-before.log)と[同入力での再検査](zoom-after.log)。ヘッドレスで到達後に右ドラッグとホイールを4組入力。Gで視野高1.06 mから2.44 mへ修正。腕と肘を選んだ場合はそれぞれ拡大と角度を維持。ヘッドレスではドラッグのピクセル換算が画面表示時と異なるため、回転量の絶対値を実機の感度判定には使わない。

## 再現

game/p2 を基準にする。Blender 4.4.0、Godot 4.5.1 stableと同版テンプレート、Python 3.12、NumPy、Pillow、FFmpegを使用。[歩行試験と同じ変換](../gait/README.md)で各版の app と12ファイルを STAGE に揃える。投影比較とズームはP2.33とP2.34に対し別々の空の出力先で実施する。専用の仮セーブ先を設定し、個人のファイルを読まない。

```powershell
python build.py --godot $godot --out EXPORT
$env:LIVS_P2_CAPTURE=(New-Item -ItemType Directory CHECK/capture).FullName
$env:LIVS_FRAME_CSV=(Get-Location).Path+"/CHECK/project.csv"
& $godot --headless --resolution 1152x648 --path STAGE -s (Resolve-Path framing/project.gd) --quit-after 12
& $godot --headless --path STAGE -s (Resolve-Path framing/zoom.gd) --quit-after 30
```

[Windowsの専用試験先と安全手順](../locks/README.md)を適用。画面操作前に矢印・I字の実描画を確認し、終了後にも確認した。専用ショートカット LINK のハッシュ、起動した EXE の絶対パス、EXEとPCKのハッシュ、画面のIDが対象の版と一致することを検査。既存の常設先は変更していない。RUN は試験ごとに新しい空の親フォルダー。

```powershell
python play_win.py LINK EXE P2.34 RUN/body/bench --suite bench
python play_win.py LINK EXE P2.34 RUN/body/initial --suite restore --forearm-pair
foreach ($s in 'extremities','restore') {
  python play_win.py LINK EXE P2.34 "RUN/body/$s" --suite $s
}
foreach ($s in 'full','restore') {
  python play_win.py LINK EXE P2.34 "RUN/$s" --suite $s
}
```

収録の再作成は別の作業コピーで、空の evidence/frame34 にカーソルの確認画像 before.png と after.png を置き、`python framing/collect.py RUN FFMPEG`。保存した結果の再検算は `python framing/audit.py FFMPEG`。再取得した原本の変換結果は [manifest](../dist/LIVS-P2.34-Win64.json) と照合し、project.csv と after.csv、[専用前腕の手足の再計算](../limb/README.md)と live.csv のハッシュを比較。[再取得結果](../evidence/frame34/retrieval.log)。
