# P2.50f　後頭部・環椎・下顎

開始時のレビュー枝と手元は [0617db2](https://github.com/mereep11001zzz-sketch/livs/tree/0617db2339ec51fcacba25e422d2af6f413976e7/game/p2) で一致し、未コミット変更なし。P2開始点 bb2e74f。前段の[体軸候補とその検査](https://github.com/mereep11001zzz-sketch/livs/tree/0617db2339ec51fcacba25e422d2af6f413976e7/game/p2/axial)はこの固定点の旧原本と実行する。[現在の成人原本](../master/Adults.blend)では、男女の脊柱・胸郭・肩甲骨に続いて頭蓋底、後頭顆、眼窩、上顎、下顎、頸椎と口腔内を変更した。P2-01・02・03・06、H02・03・07・09の部分試験。

| 参照箇所 | 決めたこと・試験 | 利用条件・区分 |
|---|---|---|
| [OpenStax Anatomy and Physiology 2e §7.2 図7.8a・図7.11](https://openstax.org/books/anatomy-and-physiology-2e/pages/7-2-the-skull) | CR1　下側から大後頭孔の両脇の後頭顆を確認。矢状断で上顎、口腔、下顎、頭蓋底を分け、口腔内壁との交差も数える | CC BY-NC-SA 4.0。画像・寸法・形状の転用なし。解剖学的関係の参照のみ |
| [同 §7.3 図7.25](https://openstax.org/books/anatomy-and-physiology-2e/pages/7-3-the-vertebral-column)と[前段の資料](../axial/README.md) | CR2　環椎の左右の関節面と軸椎の歯突起を別に検査。後頭顆下面と環椎上面が貫通せず、両側で向き合うことを確認 | 同上 |
| [Kinematics of the upper cervical spine in rotation, 2004, PMID 15087810](https://pubmed.ncbi.nlm.nih.gov/15087810/) 抄録の結果欄 | CR3　頭蓋と環椎の相対回旋が小さく環椎と軸椎の間に回旋が生じる関係を適用。頭部と環椎を一緒に駆動し、C2に旋回入力の40%、C3〜C5には段階的な追従を与えた。入力±1 rad時、C1とC2の差は約34.4° | 抄録参照のみ。論文・画像・被験者データの同梱なし。配分は本モデル用の近似で、側屈・伸展の連成は未再現 |
| [開口と瞬きの台帳](../face/README.md) | CR4　既存の下顎の支点・回転・滑走とまぶたの経路を利用。顎形状と表情入力を分離 | 外部素材の追加なし |

## 失敗と修正

- [P2.49b](baseline.csv)の304件はすべて頭部の交差あり。旧版の頭部と環椎の距離は環椎頂点から頭蓋表面への最近傍、旧版で独立していなかった顎は−1。新版の左右別関節面の測定と区別する。
- [初回取り込み](failed-bake.log)で肘の補正の範囲外に差分が生じた。口腔編集を凍結姿勢の参照座標にも適用し、元の検査を維持。[最初の動作検査](first.csv)で女性の下顎と皮膚が24件、軽量の首が4件交差した。顎幅の差分を下顎骨にも加え、喉に及ぶ下顎の影響を首へ移した。眼窩の後壁と頸椎の長さも調整。
- [修正後](revised.csv)と[前段と同じ212件](axial.csv)を検査。接合の試験目標は、左右の距離が0より大きく2 mm未満、向き合う部分の面積が正、当該面の交差が0。人体寸法の規格値ではない。対象は2体、標準・軽量、[18設定](poses.gd)、うち基準と4複合はそれぞれ10姿勢。その他は安静と首振り・閉眼・開口の複合の2姿勢。安静復帰の座標ハッシュも照合。
- [測定](inspect_pose.py)は骨の最終座標と表面三角形を使用。関節の下面外周14点から上面三角形までの最小距離、下面を中心から分割した各三角形の重心から上面へ2 mm以内で到達した面積を測る。骨同士の接触圧や軟骨の厚みは未検証。頭頸部の自己交差はC5より高い面のうち頂点を共有しない組を対象とした。重なった同一骨の構成部品までを結合した医学模型への統合は未実施。眼窩、鼻、歯槽、顎、頸椎の細部は簡略化している。

### CR5　表情の回帰検査

[直前のソース](https://github.com/mereep11001zzz-sketch/livs/tree/f6235106ef1443cba9f410bb6ac5cb0929677f92/game/p2)では頭頸部の試験を通過したが、[別の表情試験](oral-failed.csv)で通常の成人2体の舌と内壁が528条件すべてで交差した。初回の[書き出し記録](unreleased.json)を保存し、ZIPは配布していない。[P2.48aでも再測定](oral-before.csv)し、女性の標準リグと前腕差の軽量で、全顔項目を負側にしたときに鼻の下で計66件の自己交差があった。M軽量の正側にも4件あり、全体で70件。

舌の領域を保ち、口腔の奥だけを前方へ寄せた。鼻翼の下から上唇までの短い辺も残した。[中間版](oral-partial.csv)ではF軽量の開口終端で2条件が残ったため、女性の口腔内壁の後半を簡略化対象から外した。体の他の部分が削られないよう、[書き出し](../src/bake.py)で原本別の縮減率を再調整した。[1.37 m未満の安静時形状](body.log)はP2.48aとの頂点順・三角形を比較。[表情の再検査](oral.csv)は4種類のリグ、各2解像度、4設定、3動作、11段階の計1,056条件で、眼球、舌、上下の歯と皮膚を照合した。これは限定した目・口の検査で、咬合の妥当性と全身の形状が正しいことは保証しない。

### CR6　髪と原本の再取り込み

[髪の原本](../master/Hair.blend)は前版のまま。頭皮の三角形を変更したため、顔の予備試験の作業先に残っていた旧髪6点はWin64の書き出し結果との比較で不一致となった。[hair_bake.py](../src/hair_bake.py) で元のガイドと簡略頭皮の両方に根元を再投影し、正式な今回の書き出し・別取得のソースからの再生成・試験作業先の全12点を比較した。目と口の単独検査では髪は使わない。

## 再現手順

game/p2 から実行。配布版を再生成する際は、検証したソースの成人原本をそのまま使う。造形をやり直す場合だけ、[旧原本](https://github.com/mereep11001zzz-sketch/livs/blob/0617db2339ec51fcacba25e422d2af6f413976e7/game/p2/master/Adults.blend)を別に取得し、Blender 4.4.0で次の順に新しい場所へ作成する。既存の原本には重ねない。

```powershell
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
New-Item -ItemType Directory "$work/axial","$work/head"
blender --factory-startup -b -Y $oldAdult --python-exit-code 1 --python src/axial_form.py -- "$work/axial/Adults.blend"
blender --factory-startup -b -Y "$work/axial/Adults.blend" --python-exit-code 1 --python src/cranial.py -- "$work/head/Adults.blend"
blender --factory-startup -b -Y --python-exit-code 1 --python cranial/reopen.py -- master/Adults.blend "$work/head/Adults.blend"
```

[原本の再照合](reopen.log)は、成人2体の親子関係と支点、8メッシュの頂点・面・形状キー・ウェイトなどを比較。保存時の表示状態を含むコンテナ全体は比較しない。

$stage は app をコピーした空の試験プロジェクト。Godot 4.5.1 stableと同版のWin64テンプレートを使用した。新規試験場所で次を実行する。$oldStage はP2.48aの同手順で作ったプロジェクト。

```powershell
python build.py --godot $godot --out $export
foreach ($n in 'Adults','Forearm','Growth') {
  blender --factory-startup -b -Y "master/$n.blend" --python-exit-code 1 --python src/bake.py -- $stage
}
blender --factory-startup -b -Y --python-exit-code 1 --python src/correct.py -- $stage
blender --factory-startup -b -Y master/Hair.blend --python-exit-code 1 --python src/hair_bake.py -- $stage
blender --factory-startup -b -Y master/Oral.blend --python-exit-code 1 --python src/oral_bake.py -- $stage
python cranial/below.py $oldStage $stage
foreach ($test in 'cranial','axial') {
  $env:LIVS_THIGH=(New-Item -ItemType Directory "$work/$test").FullName
  & $godot --headless --path $stage -s (Resolve-Path "$test/poses.gd") --quit-after 90 *> "$work/$test.log"
  if (Select-String -Path "$work/$test.log" -Pattern 'ERROR:'){throw 'Godot error'}
  blender --factory-startup -b -Y master/Adults.blend --python-exit-code 1 --python cranial/inspect_pose.py -- $env:LIVS_THIGH "$work/$test.csv"
}
$env:LIVS_FACE_OUT=(New-Item -ItemType Directory "$work/oral").FullName
& $godot --headless --path $stage -s (Resolve-Path face/sweep.gd) --quit-after 90
blender --factory-startup -b -Y --python-exit-code 1 --python face/intersect.py -- $env:LIVS_FACE_OUT $stage
python cranial/verify.py
```

[検査結果](verify.log)は提出した4段階の結果を照合する。前版からの差分確認では編集原本を含むコミットを固定し、古いCSVに現在のモデルの結果を代入しない。

## Windowsの再試験

比較に使った環境はWindows x64、Core i9-10850K、RTX 2070 SUPER、1152×648。[予算](../PROTOCOL.md)は従来のまま。エディター不要の5点を新しい専用試験先で確認する。ここでは `D:\LIVS-P2-bb2e74f\trial` の試験リンクと Playtest を使用。P2.48aとP2.50fの両方をファイル表で照合してから、ディレクトリ単位で交換した。EXEは共通で、PCKが変わる。起動後は同一のリンク、実パス、PID、両ハッシュ、画面の版、終了イベントを検査する。通常の試遊先や個人の保存先は使用しない。

[開始前](../evidence/cranial50/before.png)と[終了後](../evidence/cranial50/after.png)、髪の試験の[前](../evidence/cranial50/hair-before.png)と[後](../evidence/cranial50/hair-after.png)で、専用の作業場所から `python game/p0/tests/cursors.py` を実行し、明暗両方の標準矢印とI字の実描画を読み取り専用で確認。異常・未確認時は画面操作を始めない。補助ポインターを維持した。

以下は新しい試験作業ツリーから実行する。$runs は空の専用保存先、$link と $exe は専用試験リンクと検証した実体。$ev は今回の収集先。既存の証拠の監査だけなら最後のコマンドを使う。収集時は操作前後のカーソル画像、出力ログ、再取得ソースのコミットと12点の再生成記録も用意する。

```powershell
$ev='evidence/cranial50'
foreach ($case in 'body/bench','body/cranial','body/face','body/thigh','full','restore'){
  python play_win.py $link $exe P2.50f "$runs/$case" --suite ($case.Split('/')[-1])
}
$raw="$runs/body/thigh"
blender --factory-startup -b -Y master/Adults.blend --python-exit-code 1 --python cranial/inspect_pose.py -- "$runs/body/cranial" "$ev/contact.csv"
blender --factory-startup -b -Y --python-exit-code 1 --python thigh/intersections.py -- $raw "$ev/live.csv"
blender --factory-startup -b -Y --python-exit-code 1 --python hip/surface.py -- $raw "$ev/surface.csv"
blender --factory-startup -b -Y master/Adults.blend --python-exit-code 1 --python pelvis/check.py -- $raw "$ev/pelvic.csv"
blender --factory-startup -b -Y master/Adults.blend --python-exit-code 1 --python thigh/areas.py -- $raw "$ev/areas.csv"
foreach ($test in 'axial','depth'){
  blender --factory-startup -b -Y master/Adults.blend --python-exit-code 1 --python "hip/$test.py" -- $raw "$ev/$test.csv"
}
python pelvis/folds.py $raw "$ev/folds.csv"
python pelvis/witness.py $raw > "$ev/witness.log"
blender --factory-startup -b -Y --python-exit-code 1 --python cranial/roots.py -- $stage "$ev/roots.csv"
# 髪の試験前にカーソルを再確認
foreach ($name in 'drape','groom'){
  python play_win.py $link $exe P2.50f "$runs/body/$name" --suite $name
}
# 操作終了後に再確認
blender --factory-startup -b -Y --python-exit-code 1 --python drape/live.py -- "$runs/body/drape" "$ev/drape.csv"
python groom/optics.py "$runs/body/groom" $ev
python filaments/compare.py $ev --collect "$runs/body/groom"
python -B locks/replay.py $godot $stage "$work/replay" --cranial --record "$runs/body/groom/run.jsonl"
Copy-Item "$work/replay/*.csv" $ev
python thigh/collect.py $runs $ffmpeg --cranial
python cranial/side.py $ev --collect
python thigh/collect.py $runs $ffmpeg --cranial --part hashes
python thigh/audit.py $ffmpeg --cranial
```

試験時の皮膚と毛束は描画直前の頂点・変形量を使う。頭皮への固定部分と毛幹を分離した。[長髪の複合動作](../evidence/cranial50/drape.csv)では全フレームの皮膚ハッシュを照合。[3髪型の共通動作](../evidence/cranial50/replay.csv)は実機入力の再構成による検査。GPUからの全頂点読み戻しは行っていない。[4透過方式](../evidence/cranial50/optics.csv)の明度二階差、暖色領域の欠落率、描画順の反転による差は比較指標。毛の自然さや個体の識別性の合格には用いない。

### CR7　実機の観察結果

[監査](../evidence/cranial50/audit.log)はWindowsの試験用リンクを使った8プロセスを照合した。全身と復元、頭頸部、表情、股関節、長髪、3髪型の動画を合わせて6,909コマ。対応する276枚との明度差も確認した。[別作業先での再取得](../evidence/cranial50/retrieval.log)ではZIP、全5点、編集原本、動画と静止画、収集した証拠398点のハッシュを再検査。本人試遊は未検証。

| 検査 | 結果と限界 |
|---|---|
| [左右の接合](../evidence/cranial50/contact.csv) | 386件で面間距離は0.84996〜0.85009 mm。表示に用いた中心間の値と面から測った距離との差は最大0.00048 mm。実際の軟骨と関節面の厚みまでは検証していない |
| [表情](../evidence/cranial50/face.log) | 866コマで閉眼時の隙間は最大0.475 mm、開口20.79〜22.88 mm。開閉の途中、同時入力、復帰を照合 |
| [頭皮](../evidence/cranial50/roots.csv) | 根元6,816点の最大距離は約0.000134 mm。長髪の複合動作では最大0.001153 mm |
| [艶と長さ](../evidence/cranial50/paired.csv) | 長髪の毛先まで含む画像の暖色領域は近遠一致度がM 88.886%、F 88.261%。眉や陰影を含む。毛束数は720から416になり、側面と毛先の見た目が変わる |
| [透過](../evidence/cranial50/optics.csv) | 6条件平均。Fringeの二階差5.236、欠落率0.606%、描画順反転で明度差12超の割合0.640%。Blendでは二階差3.133、反転差12超37.026%。Fringeを比較候補として継続 |
| [側面](../evidence/cranial50/side.csv) | 1152×648、視点1.56 rad、無表情。各水平線で4画素以上連続する暗い暖色の区間を取り、隣接区間の間の最大幅を計算。縦390〜474画素の長髪の標準版で中央値はM 138 px、F 83 px。肌や陰影を含むため、頭皮からの物理距離や合否の閾値には使わない |

次は前髪と後ろ髪の間にある側頭部の流れを、耳周りの余裕と一緒に修正する。頭頂と同じ横顔の比較・近遠・動作中の体表との交差を再検査。頭蓋と全身の内部の細部、全体型の境界、子ども専用の形態、人体の自然さも未達。
