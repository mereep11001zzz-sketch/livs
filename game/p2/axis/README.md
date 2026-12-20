# P2.42　親指の向きと手首の見え方

P2-01、02、03、06、H02・H08・H10。リモートと手元の [P2.41](https://github.com/mereep11001zzz-sketch/livs/tree/bcfb1699590c44f895c627a2778df015e7eeb6fb/game/p2)は開始時に一致。未コミットの変更なし。制作には上記保存点の Adults.blend、Forearm.blend を使用。P0、P1、成長用モデル、髪、口腔は変更しない。

## 参照・試験・権利

- Tang、Christophel、Li [Kinematics of Thumb Opposition](https://isbweb.org/images/conf/2005/abstracts/0273.pdf)、ISB 2005、273頁。図2の指先の軌跡と法線、図3の回旋・曲げの関係に対応する本文・図説を確認。図版の抽出は失敗。男性3人の動きの値は基準にせず、対立の途中と保持を分け、末節の向きと3関節それぞれの局所回転を同時に記録する判断に使用。[マーカーによる運動推定の別論文](https://pmc.ncbi.nlm.nih.gov/articles/PMC3708711/)は認証画面で止まり、未確認。図・被験者データ・コードの転載や同梱なし。
- [関節の区別と文献](../thumb/README.md)・[ISB手首座標系と前版での計測](../wrist/README.md)を継続。Wristは肘→手首→中指の付け根の2本の向きが成す角度。Thumb bendは中手骨と基節の長軸角度。CMC・MCP・IPは親に対する合成回転で、臨床の屈曲角度や限界を示さない。
- [前版の判定](../thumb/drive.md)を維持。両側の隙間は絶対値2 mm以内、両側各6 mm²以上、保持限界0.3924 N以上。0.05 mmを超える小物への侵入と検査対象の三角形の交差は0を要求。手の骨長の誤差は0.1 mm未満、姿勢の再計算とパネルの角度の差は0.15度未満。複合体型での保持時は男女とも前版に比べMCPの合成回転を下げ、CMCやIPに同じ負担が移っていないことと圧縮前の接触面の法線を調べる。

## 原本と操作

[編集処理](../src/thumb_plane.py)は基部とIPを結んだ線のまわりにMは34度、Fは43度、左右鏡映で安静時MCPの位置を変更する。骨長の維持と外皮に収まる範囲を検査して選んだ造形上の試作値。安静時の支持層と腱は未完成で、組織から導いた角度ではない。各骨を剛体回転し、Mでは干渉した親指の中手骨と小指の基節骨の反りも局所調整。[ゲーム内](../app/actor.gd)で手を伸ばすときに中手骨と基節の軸まわりの回転を分け、末節の向きを逆算して指腹を合わせる。直交投影で前腕が短くなっていたため、通常の把持は視点も変更。

**G** で小物に手を伸ばし、**9** で[把持の拡大](../app/pinch_panel.gd)。**T** で指の腹、側面、反対側。**L** で同じ姿勢の皮膚と骨を比較。内部層がない専用前腕は皮膚のみ。**N** で近遠、**K** で運搬、**G** で離す。拡大中は左手と前腕を切り出し、手首から肘へ116 mmの面で表示を切る。通常表示と同じ圧縮シェイプを使用。補助表示を閉じるには **9**。**E** で腕全体を確認できる。

## 失敗からの修正

- P2.41のまま親指の平面を回す量だけ15％減らすと、短縮した352例中106例で骨と外皮が交差した。2本の骨の長さを変えた試作は採用せず、関節面の向きを変換する方法を選んだ。
- 前版を種にした[追加例](held-out.json)でMの長い指と薄い掌を組み合わせ、手を閉じたときに両小指が外皮に当たった。[旧版](old-enclosure.csv)でも同条件で再現した。支点を変更した最初の原本では[手幅と厚みの交差試験](first-grid.csv)でMの親指中手骨と外皮が24件交差。骨幹の反りを調整し両方を再試験。
- [基部側へ29度の軸回転を加える案](roll.csv)はMCP全体の回転量を減らしても、保持時にMCPの軸まわりのねじれが最大M 33.90度、F 41.35度に増加。最終案では基部側の追加を7度、基節側をMで10度、Fで13度とした。初期試写で前腕の切断面が階段状になり、最終姿勢に直交する平面を採用。
- 固定前のGodot 4.5.1ヘッドレスで追加例792件、手幅と掌厚1,144件の骨と外皮の交差0。固定後の結果は下記。

## 制作手順

次の手順はP2.41の master がある $prior と空の $out を指定する。リポジトリ直下で実行。現行原本への二重適用は不可。変換後の `Adults.blend` と `Forearm.blend` は master に収録。Blender 4.4.0。H01の成長比較とP0・P1には適用しない。

```powershell
foreach ($s in 'Adults','Forearm') {
  blender --factory-startup -b -Y "$prior/$s.blend" --python-exit-code 1 --python game/p2/src/thumb_plane.py -- "$out/$s.blend"
}
python game/p2/axis/compare.py $oldBake $newBake
python game/p2/build.py --godot $godot --out $export
```

## Win64での再試験

P2.41と同じ手の5項目の複合設定で、両者とも最初の保持と運搬の終わりを比較。角度は度。保持時の小物は32×36×85 mm。手と小物の距離は指の圧縮後に評価した。全身・手・専用前腕の動画は[試遊版と同じ保存点](../README.md)から取得できる。

| 保持時 | M 前版 | M 今回 | F 前版 | F 今回 |
|---|---:|---:|---:|---:|
| CMC | 105.17 | 99.81 | 94.33 | 91.86 |
| MCP | 84.35 | 69.10 | 99.43 | 72.22 |
| IP | 42.74 | 42.74 | 46.49 | 43.97 |
| MCPの軸まわりのねじれ | 10.09 | 11.81 | 21.04 | 19.17 |
| 手首の長軸角度 | 21.75 | 21.75 | 30.31 | 30.31 |
| 前腕の投影長 / 実長 | 44.4％ | 83.5％ | 39.6％ | 91.1％ |
| 運搬終端での投影長 / 実長 | 41.5％ | 58.6％ | 24.6％ | 69.9％ |

[前版の最終行列の再計測](prior.csv)・[今回の数値](../evidence/axis42/angles.csv)・[計算方法](metrics.py)。投影長は正投影での両支点の距離。同一照明で前腕が奥行き方向に向く問題を視点の変更で軽減した。実際の手首角の変化は0.001度未満で、手首の解剖学的改善を主張しない。通常の把持は水平角を−0.39から−1.37 radに変更。画面に投影した2支点と姿勢行列から予測した距離の誤差は588画面で最大0.00047 px。これは頂点の投影計算の整合性で、画像からサブピクセル精度で読んだ値ではない。

**残る問題**　Mは保持時の軸まわりのねじれが1.72度増えた。物を持たない基準体で手を閉じたときも、CMCはMで33.37→34.74度、Fで23.07→30.88度へ増加した。MCPの合成回転低下だけでは自然さは未達。母指球の厚み、腱の追従、拳の閉じ方、肘と手首の滑らかさも要検証。

### 動画と実測の対応

[フレーム表](../evidence/axis42/digits-stills.json)は0始まり。Tは角度、Lは皮膚と骨の切替。側面の皮膚と骨で外皮と全行列、投影座標が同じであることを[検査](inspect_pinch.py)。寄りの皮膚には通常表示と同じ指腹の圧縮を反映。MとFの計204保持画面では小さい側の接触面積が最小51.15 mm²、両側の符号付き隙間の絶対値は最大0.00036 mm未満。

| 対象 | 到達 | 指腹 | 横の皮膚 | 同じ姿勢の骨 | 反対側 | 軽量 | 運搬終了 | 解放済み |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| F | 290 | 303 | 316 | 329 | 342 | 354 | 386 | 416 |
| M | 446 | 459 | 472 | 485 | 498 | 510 | 542 | 572 |

[手の姿勢と圧縮](../evidence/axis42/digits-run.jsonl)・[864体分の外皮と骨](../evidence/axis42/live.csv)。骨長誤差は最大0.00019 mm。長軸角度と局所回転の表示用数値との差は0.04度未満。記録した頂点と変換行列から別プロセスで検算し、対象の骨同士・外皮・小物との交差は0。前腕の専用形状は[外皮のみ](../evidence/axis42/surfaces.csv)。

## 再現と再取得

[固定ソース](https://github.com/mereep11001zzz-sketch/livs/tree/db4f9af2299faac7330d2be911ebcb7660e887d6/game/p2)・[固定成果物](https://github.com/mereep11001zzz-sketch/livs/tree/4abc5f5eb47b080d90289a60a3c5211f56b1be99/game/p2)・[配布ファイルとハッシュ](../dist/LIVS-P2.42-Win64.json)。Dの使い捨て試験先に5ファイルを一式で配置。[同じ試験リンクとパス](../evidence/axis42/digits-result.json)でP2.41からの更新後に自動起動・操作・Esc終了。[全8プロセス・18条件](../evidence/axis42/audit.log)で負荷の仮予算超過なし。ただし最長48.91 msは上限50 msに近い。本人の試遊は未検証。標準カーソルの[開始前](../evidence/axis42/before.png)・[終了後](../evidence/axis42/after.png)の実描画は一致。既存のリンク・本人のセーブ・補助ポインターは維持。

[追加試験の再実行](headless.py)は Godot 4.5.1 stable とBlender 4.4.0を使用。通常と専用の各3,980件、[格子の1,404件](grid-samples.csv)、[前版を種にした972件](blind-samples.csv)、前回の[追加例1](prev0-samples.csv)と[追加例2](prev1-samples.csv)、ソース固定後の[新しい入力](post-source.json)での[成人](next-samples.csv)と[専用](nextX-samples.csv)を検査。合計14,224件は同じ中立姿勢などの重複を含む延べ数。骨の検査は専用と歩行・しゃがみを除く7,392件。検査した面の交差0。把持時のMCP最大は[前版](../thumb/result.csv)から[今回](result.csv)にM 84.83→69.10度、F 100.75→72.43度。ねじれの最大はM 12.16→12.62度、F 23.61→20.13度。

[再取得ログ](../evidence/axis42/retrieval.log)。固定後にソースを別作業先に取得して[原本5点から再生成](../knee/README.md)した12バイナリを配布時と照合。[旧版との比較](bind.log)も再実行。実行版の記録を取り直し、元の姿勢・専用前腕・親指・投影の4表を再計算した。追加体型はソース固定後の成人で3表を再生成して照合。下記は game/p2 で実行。$stage は app と再生成済みバイナリの一時コピーで、$ff はffmpeg。

```powershell
python axis/headless.py $stage --godot $godot --case next
python digits/audit.py $ff --axis
blender --factory-startup -b -Y --python-exit-code 1 --python digits/replay.py -- --thumb $stage evidence/axis42/hands.npz check.csv
blender --factory-startup -b -Y --python-exit-code 1 --python extremities/live.py -- --forearm $stage evidence/axis42/poses.npz check-x.csv
python axis/metrics.py $stage evidence/axis42 angles.csv
```

全8組を再計算する場合は --case next を省く。実機記録を新規に採取する場合は[手の試験](../digits/README.md)の版をP2.42、出力先を別の作業コピーの evidence/axis42 に替える。矢印と文字選択カーソルの実描画を前後に確認し、異常・未確認時は開始しない。digits/replay.py に --thumb --pack、extremities/live.py に --forearm --pack を指定する。angles.csv は digits-run.jsonl と hands.npz を使い、収録スクリプトの実行前に生成する。`python digits/collect.py $run $ff --axis` で動画・画像とハッシュを出力する。

P2では実際の組織からの体表、体型差と年齢、親指・手首の自然さ、髪の写実感と遠景の個体識別が未達。次の頭髪比較では、同じ生え際と分け目を近遠で維持し、現在見えている櫛状の毛先を重点的に検査する。
