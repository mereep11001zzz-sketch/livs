# P2-01・02・03・06、H08・H09　足の内部と接地

[起点P2.35](https://github.com/mereep11001zzz-sketch/livs/tree/d87d4b90b81a63b3799d86f55ad5686231394000/game/p2)とレビュー枝先端は同一、未コミットなし。成人の足に対して、骨・筋腱・支持層と外皮の接地を検査する。成長比較モデルは独立。P0・P1・人体の旧原本は編集しない。

## 比較前に確認した一次資料と使い方

- [Gray、1918年版、図269](https://commons.wikimedia.org/wiki/File:Gray269.png)の右足底面、[図290](https://commons.wikimedia.org/wiki/File:Gray_foot_bone_medial_view.gif)の内側面。両図の実物を確認。足根骨の並び、中足骨の放射、母趾2節と他趾3節、踵骨からの短い屈筋の経路を参考にした。Commonsではパブリックドメイン。参照のみで画像同梱なし。
- [StatPearls、Arches of the Foot](https://www.ncbi.nlm.nih.gov/books/NBK587361/?report=reader)の Structure and Function、内外の縦アーチの説明から、内側の列と外側の列、前後の接地を区別して検査。NCBI Bookshelf掲載版。記述の参照のみ。
- [Healthcare 2025、13巻24号3219](https://www.mdpi.com/2227-9032/13/24/3219)の図1の説明と表2、前足の超音波測定方法。35人の非荷重時の結果で、5か所を別に扱い中央の足底脂肪体を厚くする設計の参考にした。数値を外皮から骨までの厚みや歩行中の実測値に読み替えない。論文を参照、図表・原文・測定データの同梱なし。別の歩行時軟部組織厚の文献（PMID 10332627）は直開きで認証画面となり未確認。

## 変更前の計測と条件

[左足安静時の対照](before.csv)。[検査](baseline.py)では FootL が最大重みの内部面を皮膚と照合。近景は骨と皮膚の交差がM 173組、F 186組、筋と皮膚はM 33組、F 51組。足に割り当てた支持層がなかった。男女の外皮を別々に足の方向に合わせ、2 mmごとに足底と甲に当たる位置を測定。片方の骨をもう一方に倍率で転用しない。

片足の骨の構成は足根7、中足5、指節14。母趾球側から小趾球側と踵に支持層を設ける。前足・後足の皮膚は安静としゃがみで床から±2 mm以内、歩行は支持と遊脚を分ける。[P2.33の条件](../gait/README.md)も参照。近遠で安静、単独、複合、境界、原本固定後の別入力を比較する。対象の骨同士、骨と皮膚、支持層や筋の貫通と、支点や接地の変化を確認。アーチの形と接触の数値は荷重・筋力・足圧の実測と分ける。

## 原本・不具合と修正

- P2.35の通常成人を読み、[独立した足の断面](../src/foot_form.py)を[Blenderの原本](../src/foot.py)に構築。Structure・Muscle・Support の各オブジェクトに部品名と頂点範囲を持たせた。FootL/R に剛体追従し、同じ足幅・甲・指・踵・足首の変形を適用。外皮の頂点、足首の支点、手と顔を維持。旧足の骨と筋だけ外し、前腕の内部層の範囲を補正。切替時だけ内部を描画。近遠とも検査用の内部は同じ解像度。
- 初稿では小趾先端や前足の支持層が皮膚と交差した。足指を別々の中心に合わせ、局所の高さと幅を修正。足底から見て第2・3のパッドを両端より厚く設計。Mの第1は8.6から7.8 mmへ修正。支持層は実際の連続した足底の脂肪組織と隔壁を省略した形。筋腱は短母趾屈筋と短趾屈筋の経路の簡略表示。形状は医療用の復元ではない。
- [暗い足底](dim.jpg)と[足首の鋸歯状の切り口](rough-cut.jpg)はWin64書き出し前のGodotによる検出例。左右共通の反射光と三角面内の切断位置の補間で修正。
- 実描画で外皮が正常でも、しゃがむ際は下腿が前傾し、[距骨と下腿骨が接触面を越えて交差](talus.csv)。Mは足の前後座標6 mmで上端91→85.6 mm、Fは10 mmで78→73.5 mmなど、距骨前上面の傾きを修正。521画面×4足、支点・接地が同じ条件で延べ160件から0件。修正前後の開発実行は最終ビルドと別。下腿の全筋・腱や距腿関節の滑走、独立した趾の屈曲・蹴り出しは未達。

生成にはP2.35版の Adults.blend を別の作業先で開き、空の出力ディレクトリに書く。既存のファイルを上書きしない。

```powershell
blender --factory-startup -b -Y prior/game/p2/master/Adults.blend --python-exit-code 1 --python repo/game/p2/src/foot.py -- next/Adults.blend
```

## P2.36で通った範囲

1. [静止728件](../evidence/foot36/static.csv)は成人2体×両足×近遠×91組。基準、6項目の単独±0.5と±1、6項目同時の両端64組、複合2組。[追加128件](../evidence/foot36/new.csv)はソース固定後の16組。入力は `ab0bb645a65f` を整数にした NumPy の乱数シードで再現。交差した三角面の組は0。各部品の頂点平均から下向き3方向の交点数も読み、外皮の外へ完全に出た部品を検出。内部部品同士の完全な包含、すべての体型は保証しない。最小値0.4953 mmは内側の頂点から外皮までの距離で、全三角面間の最短距離と異なる。
2. [アーチと支持層](../evidence/foot36/arch.csv)は足の前後軸をそろえ、Mは前方35 mm、Fは39 mmで足底の内外を下から測った。左の近景ではMの内側23.473 mm、外側7.783 mm、Fの内側13.087 mm、外側4.374 mm。内側楔状骨と立方骨それぞれの下端も別に測定。右と軽量版でも内側が高い。前足の5か所はパッド中心の皮膚高、対応する中足骨の下端、パッド自体の上下幅を区別する。
3. [最終Win64の入力とフレーム](../evidence/foot36/foot-run.jsonl)、[実行時の左右の座標と行列](../evidence/foot36/foot.npz)、[再計算した2,084足](../evidence/foot36/live.csv)。画面は左足を追尾し、両足を計測。521画面中199種類の座標列をSHA-256で重複排除。最終姿勢の皮膚頂点を足の剛体座標系に戻し、内部面と照合。支持層を表示した時は実行中の内部頂点と再構成の差も確認。最大0.000017 mm。足の内部と皮膚、足内部と下腿骨、対象の皮膚の非隣接面の交差は0。表示用の追尾移動は足首の記録から除いた。接地は前後それぞれの皮膚の最低点。支持時の最大はMの軽量版の踵1.496 mm。遊脚では両者の前足が65 mm以上離れた。[同じ試行の動画](../evidence/foot36/foot.mp4)は0始まり、30 fps。画面番号84、101、118、135が皮膚、骨、短い屈筋、支持層。250と397がしゃがみ。521から別プロセスの復元。
4. [距骨の追加検査](../evidence/foot36/sweep.csv)。近景147画面の足と下腿の相対行列を107種類の足形それぞれに当て、両者の左右で延べ62,916件。足首の支点を変えない6項目に限った再計算で、下腿の遠位と距骨の交差0。追加の実機操作や皮膚の検査には数えない。
5. [Windowsの操作と測定ログ](../evidence/foot36/audit.log)。試験先は `D:\LIVS-P2-bb2e74f\trial\Playtest`。差し替え前の[P2.35](../evidence/digits35/full-result.json)と[差し替え後](../evidence/foot36/foot-result.json)は同じ試験用リンク、同じexeのパスとSHA-256で、PCKが更新された。前後のカーソルの読み取り専用検査は矢印と文字選択の両方が正常、[前](../evidence/foot36/before.png)と[後](../evidence/foot36/after.png)で画像が一致。通常の体型設定のみ保存し、しゃがみを解いて[別PIDで再開](../evidence/foot36/reload-result.json)。比較用の足の切断表示は一時モード。専用前腕の全連続検査はP2.35の記録を維持。本人の試遊は未検証。

## 再現

Windows、Blender 4.4.0、Godot 4.5.1 stable と同版テンプレート。以下は検査用作業先で、repo にソース `ab0bb645a65f18ba836f1c99efc80866543bce03` を取得した場合。後段の監査には成果物コミット `9de93cbe3fe0d9e1afd6e750f695efc212e9eb9e` を使用。出力先は新規。Godotのコンソール版を変数 godot に、FFmpeg を ff に指定。

```powershell
$g='repo/game/p2'
python "$g/build.py" --godot $godot --out export36
foreach($a in 'Adults','Forearm','Growth'){
 blender --factory-startup -b -Y "$g/master/$a.blend" --python-exit-code 1 --python "$g/src/bake.py" -- baked
}
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/src/correct.py" -- baked
blender --factory-startup -b -Y "$g/master/Hair.blend" --python-exit-code 1 --python "$g/src/hair_bake.py" -- baked
blender --factory-startup -b -Y "$g/master/Oral.blend" --python-exit-code 1 --python "$g/src/oral_bake.py" -- baked
```

[ZIPのファイル表](../dist/LIVS-P2.36-Win64.json)で展開後の5ファイルを照合。試験先の旧版を退避しディレクトリ単位で差し替え、同じ試験用リンクで起動する。標準カーソルの実描画を操作前後に確認し、未確認・異常時は画面操作を始めない。補助ポインターは維持する。新規の runs36 のみ使用。

```powershell
foreach($s in 'bench','foot','restore'){
 python "$g/play_win.py" trial/LIVS.lnk trial/Playtest/LIVS.exe P2.36 "runs36/body/$s" --suite $s
}
foreach($s in 'full','restore'){
 python "$g/play_win.py" trial/LIVS.lnk trial/Playtest/LIVS.exe P2.36 "runs36/$s" --suite $s
}
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/foot/replay.py" -- runs36/body/foot foot.npz
```

[収集スクリプト](collect.py)は収録後の新規の evidence/foot36 用。再取得した成果物に対しては以下の読み取りと別名出力で再検査できる。CSVは記録済みの同名ファイルとSHA-256を照合する。照合結果は[再取得ログ](../evidence/foot36/retrieval.log)。

```powershell
$ev="$g/evidence/foot36"
$seed='ab0bb645a65f18ba836f1c99efc80866543bce03'
python "$g/foot/audit.py" $ff
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/foot/inspect_foot.py" -- baked static.csv
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/foot/inspect_foot.py" -- baked new.csv $seed
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/foot/arch.py" -- baked arch.csv
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/foot/replay.py" -- baked "$ev/foot-run.jsonl" "$ev/foot.npz" live.csv
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/foot/sweep.py" -- baked $ev sweep.csv $seed
```

次は体表と内部を結ぶ足首の筋腱、前足の荷重移動と指の独立した屈曲。手の筋腱と親指、頭髪の写実感も別に検査が残る。
