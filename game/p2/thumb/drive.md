# P2.41　親指の対立と屈曲を別々に測る

[P2.40の固定点](https://github.com/mereep11001zzz-sketch/livs/tree/95621ddebbda42b94d7f8dc834668eb99ec2ca80/game/p2)から継続。開始時のリモート・手元は一致し未コミット変更なし。P2-01・02・03・06、H08。根拠と利用区分は[手根・指節](../digits/README.md)と[親指の資料と旧版の計測](README.md)に記載。外部モデルや追加データの同梱なし。編集原本5点は維持し、[ゲーム側の駆動](../app/actor.gd)と[計測表示](../app/digit_panel.gd)を変更。

## 制作と判定

- 旧版では2本の骨をまとめて親指の基部からIPに向かう軸の周りに回していた。今回は対立の向きを決めてから、骨が作る面の法線を軸に基節を回す。開閉では基部からIPへ向かう方向を保ち、2本に回転を分配。つまむ動作ではMCPを支える中手骨を安定させ、広げる途中は2本のなす角を安静時から5度減らし、つまんだときは1度減まで戻す。指先の向きは逆回転で合わせ、両面までの距離と圧縮を体型ごとに再計算。
- **4** の手の寄りの Thumb bend は親指の中手骨と基節の長軸がなす角。直線が0度。上の表のMCPは親骨に対する局所回転の大きさ。骨の向きと臨床上の屈曲は異なる。開閉は **H** または **,** と **.** で段階送り、骨は **L**、近遠は **N**。通常画面で **G** で到達、**K** で運搬、**G** で解放。
- 広く薄い掌では親指の基部近くで骨と皮膚が交差した。手幅が中立を超えた場合に限り、両側の親指の付け根の支持部分を既存の法線方向へ最大3.6 mm膨らませた。Fでは掌とのしわに入る頂点を除外。体型編集時の局所的な表面補正で、全身の脂肪層・腱・関節包の解剖学的再現は未達。
- 角度と補正量はいずれも試作用の値。手を閉じたときの長軸角度の変化は左右とも12度、物を挟む前後は4度を狙う。両側の隙間は絶対値2 mm以内、面積各6 mm²以上、保持限界0.3924 N以上、骨長誤差0.1 mm未満、角度の再計算と読取の差0.15度未満。対象の交差は0を要求。外皮と骨の接触試験でMCPの回転量や姿勢の自然さを合格にしない。

## 試作の失敗例

[試作ごとの集計](trials.csv)。当初は中手骨と基節の両方を回した。小物を保持できても、途中で骨が皮膚の外に出た。Web補助骨を節の移動量だけ平行移動しても残った。中手骨の向きを維持すると、短縮試験で交差が解消した。しかし[追加体型](held-out.json)の792件ではこの案と[旧版](prior-enclosure.csv)の両方で21件が交差した。特に手幅が広く掌の薄い4番・7番。掌の形の影響を分けるために手幅3段階と掌厚4段階を追加した。周囲全体の補正ではFの皮膚同士が交差したため、しわを除外して同じ検査を繰り返した。

## 実機の結果と未達

[ソース](https://github.com/mereep11001zzz-sketch/livs/tree/1124f0e9aee03b1c21a6b6de2a10ecbb190f7788/game/p2)と[成果物](https://github.com/mereep11001zzz-sketch/livs/tree/911af03a926787a9075119476e8890ae6787f53d/game/p2)。Godot 4.5.1 stable Win64、Blender 4.4.0。骨格と素材、変換処理はP2.40から維持。編集原本から生成した12バイナリを出力時と再取得時に照合した。試験はDドライブの専用フォルダーに展開し、専用リンクから実施。[開始前](../evidence/thumb41/before.png)・[終了後](../evidence/thumb41/after.png)の実描画は基準と一致。補助ポインターは停止せず、常設先や本人のセーブは使用しない。

| 測定 | 結果 |
|---|---|
| [Windows自動操作](../evidence/thumb41/audit.log) | 別PIDの8プロセスで実行先、同じ試験リンク、画面の版、ハッシュ、Esc終了を照合。18条件で仮予算内。本人の試遊は未検証 |
| [開閉・把持](../evidence/thumb41/live.csv) | 448画面、延べ724体。骨長誤差最大0.00022 mm。表示用の長軸角度と最終変換行列から再計算した角度の差は最大0.000295度。対象の外皮同士、骨と外皮、骨同士、小物への侵入は0 |
| [専用前腕](../evidence/thumb41/surfaces.csv) | 1,283体。外皮の自己交差と物への侵入は0。専用形状の内部は未実装 |
| [左親指のヘッドレス検査](result.csv) | [前版](baseline.csv)と同じ1,056行。圧縮を外した保持・運搬時の法線のずれは親指最大11.45度、示指最大7.57度。Fの保持時MCP合成回転は最大100.76度未満で依然大きい |
| [試験設定](../evidence/thumb41/edited.json) | 手の開閉中に保存。[別プロセス](../evidence/thumb41/reload-result.json)で手幅・掌厚・指長・親指基部・指腹を再現し安静復帰。全身試験で一時状態を除き、不正入力による上書きを拒否 |

[動画のフレーム番号](../evidence/thumb41/digits-stills.json)は0始まり。11→75で基準Mは40.36→28.36度、Fは50.85→38.85度。次に両方の手の設定を変え、Fは261〜290で到達、291〜316で運搬、346で解放済み。Mは347〜376、377〜402、432。つまむ直前から保持までの角度はFが48.58→52.58度、Mが39.75→43.75度。Fの保持時MCP合成回転は99.43度。実行版の全身や手の動きには、手首の曲がり、指の重なりによる見えにくさ、拳の閉じ方、腱や関節の追従の課題が残る。

### ヘッドレス検査

| 入力 | 外皮・接触 | 外皮の自己交差検査 | 骨の検査 |
|---|---:|---:|---:|
| 成人通常 | [3,980](all-samples.csv) | [0件](all-intersections.csv) | [0 / 3,080](all-enclosure.csv) |
| 専用前腕 | [3,980](var-samples.csv) | [0件](var-intersections.csv) | 対象外 |
| 手幅と掌厚 | [1,404](grid-samples.csv) | [0件](grid-intersections.csv) | [0 / 1,144](grid-enclosure.csv) |
| 前版を種にした追加体型 | [972](blind-samples.csv) | [0件](blind-intersections.csv) | [0 / 792](blind-enclosure.csv) |
| [固定後の追加体型](post-source.json) | [972](next-samples.csv) | [0件](next-intersections.csv) | [0 / 792](next-enclosure.csv) |
| 固定後の専用前腕 | [972](nextX-samples.csv) | [0件](nextX-intersections.csv) | 対象外 |

## 再現手順

[前回の手の試験](../digits/README.md)の版を P2.41 に替える。[ビルドと12ファイルの生成](../knee/README.md)は従来どおり。$stage は app と生成したデータの一時コピー、$run は新しい試験領域、$ff はffmpeg。試験ツールは成果物側のコミットを使用する。ソース固定時に追加した検査の assert の括弧漏れを修正し、同じ入力で再実行した。P2.35の検査に残っていた旧骨数も、足指と膝の追加後の実データで確認し、通常86・専用68と版別に照合する。ゲームと変換処理は固定後に変更なし。

[fold.gd](../digits/fold.gd)は通常と専用のほか、LIVS_THUMB_GRID=1、LIVS_DISTAL_HOLDOUTを前版の保存点または固定ソースの40桁に指定する試験を別々に実行。専用はLIVS_VARIANT=1。QUICK、FAST_CHECK、LIVS_FASTは未設定。以下はリポジトリの game/p2 から実行する。

```powershell
$env:LIVS_THUMB=Join-Path $work 'probe.csv'
& $godot --headless --path $stage -s (Resolve-Path thumb/probe.gd) --quit-after 100
& $godot --headless --path $stage -s (Resolve-Path thumb/panel.gd) --quit-after 10
python digits/audit.py $ff --thumb
blender --factory-startup -b -Y --python-exit-code 1 --python digits/replay.py -- --thumb $stage evidence/thumb41/hands.npz check.csv
blender --factory-startup -b -Y --python-exit-code 1 --python extremities/live.py -- --forearm $stage evidence/thumb41/poses.npz check-x.csv
```

新しい実機記録を別作業先に作る場合、前回の手順の出力先を evidence/thumb41 に替え、digits/replay.py の --pack に --thumb を追加し、収録は `python digits/collect.py $run $ff --thumb`。前後の標準矢印と文字選択カーソルの実描画を確認し、未確認や異常なら画面操作を始めない。既存の記録を上書きしない。

[GitHubからの再取得](../evidence/thumb41/retrieval.log)では固定点の全5配布ファイル、画像、動画3本と174点のハッシュを照合。ソースと試験先の一致を確認し、行末を正規化して上記3表を再計算・比較した。次はMCPの回転軸と手首の姿勢を調べる。
