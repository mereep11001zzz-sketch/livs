# P2.51d 側頭部の中間検証

起点はレビュー枝 eaa9d39bd60fe2efbe07e3a5f487e01e0b5a47a8、作業前の差分なし。P2.50f の人体・短髪・カメラ・照明は固定。側頭の8本単位の束に耳を回り込む中間の長さを設け、上から見て前後の流れを連続させた。カールは角度と振幅を別設定。軽量時は長髪・カールの外側の残存ガイドだけ幅を従来の1.20倍にした。頂点数は増やしていない。

## 台帳の追補

|出典・版・実物の位置|設計と試験|利用|
|---|---|---|
|Blender 4.4.0 (05377985c527) 付属 4.4/datafiles/assets/geometry_nodes/procedural_hair_node_assets.blend、SHA-256 1D35A46A828A583EA5B9DDE52862EE27DEBAB544E1D8769699D6DA2138C8BBE2。Clump Hair Curves (142ノード) の Guide Index・Shape・Tip Spread、Curl Hair Curves (121ノード) の Curl Start・Radius・Frequency を実ファイルで確認|TM1 束の中で根元側の3点を固定し、毛先にばらつきを持たせる。TM2 巻きの開始と半径を長さ方向に制御、面の反転と皮膚との交差を検査|参照のみ。Blender Foundation の配布物。アセット単体の再配布条件は未判定。ノード・データ・コードは同梱せず。4.5マニュアル本文の直接取得は403|
|旧原本 master/Hair.blend (095D8B9EB8EAEAB8FF0B97B92D4AAED962034DA5989B0BCC011FCF67163E979F) と [P2.50fの側面計測](../evidence/cranial50/side.csv)|TM3 同じ1152×648の画素範囲で近・遠の隙間を比較。色マスクには眉・影が混入しうる。2区間が見えない行はゼロ扱いしない|LIVSの編集原本を加工。ゲームにはベイクした曲線のみ|

## 作り直しと失敗

既存の src/groom.py で現行 Adults から全生成すると M1で2点、M2で4点がずれた (最大0.583 mm)。旧原本から1回だけ加工する。現在の master/Hair.blend は加工済み。通常ビルドはそのまま build.py で再ベイクする。Blenderの保存バイト列ではなくM1〜F3のベイク値で再現を照合する。

```powershell
# リポジトリ直下。出力は空の試験領域へ
git archive --format=zip -o prior.zip eaa9d39bd60fe2efbe07e3a5f487e01e0b5a47a8 game/p2/master/Hair.blend
Expand-Archive prior.zip prior
blender --factory-startup -b -Y prior/game/p2/master/Hair.blend --python-exit-code 1 --python game/p2/src/temple.py -- Hair.blend
python game/p2/build.py --godot $godot --out export51d
```

|試作|棄却理由|
|---|---|
|[a](rejected/a.jpg)|耳付近の交差。頭頂から左右に開口。|
|[b](rejected/b.jpg)|横に逃がすと交差は減るが前後の束が分離し、カールの一部が顎より前に張り出す。|
|[c](rejected/c.jpg)|頭頂は改善。Mのカールで2条件に交差、F軽量で面の角度が最大174.5065°。|
|d|3〜7番の制御点を平滑化し、胸と背側の余裕を戻す。試作a〜cのログはP2.50fの同一皮膚に対する予備試験。行はリグ・髪型・体型・フレーム・交差対数・曲線番号。製品版の実行判定には流用しない。|

専用のD試験先でP2.50fから更新。性能予算は [既存手順](../PROTOCOL.md) の中央値16.67 ms、p95 25 ms、最大50 ms、RAM 1536 MiB・GPU 1024 MiBを維持。
## 証拠と判定

