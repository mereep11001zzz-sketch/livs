# P2.44 毛束の面の向き

[起点 P2.43](https://github.com/mereep11001zzz-sketch/livs/tree/dfa2ff880b651cfcd8b7028f6dd1c5615a88853f/game/p2)。[毛流れと艶](../filaments/README.md)の試験を引き継ぐ。髪・人体の原本、ガイド、体型、照明、材質、透過、カメラ、UI操作を固定し、ガイドからゲーム用の帯を組み立てる部分を変更。生成は必要な初回に行い共有する。

## 判定方法

- SR-1。帯の三角形はつながる順に並ぶ。面の向きは辺の外積を正規化して取り、同じ帯の隣り合う面の内積が負になる箇所を数える。根元を含む。静止時に加えて、通常と胸条件の各432件、首振り・瞬き・開口の再現2,592件で90°超を0とする。帯どうしの交差や光の自然さは別判定。
- SR-2。P2.43と同じ束数と分割数。中心線の根、次の点、先端を保ち、途中の移動は長髪6 mm、カール3 mm以内。短髪の中心線は維持。これはプロジェクト内の形状維持の目安。90°も人体の基準値ではない。
- SR-3。皮膚との交差、透過4方式、操作と再起動、負荷18条件はFL-1〜4と同じ条件と仮予算。髪と腕の接触や、頭を大きく傾けた場合のすべての挙動は未検証。

## 試作と修正

P2.43では帯の中心線の折れ角に着目した。静止状態の実際の三角形で隣接面が90°を超えた箇所は、男女と近遠合算で短髪50、長髪306、カール488。長髪の中心線を滑らかにするだけでは通常版が211から222箇所に増え、試作では軽量の中間点が最大26.04 mm移動した。移動を制限し、前区間の接線から次の接線への回転で幅方向を運び、距離に応じて頭部を基準にした方向へ徐々に戻す。区間方向への片側の張り出しは区間長の24%まで。静止時の問題が解消した試作jでも首振りで39件、基本6件、胸変更15件に折れ返りがあった。カールの垂下部分のみ、急な曲がりを追加補正した。

## P2.44 の実測

[静止時](static.csv)は pass 0 がP2.43、1がP2.44。90°を超える隣接面は上記の合計844から0。最大移動量は短髪0、長髪6、カール3 mm以内。[失敗した試作と再試験](trials.csv)の43-replayはP2.43の姿勢ログによる再構成。試作jはP2.44の中心線補正の対象を長髪だけに限定した比較で、P2.43の入力を使用した。試作jの再現は別コピーの actor.gd で `if style>=2 and i>=184:` の条件を `if style==2 and i>=184:` に変え、同じリプレイを記録する。44はP2.44の実行ログと同じ版で検査。

|範囲|姿勢と個体の組合せ|最大角|90°超|毛幹・下地の皮膚交差|
|---|---:|---:|---:|---:|
|[通常](base.csv)・[面の向き](../evidence/strip44/base-folds.csv)|432|89.7274°|0|0|
|[胸変更](chest.csv)・[面の向き](../evidence/strip44/chest-folds.csv)|432|89.7274°|0|0|
|[実機ログから再現](../evidence/strip44/replay.csv)・[面の向き](../evidence/strip44/replay-folds.csv)|2,592|89.7335°|0|0|

Fの軽量カールは首振りの28フレーム目（0始まり）で帯198の三角形33と34が89.7335°。頭部の3条件で同じ値だった。余裕は約0.27°。向きの検査は三角形の全区間を対象にした。交差検査では頭皮に固定する最初の区間で581〜1,186組の三角形が交差し、残りの区間とは分けた。根の中心と皮膚の最大距離は0.00014 mm。ゲームと同じモーフと入力のCPU再現。頭部の剛体回転は角度を変えないので、向きはローカルで、交差はワールド座標で検査した。動画と対応する時刻の同定には [Win64のフレーム記録](../evidence/strip44/groom-run.jsonl) の swing-3-1-0 などを使う。

試験は自動操作。[開始前](../evidence/strip44/before.png)と[終了後](../evidence/strip44/after.png)に標準カーソルの実描画を確認した。[全身・再起動、把持と性能](../evidence/strip44/audit.log) には変更込みの最長フレームとメモリも記録した。本人の試遊は未検証。

## 画面で残る差

|通常の長髪・側面|カール・頭頂|カール・通常|カール・軽量|
|---|---|---|---|
|![側面](../evidence/strip44/tips-2-0-1.56.jpg)|![頭頂](../evidence/strip44/crown-3-0.jpg)|![通常](../evidence/strip44/fall-3-0.jpg)|![軽量](../evidence/strip44/fall-3-1.jpg)|

長髪は横から見ると肩と毛束の間に大きな空間がある。前後の束が肩や胸の形より大きく外へ回り込む。頭頂から見たカールも毛束が扇状に離れる。近遠で細い毛先が消える。形の自然さや個体の見分けやすさの評価は未達。次に、首を振るときの余裕と静止時の離隔を分けて測る。固定区間の交差は別途記録し、生え際の浮きと分ける。

|[毛先を含む画角の暖色領域の一致度](../evidence/strip44/paired.csv)|P2.43 M|P2.44 M|P2.43 F|P2.44 F|
|---|---:|---:|---:|---:|
|短髪|93.466%|93.431%|92.879%|93.034%|
|長髪|92.275%|91.566%|93.378%|93.009%|
|カール|92.217%|91.179%|92.379%|90.501%|

同じ構図で通常と軽量のマスクの重なりを比較した。眉や肌の影も含み、毛先だけの検出ではない。[4方式](../evidence/strip44/optics.csv)でFringeの欠落率は0.601%から0.563%、逆順の明度差12超は0.802%から0.691%。明度二階差は5.789から5.921に増加。Cutoutの8.701は下回り候補条件内。新しい機材や別の照明では未検証。

## 参照台帳

|試験|版と箇所|適用と権利|
|---|---|---|
|SR-1、SR-2|Bergou・Wardetzky・Robinson・Audoly・Grinspun、[Discrete Elastic Rods](https://www.cs.columbia.edu/cg/rods/)、ACM TOG 27(3)、2008年。[著者掲載PDF](https://www.cs.columbia.edu/cg/pdfs/143-rods.pdf) 3〜5頁、特に5頁の離散曲線上の平行移動とBishopフレーム|接線の変化に沿って直交する幅方向を次へ移す考え方を照合。弾性棒の物理計算は未実装。著作物を閲覧参照した。図、本文、プログラムは同梱しない。|
|SR-1〜3|Godot 4.5 [Quaternion の arc_from / arc_to](https://docs.godotengine.org/en/4.5/classes/class_quaternion.html)、[Vector3 の cross、dot](https://docs.godotengine.org/en/4.5/classes/class_vector3.html)|接線どうしの最短回転と面の向きを確認。公式文書 CC BY 3.0、参照のみ。幅・補間の上限は本試作の比較で定めた。|

## 実行手順

[前版の手順](../filaments/README.md)どおりに指定版からゲーム用データを生成する。原本5点、変換結果12点、テスト機材は前版と同一。試験時は先に標準カーソルを実描画して目視確認し、未確認・異常なら画面操作を行わない。終了後も同じ確認を行う。常設先とは別のD上の試験先で一式を差し替え、試験用ショートカットを維持。セーブとログも試験用。以下は game/p2 からの再検査。前版の base はP2.43の固定点から別途再現したものを使う。

```powershell
python build.py --godot $godot --out "$scratch/export"
python -B locks/audit.py $ff --strips
python -B locks/replay.py $godot $bake "$scratch/replay" --strips
python strips/static.py "$oldReplay/base" "$scratch/replay/base"
```

自動操作は以下の順で行った。保存済みの実行結果で再検査する場合は不要。初回の証拠作成時のみ、別の作業コピーで `locks/collect.py` に `--strips` を付けて動画と静止画をまとめる。

```powershell
foreach ($case in 'body/bench','body/groom','full','restore') {
    python play_win.py $link $exe P2.44 "$runs/$case" --suite ($case.Split('/')[-1])
}
New-Item -ItemType Directory "$scratch/optical"
python groom/optics.py "$runs/body/groom" "$scratch/optical"
python filaments/compare.py "$scratch/optical" --collect "$runs/body/groom"
python -B locks/replay.py $godot $bake "$scratch/trace" --record "$runs/body/groom/run.jsonl" --strips
```
