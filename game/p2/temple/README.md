# P2.51d 側頭部の中間検証

起点はレビュー枝 eaa9d39bd60fe2efbe07e3a5f487e01e0b5a47a8、作業前の差分なし。P2.50f の人体・短髪・カメラ・照明は固定。側頭の8本単位の束に耳を回り込む中間の長さを設け、上から見て前後の流れを連続させた。カールは角度と振幅を別設定。軽量時は長髪・カールの外側の残存ガイドだけ幅を従来の1.20倍にした。頂点数は増やしていない。

## 台帳の追補

|出典・版・実物の位置|設計と試験|利用|
|---|---|---|
|Blender 4.4.0 (05377985c527) 付属 4.4/datafiles/assets/geometry_nodes/procedural_hair_node_assets.blend、SHA-256 1D35A46A828A583EA5B9DDE52862EE27DEBAB544E1D8769699D6DA2138C8BBE2。Clump Hair Curves (142ノード) の Guide Index・Shape・Tip Spread、Curl Hair Curves (121ノード) の Curl Start・Radius・Frequency を実ファイルで確認|TM1 束の中で根元側の2点を固定し、毛先にばらつきを持たせる。TM2 巻きの開始と半径を長さ方向に制御、面の反転と皮膚との交差を検査|参照のみ。Blender Foundation の配布物。アセット単体の再配布条件は未判定。ノード・データ・コードは同梱せず。4.5マニュアル本文の直接取得は403|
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

次は専用のD試験先でP2.50fから更新し、5セッションと全フレームの再検証。性能予算は [既存手順](../PROTOCOL.md) の中央値16.67 ms、p95 25 ms、最大50 ms、RAM 1536 MiB・GPU 1024 MiBを維持。
