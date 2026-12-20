# 耳下から肩までの長さを調整する

P2.51dの[根元と束の比較](../temple/README.md)を引き継ぐ。男女それぞれの肩と頭の支点を実行中のワールド座標から頭の局所座標に戻し、肩の上の最短区間と鎖骨の前後へ落ちる束を分けた。頭の回転と肩挙上で変化するため、直立時だけで長さを決めない。参照はLIVSの試験ログと同じBlenderのClump・Curl Hair Curves。新規外部素材なし。

1. `b8245ffa86a64fe0477ac04317a1122cfb2c3a04` の master/Hair.blend が加工前。新規出力パスを指定し `blender --factory-startup -b -Y prior/Hair.blend --python-exit-code 1 --python game/p2/src/shoulder_fall.py -- Hair.blend` を1回実行する。現行の master/Hair.blend は処理済み。曲線を直接編集できる。
2. 変えたのは長髪の左右各52本の制御点9〜16。初期8区間と軽量側の根元、短髪、カール、人体は固定。TM4は同じ真横の画角で標準と軽量の下側、TM5は短い首と肩上げの同時操作を重点検査。性能予算と照明は維持。
3. [a](pilot/a.jpg) は首が短い条件などで肩を横切った。[b](pilot/b.jpg) はさらに伸ばしたため安静時にも交差。[c](pilot/c.jpg) は女性の短い首と肩挙上で交差。各 pilot のログは予備試験で交差が見つかった行だけを記録。リグ・髪型・体型・フレーム・交差対数・曲線番号の順。実行ビルド合格とは分ける。
4. [d](pilot/d.jpg) は肩の前後へ抜ける部分だけ長さに段階を設け、両側面の中ほどを短くした。Godotのソース実行ではP2.51dの長髪の耳下の隙間が標準M 142→118、F 89→72 pxになった。髪全体の実在感、浮き、貫通を一つの画素指標で判定しない。Win64でも同条件の検査を実施。
## 再現条件

編集・ビルド入力は `b6af17c0bf451006ce5495de572753f5ba545408`。P2.51dの[台帳と検査手順](../temple/README.md)を継承し、P2.52dの実行結果を別フォルダに出す。カメラ、モデル、描画設定、予算は前回と同じ。Dの専用試験先の旧5ファイルとリンクを確認後、空のNext52へ展開。全ファイルと個数を照合し、旧版をPriorTo52に退避して入れ替えた。常設版に変更なし。補助ポインターは停止せず、前後に標準矢印とI字の明暗背景上の実描画を検査。

```powershell
# 専用試験領域で $p は game/p2、$godot は 4.5.1 stable、$ff は ffmpeg
python "$p/build.py" --godot $godot --out export52d
# 旧版と新版を別々に同じ手順でベイクした12点を比較
python "$p/lower/isolate.py" stage51dproof stage52dproof
# 更新後、専用リンクと試験フォルダのみ。カーソルの実描画未確認・異常時は実行しない
foreach ($s in 'bench','full','restore','drape','groom') {
    $dest = if ($s -in 'full','restore') {"runs52/$s"} else {"runs52/body/$s"}
    python "$p/play_win.py" trial/LIVS.lnk trial/Playtest/LIVS.exe P2.52d $dest --suite $s
}
# 以下の生成は空の出力先に対して実施
$ev = "$p/evidence/lower52"
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/cranial/roots.py" -- stage52dproof "$ev/roots.csv"
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/drape/live.py" -- runs52/body/drape "$ev/drape.csv"
# 同じ条件のP2.51dとP2.52dで取得したdrape出力を比較
blender --factory-startup -b -Y --python-exit-code 1 --python "$p/lower/tips.py" -- runs51/body/drape runs52/body/drape "$ev/tips.csv"
python "$p/locks/replay.py" $godot stage52dproof replay52 --lower --record runs52/body/groom/run.jsonl
Copy-Item replay52/*.csv $ev
python "$p/temple/collect.py" runs52 $ff --lower
python "$p/temple/short.py" runs52 $ff --lower
python "$p/groom/optics.py" runs52/body/groom $ev
python "$p/filaments/compare.py" $ev --collect runs52/body/groom
python "$p/cranial/side.py" $ev --collect
python "$p/temple/mask.py" --collect --lower
python "$p/temple/collect.py" --hashes --lower
# 固定済みの成果物だけを監査する場合は最後の1行
python -B "$p/temple/audit.py" $ff --lower
```

## 毛先の測定

[TM5の2,304行](../evidence/lower52/tips.csv)は、P2.51dとP2.52dで男女、近遠、8体型、72フレームの姿勢と皮膚のバイナリが全件同一であることを先に確認。変更された標準104本、軽量52本について、変形後の各リボンの最終断面の中心から最も近い皮膚三角形への距離を求めた。頭皮や耳なども対象になるため全てが肩までの距離とは限らない。モデルの中心線を測っており、透過処理後の見える先端とは差がある。

|区分|前回 mm|今回 mm|今回の最短 mm|
|---|---:|---:|---:|
|M 標準|49.27|39.44|3.11|
|F 標準|62.41|56.74|3.39|
|M 軽量|50.05|40.42|5.26|
|F 軽量|62.53|56.68|4.56|

前回・今回の値は各フレームの全変更毛先の中央値を取り、各区分576件で再度中央値を取った。最短値は全対象の最小。近づけること自体を合格条件とせず、[面交差と折り返し](../evidence/lower52/drape.csv)と[実画面](../evidence/lower52/drape-0-1-19.jpg)を併用する。固定区間の交差は692〜1,196組。区間外の皮膚との交差は0、最大隣接面角度は74.796°。髪同士の交差を網羅していない。旧版の再構成と同様に、今回の再構成[72ファイルのハッシュ](../evidence/lower52/replay-inputs.log)と一致した入力の計測表を使った。

## 外観と残課題

[TM4の画面測定](../evidence/lower52/side.csv)で y=390〜474 の前後の束の開きは、各行の最長間隔の中央値で標準M 142→118 px、F 89→72 px。軽量M 140→89 px、F 87→62 px。最も開いた行は標準M 156 px、F 106 pxで変わらない。[同じ領域内の固定窓](../evidence/lower52/mask.csv)の暗い暖色画素率は標準でM 17.02→40.80%、F 6.32→41.54%。影なども入るため両方の値と画像を使う。

[正面から毛先までの画素領域の近遠一致度](../evidence/lower52/paired.csv)はM 89.922→89.698%、F 89.706→89.348%と小幅低下。後ろへ広がる束、肩に近づく手前の密度、前髪とつむじは未達。次は長い束と中間の束の間をつなぎ、横方向の開きの最大値と近遠の正面の一致度を一緒に点検する。本人の試遊は未検証。
