# H08　掌・指・母指球・足の甲・かかと

開始時に [P2.31の保存点](https://github.com/mereep11001zzz-sketch/livs/tree/44d76ef8d47880e7f6d45bc305969a5c4a7a2cb5/game/p2) と codex/hl-00-review の先端が一致、作業差分なし。起点 bb2e74f66a2e0e174a323995937794d650efd16d。P2-01・02・03・04・06で再検査する。独立した成人の外皮・骨・筋・支持と専用前腕を複製し、成長比較用モデルは対象外。従来の Hand は掌の幅と厚さ、Digits は手全体の長さ、Toes は踵から足先までを同時に変えていた。

## 追加資料と判断

- [Okwumabua、Sinkler、Bordoni『Anatomy, Shoulder and Upper Limb, Hand Muscles』2023年7月24日版](https://www.ncbi.nlm.nih.gov/sites/books/NBK537229/?report=reader)。Intrinsic hand muscles の母指球の説明と Thenar Muscles の作用の項を確認。親指の対立は中手骨の向きが関係する。母指の基部と掌側の膨らみを調整し、指を曲げる姿勢とは分ける。簡略化した二節で実際の手根中手関節全方向の運動を再現したとは判定しない。H08・P2-03。本文の参照のみ。
- [Shuang ほか、PLOS ONE 19(5)、2024、e0303826](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0303826)。図1Dの説明および直後の踵骨と中足骨頭の同定手順を参照。後足と前足の底面を分け、足先の延長と支持する位置を別々に計測する。靴内の圧力や研究参加者の比率を素体へ転用しない。H08・P2-02・03・06。図・データの同梱なし。
- [従来の指腹の面積・滑りの試験](../grip/README.md)を継続。手・足の対照は自作の検査コード。PubMed 3583160 と PMC4397810 はこの調査で本文が開けなかったため根拠に数えない。

## 実装前の基準

1. 幅、厚さ、指長、太さ、母指基部を独立に編集。足は幅、甲の厚さ、足先の長さ・厚さ、踵を分ける。男女、近景と軽量、単変量の両端と中間・複合・別の組合せを比較する。入力による形状差は1 mmを超えることを試作の目安にする。手と足の相互漏れ、体幹の変化、手首・足首の支点移動は0.05 mm以内。長さは指の関節と足先の外皮で測る。指長で掌を伸ばさず、足先を伸ばしても踵を移動しない。
2. 支持中の左右の足の低い側は床から±2 mm以内、静止・しゃがみでは後足と前足もそれぞれ計測する。遊脚は別に残す。指の腹の左右隙間は±2 mm、押し込みの許容は0.05 mm。有効面積は双方6 mm²以上。試験荷重を支え、運搬中も接触を失わず、解放後は落下する。試験小物の寸法と初期位置は固定。姿勢ごとに手足の非隣接面の交差も調べる。失敗例は結果に残し、カメラと軽量化を分けて判定する。
3. 保存では編集値を別プロセスで復元し、持っていたものや一時動作は解除する。実行負荷は[既存の仮予算](../PROTOCOL.md)を使う。手足だけの通過でP2全体の自然さや解剖学的正しさは判定しない。

## 原本と変形

[成人](../master/Adults.blend) と [専用前腕](../master/Forearm.blend) の SkinM / SkinF に編集用シェイプキーを作成し、該当する骨や筋の代理形状にも同じ領域のキーを追加した。前腕専用原本の欠損側に指を足さない。Drive.M / F の segment_offsets には指の新しい支点位置への差を格納。Blenderの母指と示指の骨頭は従来のゲーム内で使われた支点に合わせた。層の全形状が関節の内側に収まることは未検証。手足にはまだ独立した脂肪・支持の内部原本が足りない。

| キー | 意味と今回の追従範囲 |
|---|---|
| Hand / PalmDepth | 掌の幅と厚み。手首を固定したまま中手側の幅・厚みと対応する支点を調整 |
| Digits / FingerPad | 指の付け根より遠い部分の長さと指腹の厚み。指腹は手の法線と指骨の影響度から編集。指ごとの長さ・周囲長を個別には調整しない |
| Thenar | 親指基部の支点と母指球。開閉の角度は別に制御 |
| FootWidth / Instep | つま先の外向きに合わせた足幅と甲の厚み。足首の支点を固定 |
| Toes / ToePad / Heel | 前足の延長、足先上部の厚さ、かかとの後方と側方の張り。HeelSeat は後足の底を1.52 mmまで下げる中立補正。元の足首からの全体伸縮を外した |

ゲーム内の **1** と **2** で手と足の編集へ移動。**[ ]** と **− ＋** で選択と変更。両端は形状の候補で、医学的な標準寸法ではない。F8 と 2 で左足の後足と前足それぞれの最低点を表示。境は中立時の前方40 mmの平面で、圧力値は推定しない。P2.31までの保存に含まれるHand・Digits・FootWidth・Toesは変更後の独立した造形として読み込まれるため、同じ数値でも見た目が変わる。

## 修正過程と事前検査

- [P2.31での対照](31-samples.csv)。右かかとが軽量男性3.016 mm、軽量女性2.138 mm浮いた。男性の足先を最大にすると後端が約8.71 mmずれた。旧版の足・手の形態差は骨倍率で生じるため、[最終頂点の差](31-intersections.csv)を参照。
- [A](32af-witness.csv) では2,360件中、手足の非隣接面の交差を269件で検出。指長を短くした女性では指腹外周の面が小物の角を切り、[親指側の符号付き隙間](penetration.csv)は約−0.415 mm。押し込み補正を外周の隣接域まで減衰させ、掌と親指の重みを調整。足の変形は軽量化と自己交差の修正をした後の座標で再評価し、作者がキーに加えた差を保持。
- [B](32bf-witness.csv) で交差65件。男性の足首の折れを避けて足幅の移行部分を下げ、握りの示指の向きと親指付け根の重みを修正。[C](32cf-witness.csv) で男性の近景に28件残った。軽量側では同じ頂点で三角分割が異なった。[近景の同じ590姿勢](triangulation.csv)に分割だけ変更した対照で交差が消えた。そこでSkinMの thenar_diagonals に4面の分割方向を記録して取り込み時に揃えた。
- Dで原本から書き出し直し、[成人](32df-samples.csv)・[専用前腕](32dv-samples.csv)の各2,360件。男女×近遠で各45組の形状を使用。静止、開閉、しゃがみ、歩行と、手を変える条件の接近・保持・運搬を含む。[成人の交差](32df-intersections.csv)・[専用前腕の交差](32dv-intersections.csv)は両方0。保持・運搬の接触面は試験荷重を上回った。両端の入力で手足の相互漏れ・手首と足首の移動は0.05 mm以内。三角面の共有頂点がある折れと、手足以外の領域はこの集計の対象外。位置はmm、面積はmm²、limit はN。**別組合せ reserve も修正中に再検査したため未見の証拠には使わない**。
- [画面操作の予行](preflight32d.csv)は描画待ちをプロセス待ちに置換した作業コピーで採った1,267組。実行版の合格には使わない。Win64では別途、同じ入力で実形状と画面を照合した。

## 実機の編集・運搬・復元

Dの専用試験先でP2.31の全5ファイルを確認し、P2.32の5ファイルに差し替えた。[旧版](../evidence/coverage31/groom-result.json)と[新版](../evidence/distal32/extremities-result.json)のリンク・実行先・EXEは同一、PCKと画面IDを更新。[操作前](../evidence/distal32/before.png)と[終了後](../evidence/distal32/after.png)の標準矢印とI字は同じ描画。自動試験で、本人の試遊は未検証。

- [808フレーム](../evidence/distal32/extremities-run.jsonl)の先頭で全10項目を単独に−1、0、＋1へ変更。続いて [10項目を同時に変えた個体](../evidence/distal32/edited.json)で歩行、しゃがみ、開閉、把持を実行。近遠の手足の画面表示と左右の後足・前足の最低点を分け、静止としゃがみでは最大1.496 mm。歩行中は低い側の床との距離を検査。圧中心や荷重配分、滑りの判定は含まない。
- [手足の表面と小物](../evidence/distal32/live.csv)は表示した延べ1,267体で採取。撮影ごとの同一姿勢を集約した[463件の座標](../evidence/distal32/poses.npz)を保持し、頂点順と三角面は変換後の各LODで再構成。指を含む手と足の非隣接面同士の交差、手と小物の0.05 mmより深い交差は0件。手と胴、手と足など検査範囲外の交差は別途必要。
- 試験中の把持は固定小物と左手。表のフレームは動画の先頭を0とした番号。保持時の面積は左右側面それぞれの最小値。隙間は補正を適用した後の値で実物の精度を表さない。

| 成人 | 保持〜運搬 | 解放済み | 親指 mm² | 示指 mm² | 最大絶対隙間 mm |
|---|---|---|---:|---:|---:|
| M 近景 | 362〜393 | 423 | 79.847 | 157.793 | 0.00021 |
| M 軽量 | 655〜686 | 716 | 80.425 | 157.826 | 0.00027 |
| F 近景 | 448〜479 | 509 | 51.220 | 124.054 | 0.00012 |
| F 軽量 | 741〜772 | 807 | 51.219 | 113.485 | 0.00009 |

773〜777で保持中の瞬きと保存を行い、[別プロセス](../evidence/distal32/reload-result.json)で10項目を照合。把持と瞬きが解除された。動画後半の[41フレーム](../evidence/distal32/reload-run.jsonl)も同一保存先。軽量の切替状態は保存対象外。[通常動作の回帰・18条件の負荷・2本の動画の照合結果](../evidence/distal32/audit.log)と[静止画番号](../evidence/distal32/extremities-stills.json)。

### 固定後の追加検査

[成果物](https://github.com/mereep11001zzz-sketch/livs/tree/c9969702d28a673a59214d799e87ef8f156cb61c/game/p2)を固定した後、そのコミットIDを種に10項目の[別の8組](held-out.json)を選んだ。各番号について種、ハイフン、番号を連結し、SHA-256の先頭10バイトを順に9で割った余りで−1〜＋1までの0.25刻みの値を作る。各組で成人男女と専用前腕、近遠、各18姿勢を検査。中立対照を含めて合計1,296件、うち新規1,152件。ヘッドレスでの[成人](32blind-samples.csv)と[専用前腕](32blindX-samples.csv)で接触の不足や手足の非隣接面の交差は検出されなかった。この検査後に原本やアプリは修正していない。未使用だった組合せの対照であり、一般の人間集団の分布、年齢や体節長との複合の検証にはならない。

[再取得ログ](../evidence/distal32/retrieval.log)ではGitHubから原本と配布物を取り直し、12ファイルの再生成、動画・画像とZIPを照合。再取得した表面座標と再生成した三角面を使い、live.csv をSHA-256まで再現した。

## 再現

game/p2 を基準とする。編集はmasterのコピーを使用する。Blender 4.4.0、Godot 4.5.1 stable公式コンソール版と同版テンプレート、Python 3.12、NumPy、Pillow、FFmpegを使用。新規生成を調べる場合に限り、[P2.31](https://github.com/mereep11001zzz-sketch/livs/tree/44d76ef8d47880e7f6d45bc305969a5c4a7a2cb5/game/p2/master) の原本を OLD に置いて次を実行する。OUT は空の出力先。ゲーム用の生成には保存済みのP2.32原本を直接使える。

```powershell
foreach ($m in 'Adults','Forearm') {
  blender --factory-startup -b -Y "OLD/$m.blend" --python-exit-code 1 --python src/extremities.py -- "OUT/$m.blend"
}
python build.py --godot $godot --out EXPORT
```

形状の検査は app を空の STAGE にコピーし、[変換手順](../locks/README.md)の BAKE を STAGE に読み替え、5原本の変換と補正を行う。STAGE 内の12個の bin と [manifest](../dist/LIVS-P2.32-Win64.json) を照合する。追加8組の場合は以下の実行前に `$env:LIVS_DISTAL_HOLDOUT="c9969702d28a673a59214d799e87ef8f156cb61c"` を設定し、出力先を別の空きフォルダーにする。通常はこの環境変数を未設定にする。初回対照はP2.31で LIVS_FAST を1にしたもの。後続は0で実施。

```powershell
$env:LIVS_FAST='0'
foreach ($variant in '0','1') {
  $env:LIVS_VARIANT=$variant
  $env:LIVS_DISTAL=(New-Item -ItemType Directory "sample-$variant").FullName
  & $godot --headless --path STAGE -s (Resolve-Path extremities/sample.gd) --quit-after 50
  blender --factory-startup -b -Y --python-exit-code 1 --python extremities/inspect_mesh.py -- $env:LIVS_DISTAL
}
```

[実機の安全確認と専用リンクでの差し替え手順](../locks/README.md)を適用。常設版と本人の保存先を使わず、画面操作前後に矢印とI字を目視。RUN はDの未使用の試験記録先。実行順に各試験先の同じ親フォルダーで保存と復元を対にする。

```powershell
foreach ($s in 'bench','extremities','restore') {
  python play_win.py LINK EXE P2.32 "RUN/body/$s" --suite $s
}
foreach ($s in 'full','restore') {
  python play_win.py LINK EXE P2.32 "RUN/$s" --suite $s
}
```

収録を組み立て直す場合は別作業コピーの空の evidence/distal32 に事前・事後のカーソル画像 before.png と after.png を置き、以下を実行する。原本と実行記録を再取得して検算する場合は最後の2行を使用。RECHECK.csv と live.csv のSHA-256を比較する。

```powershell
blender --factory-startup -b -Y --python-exit-code 1 --python extremities/live.py -- --pack STAGE RUN/body/extremities evidence/distal32/live.csv
python extremities/collect.py RUN FFMPEG
blender --factory-startup -b -Y --python-exit-code 1 --python extremities/live.py -- STAGE evidence/distal32/poses.npz RECHECK.csv
python extremities/audit.py FFMPEG
```