- [TM1](../evidence/temple51/isolation.log) は男女それぞれ長髪104本、カール240本の変更。全曲線の先頭3点、内側と生え際の184本、短髪、軽量の固定点、人体を維持。全ガイドを手続きで復元し直すときは、起点の原本が必要。
- [TM2](../evidence/temple51/audit.log) は長髪の実行中2,304件、3髪型の再構成3,456件。根元の固定区間を除く交差0、下地の交差0、隣接面90度超0。固定区間は実行時692〜1,196組の交差あり。根元の頭皮からの最大距離は0.001153 mm。髪同士の全交差、全髪型と全体型の総組合せは未検証。事前の計測に使った各入力と、P2.51dの実ログからもう一度出した各入力の[72ファイルのSHA-256](../evidence/temple51/replay-inputs.log)を照合し、全件一致時に限り計測表を再使用した。下記の replay.py で再計算できる。
- [TM3](../evidence/temple51/mask.csv) の固定窓は横顔でM x=200〜274、F x=630〜704。y=280〜359の長髪・標準で暗い暖色の割合がM 63.77→100.00%、F 60.15→99.95%。y=390〜474ではM 17.02%、F 6.32%にとどまる。[横方向の隙間](../evidence/temple51/side.csv)も計測。二つ以上の毛束が検出された行に限定した最大隙間の中央値は下側の長髪でM 138→142 px、F 83→89 pxに悪化。カールはM 224→172、F 172→129 px。個体で頭部の高さが違うため同一個体の版間だけを比べる。
- [透過方式](../evidence/temple51/optics.csv)の順序反転で輝度差12超の画素率はFringe平均0.6803%、通常ブレンド38.4296%。方式0〜2のマスク和集合に対する欠落率はFringe 0.6258%。面積差の符号付き列とは別。生え際、分け目、つむじ、毛先の自然さは継続検査。[比較画像と軽量化](../evidence/temple51/paired.csv)も参照。
- Win64の自動操作は [全身](../evidence/temple51/full-result.json) と [復元](../evidence/temple51/restore-result.json) を含め5セッション。本人の試遊は未検証。20条件×140フレームで予算内。短い映像は[元フレーム対応表](../evidence/temple51/short.csv)の順で等速30 fps、音声なし。元の撮影時刻と表示フレーム時間は別。

次は長髪で耳下から肩までの中間の長さを増やし、肩挙上と短い首の条件で衝突と隙間を再検査する。

## 再検証の手順

編集・ビルド入力を固定したコミットは `fdc22826a3e32940af42871a61f3c67a0cc2c24c`。検査スクリプトはこの文書と同じ版を使う。以下はD専用試験先での記録。実際のセットアップではLIVS.lnkと旧5ファイルを旧版の記録と照合し、新ZIPを空のNext51へ展開して全5件のSHA-256・余分なファイルなしを検査、旧PlaytestをPriorTo51に退避してNext51をPlaytestへ変更。最初の照合コマンドは比較用コミット変数の未設定で交換前に停止した。固定値とマニフェスト、ZIP実測値を再確認してから交換。常設先の操作なし。

```powershell
# 前提は $p が game/p2、$godot が 4.5.1.stable.official.f62fdbde1、$ff が ffmpeg
# 専用の新しい runs フォルダを使う。標準矢印とI字の実描画を前後で確認し、異常・未確認なら画面操作しない
foreach ($s in 'bench','full','restore','drape','groom') {
    $dest = if ($s -in 'full','restore') {"runs/$s"} else {"runs/body/$s"}
    python "$p/play_win.py" trial/LIVS.lnk trial/Playtest/LIVS.exe P2.51d $dest --suite $s
}
# stage は build.py と同じ順でベイクした12ファイル。出力先は再検証用コピーを使う
$ev = "$p/evidence/temple51"
python "$p/temple/isolate.py" stage50fproof stage
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/cranial/roots.py" -- stage "$ev/roots.csv"
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/drape/live.py" -- runs/body/drape "$ev/drape.csv"
python "$p/locks/replay.py" $godot stage replay --temple --record runs/body/groom/run.jsonl
Copy-Item replay/*.csv $ev
# 動画は上書きしない設定。以下の生成は空の出力領域で実行
python "$p/temple/collect.py" runs $ff
python "$p/temple/short.py" runs $ff
python "$p/groom/optics.py" runs/body/groom $ev
python "$p/filaments/compare.py" $ev --collect runs/body/groom
python "$p/cranial/side.py" $ev --collect
python "$p/temple/mask.py" --collect
python "$p/temple/collect.py" --hashes
# 保存済み証拠だけを検査する場合は以下のみ
python -B "$p/temple/audit.py" $ff
```
