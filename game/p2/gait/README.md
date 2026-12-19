# P2-03・06、H09　支持足の滑り

起点 [P2.32](https://github.com/mereep11001zzz-sketch/livs/tree/acafe365ae843b6022bbeebbc52aa211cb8a036b/game/p2) とリモート先端を照合。H08の足底高は静止としゃがみで許容内だった。歩行中に同じ足裏位置を地面に対して保てるかは別に調べる。

[Kovar、Gleicher、Schreiner、SCA 2002、Footskate Cleanup for Motion Capture Editing](https://graphics.cs.wisc.edu/Papers/2002/KSG02/cleanup.pdf) 2ページ図1と周辺の記述から、後足か前足のいずれか、または両方を複数フレームにわたり固定する考えを参照。図・データ・コードの転載や同梱なし。下記の2 mmはゲームの試験値で論文の規格ではない。

## P2.32の実機データからの復元

[画面と対応する姿勢](../evidence/distal32/extremities-run.jsonl)、[頂点](../evidence/distal32/poses.npz)、[判定コード](baseline.py)、[結果](previous.csv)。実行は game/p2 で `python gait/baseline.py BAKE previous-check.csv`。BAKEは[P2.32の再変換手順](../extremities/README.md)で作る。固定したP2.32版の行列とファイルを使うこと。

- 足の寄りは人物の前後位置が固定されるので、各フレームの歩行入力の補間値と実行版の速度0.83 m/s、毎秒30フレームで前進量を戻した。通常カメラでの直接計測とは別の復元値。連続する2枚で同じ足の同じ頂点が床から2 mm以内であれば、高さの合計が最小の頂点を選んで水平変位を計算した。該当なしは空欄。起動直後の姿勢や別のLODの座標をつながない。
- 試験は手足10項目を同時に変えた成人男女の近遠。歩行入力の42フレームを下表に集計。停止過程もCSVに残す。接触の代理指標で、荷重中心や床反力を測っていない。

| 個体・表示 | 該当する足の延べ組数 | 両足が床に近い枚数 | 中央値 mm | p95 mm | 最大 mm |
|---|---:|---:|---:|---:|---:|
| M 近 | 37 | 3 | 57.74 | 145.75 | 148.42 |
| F 近 | 38 | 3 | 56.30 | 139.69 | 142.56 |
| M 軽量 | 36 | 3 | 63.82 | 142.88 | 148.02 |
| F 軽量 | 37 | 4 | 62.26 | 136.70 | 142.07 |

男性近景の動画265→266で、右足の頂点12071はカメラ上の人物基準で前へ120.75 mm移動した。人物の移動27.67 mmも足すと148.42 mm。左右交替の直前に、接地中の足が身体の前進と同方向へ移動していた。現状の時刻による脚の振りと一定の前進速度は同期していない。**歩行は未達**。

## 次の同条件検査

地面に固定する支持位置と遊脚の着地点を分け、足首と膝の位置を体節長から決める。歩き始め・定常・停止・左右の切替を含める。補間された時刻、前進量、支持足の識別、床に対する座標を直接記録し、足の寄りと全身を照合する。支持足が同じ間は同じ接触点の水平差が1フレーム2 mm以内、床からの高さ±2 mm以内を試作の目標とする。足を浮かせて測定対象から外さない。指定した支持区間全体での累積ずれ、足首の急な移動、脚長の変化、遊脚の貫通、停止時の戻りも調べる。別体型、近遠、負荷と外観の確認を続ける。

## 動作を変える前の追加条件

P2.32の上記測定を保存した [db5d873](https://github.com/mereep11001zzz-sketch/livs/tree/db5d873924b08bb8731f418d9d8727680c3c343c/game/p2) から続行。開始時のリモートと作業先が一致し未コミットなし。

- [PM&R KnowledgeNow、Biomechanics of Normal Gait、2025-03-20改訂](https://now.aapmr.org/biomechanics-normal-gait/) の支持期・遊脚期と骨盤の動きの説明を確認。左右の接地が重なる区間を設け、遊脚側が前へ出るときの骨盤の回旋と傾きを観察する。[Thompson、Gait cycle terminology、2002-03-18](https://www.ouhsc.edu/bserdac/dthompso/web/gait/terms.htm)で相の区別を確認。[Chungほか、2010年、JNER 7:9](https://link.springer.com/article/10.1186/1743-0003-7-9)の図1に関する考察で、骨盤基準の上体と地面基準の上体を別々に確認する理由を確認。いずれもP2-03・H09。記述の参照のみ、人体データ・画像・コードの同梱なし。
- 両脚の実測体節長を保持。支持側をスケジュールで先に固定し、同一頂点で1フレーム2 mm以内、同じ接地期間の先頭から水平変位2 mm以内、足裏高±2 mm以内を試作の目標とする。前版の「連続2枚で高さ2 mm以内」も引き続き別集計する。体節長誤差はモデル空間で0.1 mm以内。停止操作後は前へ振り出した足を着き、後ろの足をそろえてから停止する。再生時の画面のフレームレートと計測時の歩行速度を分ける。
- P2.32と同じ手足10項目の入力を含める。左右とも支持と遊脚の交替、両足接地、膝の自然な向き、静止時の姿勢入力、反対に動く腕、骨盤と胸郭の向き、脚同士の干渉を調べる。姿勢制御と荷重の見え方は、実際の筋力・床反力の推定や力学的な安定性とは区別する。

## P2.33 の変更と結果

[判定条件の固定](https://github.com/mereep11001zzz-sketch/livs/commit/b144d717c9a81c7966c71b03bf4ea1e79fc7bab8)後、[歩行制御](../app/stride.gd)を変更。接地予定を先に決め、左右別の足首へ向けて股関節と膝を解く。開始・定常・停止で歩幅を変え、定常時の片足の着地間隔は0.52秒、歩幅0.396 m。各区間の前後10%で両脚を支持。地面基準で足先を傾け、膝の向きと伸展上限を補正する。上半身は骨盤と逆へ振り、体幹角度と静止時の寄せ方 WeightShift は保存する。身長入力は従来通り鉛直倍率、脚長の計測ではこの倍率を戻す。カメラは足元も人物に追従。位置は折り返さず進むため、非常に長く連続して歩いた場合の丸め誤差は未検証。

**Windows実行版**　[歩行ログ](../evidence/gait33/gait-run.jsonl)、[足ごとの表](../evidence/gait33/live.csv)、[静止画と番号](../evidence/gait33/gait-stills.json)、[実行時の表面座標](../evidence/gait33/legs.npz)。歩行動画の先頭714枚は30 Hzの固定刻みで操作し、次の41枚が別プロセスの復元。記録時間の長さは実時間の性能を示さない。

| 0始まりの動画番号 | 操作・検査 |
|---|---|
| 0–112 | 横。開始、左右の交替、停止して両足をそろえる。前進1.98 m |
| 113–208 | 斜め。骨盤と上体の反対向きの回転、腕と足の振り |
| 209–291、292–374 | 近景と軽量の足。P2.32と同じ10項目を併用 |
| 375–462、463–556 | 正面と軽量の斜め。体節長、左右の寄せ方を男女別に変更。421–426は歩行中の保存 |
| 557–599 | 2フレームだけ歩行入力。踏み出さず元の位置へ戻る |
| 600–713 | しゃがみ、低い姿勢で前進、停止して立ち上がる |
| 714–754 | 新規プロセス。寄せ方＋0.5と−0.75が残り、歩行入力が解除された状態 |

[検算](../evidence/gait33/audit.log)。各足の支持予定の先頭で最も低い頂点を選び、支持が終わるまで変更しない。直前との差 stance_dt と開始時との差 anchored は水平距離、plant_height は同じ頂点の高さ。全てmm。床に近い頂点が途中で入れ替わっても支持予定を短縮しない。ready では構図と人物を設定し、各試行の最終準備フレームから追跡する。股関節の基準高＋124 mmより下かつ中心から左右255 mm以内の基準頂点で構成した三角面を検査。共通頂点のあるペアを除く。全身や内部組織の交差、面の反転の試験は別途必要。

- 実機1,428体・左右2,856行。支持中の直前および開始時からの水平差は最大0.15992 mm、頂点高は最大0.5214 mm、体節長の誤差は最大0.00012 mm。検査した面の交差は0。横から見た定常歩行の片脚支持中央付近で、骨盤は支持側へM 32.93〜35.22 mm、F 31.61〜33.80 mm移った。胸郭との逆回転と、同じ側の腕と脚が逆へ出ることを確認した。
- 従来指標 shared_dt は床から2 mm以内に連続して入る同じ頂点の水平変位。10項目併用の42枚で各50組、最大はM近0.21869、F近0.18525、M軽量0.21905、F軽量0.18567 mm。P2.32とは速度・接地時間・該当数が異なり、旧版は前進を復元した値。P2.33では実行時のワールド座標を使用。
- 遊脚を含む1フレームあたりの最大変位は膝98.14 mm（504）、足首107.31 mm（45）。着地での後足から前足への荷重の移り方、蹴り出し、二重支持時の膝の曲がり、腕が体から離れた構えは要改善。姿勢と接地の数値をもって自然な歩行や実際の荷重の合格とはしない。

## 修正を繰り返した条件

[失敗した版の抜粋](failures.csv)。各試作で最初の交差と最大の交差、支持開始からのずれと旧指標の最大の行を収録。n_bad_frames はその形状で交差のあった枚数。重複あり。witness は交差した一組の元頂点番号。

- avariant では成長比率の計測モデルに手の重みが残り、近遠とも79枚全てで面の交差。足側48頂点の不要な重みを外し、安静時の交差を[Blenderで補正](../src/growth_contact.py)。bvariant はそれでも近遠で各17枚、bbounds は男性の短い脚で各1枚の交差が残った。正中付近の重み、軽量化、屈曲中の膝の向きを修正。成長比率の計測用で、年齢別の専用造形は未達。
- dbend はしゃがみを加えると支持点が最大21.91 mm移動。近景男性で34枚、軽量女性で62枚の交差。しゃがみの参照姿勢から骨盤の上下・前後位置を決め、歩行中は屈曲量を少し戻すことで修正した。

| 最終の別試験 | 延べ体数 | 支持開始からの最大変位 mm | 対象面の交差 |
|---|---:|---:|---:|
| [成人の基準・手足・体節](regular.csv) | 948 | 0.00018 | 0 |
| [体節など同時に上下限](limits.csv) | 632 | 0.00012 | 0 |
| [専用前腕・成長比較](variants.csv) | 474 | 0.00018 | 0 |
| [24・60・120 Hz](timing.csv) | 1,964 | 0.02044 | 0 |
| [手足変更としゃがみ歩き](bend.csv) | 316 | 0.15992 | 0 |

上表はGodotのヘッドレス検査。指定のない行は30 Hz。Windows実行版の映像で確認した範囲と分ける。

## 再現

game/p2 で Blender 4.4.0、Godot 4.5.1 stable公式版と同版テンプレート、Python 3.12、NumPy、Pillow、FFmpegを使用。原本編集はコピーで行う。最初のコマンドは成長比較モデルへの補正を再現する場合のみ、[P2.32](https://github.com/mereep11001zzz-sketch/livs/tree/c9969702d28a673a59214d799e87ef8f156cb61c/game/p2/master)の原本をOLDに置き、空のOUTに書く。ビルドでは同梱の編集済み5原本を使用。

```powershell
blender --factory-startup -b -Y OLD/Growth.blend --python-exit-code 1 --python src/growth_contact.py -- OUT/Growth.blend
python build.py --godot $godot --out EXPORT
```

app を空の STAGE にコピーし、[変換手順](../locks/README.md)の BAKE を STAGE に置き換え、5原本の変換と補正を行う。STAGE 内の12個の bin と [manifest](../dist/LIVS-P2.33-Win64.json) を照合する。

```powershell
foreach ($extra in '','bounds','variant','timing','bend') {
  $env:LIVS_GAIT_EXTRA=$extra
  $env:LIVS_GAIT=(New-Item -ItemType Directory "raw-$extra").FullName
  & $godot --headless --path STAGE -s (Resolve-Path gait/sample.gd) --quit-after 40
  blender --factory-startup -b -Y --python-exit-code 1 --python gait/check.py -- STAGE $env:LIVS_GAIT "check-$extra.csv"
}
```

[実機の安全確認と専用リンクでの差し替え手順](../locks/README.md)を適用。常設版と本人の保存先を使わず、画面操作前後に矢印とI字を目視。RUN はDの未使用の試験記録先。実行順に各試験先の同じ親フォルダーで保存と復元を対にする。

```powershell
foreach ($s in 'bench','gait','restore') {
  python play_win.py LINK EXE P2.33 "RUN/body/$s" --suite $s
}
foreach ($s in 'full','restore') {
  python play_win.py LINK EXE P2.33 "RUN/$s" --suite $s
}
```

収録を組み立て直す場合は別作業コピーの空の evidence/gait33 に事前・事後のカーソル画像 before.png と after.png を置き、以下を実行する。原本と実行記録を再取得して検算する場合は最後の2行を使用。RECHECK.csv と live.csv のSHA-256を比較する。

```powershell
blender --factory-startup -b -Y --python-exit-code 1 --python gait/check.py -- --pack STAGE RUN/body/gait evidence/gait33/live.csv
python gait/collect.py RUN FFMPEG
blender --factory-startup -b -Y --python-exit-code 1 --python gait/check.py -- STAGE evidence/gait33/legs.npz RECHECK.csv
python gait/audit.py FFMPEG
```
