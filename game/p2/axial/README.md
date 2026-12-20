# P2.49b　脊柱と胸郭の編集候補

| P2.48a | P2.49b |
|---|---|
| ![従来の外皮](baseline-skin.jpg) | ![同じ外皮](skin.jpg) |
| ![旧正面](baseline-bone.jpg) | ![新正面](bone.jpg) |
| ![旧側面](baseline-profile.jpg) | ![新側面。頭蓋までの空白が残る](profile.jpg) |

| 背面 | 斜め | 筋腱 | 支持 |
|---|---|---|---|
| ![骨背面](back.jpg) | ![斜め](oblique.jpg) | ![筋](muscle.jpg) | ![支持](support.jpg) |

**試験段階。** [P2.48aの保存点](https://github.com/mereep11001zzz-sketch/livs/tree/415346281c242a70447c8298a42a847312c588a1/game/p2)から分岐した形状候補。上はGodot 4.5.1のソース実行で同じカメラ・照明・姿勢を描画したもの。P2.49bのWin64試遊版は未作成。P2.48aのZIPには含まれない。P2-01・02・03、H02・03・09・10の一部に対応。

[Axial.blend](Axial.blend) は骨格2体の編集用シーン。Blender 4.4.0で開き、Axial.M、Axial.F を個別に編集できる。比較表示のため左右に520 mmずつ配置した。各オブジェクトの axial カスタムプロパティは72区画の先頭と末尾の次の頂点番号を保存。26個のキー、面、頂点グループ、重み、区画を[再読込で照合した](reopen.log)。[原本](../master/Adults.blend)に親子関係と操作リグを残し、[生成コード](../src/axial_form.py)で試験用コピーへ反映する。比較シーンの手編集は自動で本体に適用されない。

## 資料台帳

| 版・参照箇所 | 設計と試験 | 利用区分 |
|---|---|---|
| [OpenStax Anatomy and Physiology 2e §7.3 図7.20・7.23・7.25](https://openstax.org/books/anatomy-and-physiology-2e/pages/7-3-the-vertebral-column) | AX1　腰5・胸12・頸7を別々に配列。C1を環状、C2に歯突起を設け、C1と頭蓋の距離を独立計測 | CC BY-NC-SA 4.0、本文と図を参照。図・形状・座標の同梱なし |
| [同 §7.4 図7.32、肋骨の分類と肋軟骨の節](https://openstax.org/books/anatomy-and-physiology-2e/pages/7-4-the-thoracic-cage) | AX2　旧来の閉じた11本の輪を左右12対に変更。1〜7を胸骨へ、8〜10を上の肋軟骨へ、11・12を遊離端とした | 同上。寸法は左右対称の試作値 |
| [同 §8.1 図8.4](https://openstax.org/books/anatomy-and-physiology-2e/pages/8-1-the-pectoral-girdle) | AX3　下角、棘、肩峰を区別して肩甲骨の後面と外縁を検査 | 同上。関節窩や腱の解剖学的な再現は未達 |
| [前段の実測](../evidence/hip48a/depth.csv) | AX4　男女の背側と前後径を別々に調べ、弯曲と断面の位置を決定 | LIVSの試験データ。性別集団の平均値には使用しない |

## 同じ入力での再検査

[21体型と姿勢](poses.gd)をM/F・標準/軽量で測定。各53件、合計212件。安静に加えて基準と3複合に中間・深いしゃがみ、歩行左右、腕上げ、首の左右回旋、複合姿勢を適用した。[三角形の交差](check.py)と独立部分の外側検出を併用。外側検出は各部分で選んだ頂点から斜め3方向へ光線を投じ、皮膚との交差回数の偶奇を多数決する補助検査。全頂点の内外を保証しない。

- [旧版](baseline.csv)で全212件に対象の骨と外皮の交差。最初の静止形状では女性肩甲骨の外縁が皮膚と交差し、標準14組、軽量10組。肩甲骨を寄せて外縁の幅を修正した。取り込み時に後処理を飛ばした[失敗ログ](incomplete-bake.log)も保存。失敗出力は集計から除外した。
- [初回](first.csv)は11件で交差。Mの姿勢変更と深い屈曲でL2、Fの首振りでC1が接触。腰の弯曲と頸椎上部の高さ・前後位置を修正した。初回形状は作業用の別コピーで `git apply game/p2/axial/first.patch` を実行すると再現できる。
- [改訂後](revised.csv)は同じ212件で対象の交差と外側検出が0。[入力と座標ハッシュ](models.jsonl)を保存。旧版と改訂前後の全件で外皮座標と面が一致。[監査結果](audit.log)と[ハッシュ](files.sha256)を参照。
- **未達**　頭蓋は全212件で皮膚と交差し、さらに[環椎の頂点から頭蓋面までの最短距離](gap.csv)は安静時M 58.79 mm、F 69.81 mm。頭蓋底が不足している。顔内部、後頭顆と環椎の接合、首の回転中心を再設計する。胸郭の各骨同士、筋腱との接触、支持層、全身の自然さも再試験が必要。既存の駆動グループは保持し、各椎骨は個別に回転しない。

## 再現

game/p2 から空の試験場所 $work とGodot 4.5.1 stable、Blender 4.4.0を使用。[build.py](../build.py)と同じ順で、先に素材を出力し補正を加える。旧版では生成を省き、$master に master/Adults.blend を使う。既存のファイルと試験セーブを上書きしない。

```powershell
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$master="$work/Adults.blend"
$stage="$work/project"
Copy-Item app $stage -Recurse
blender --factory-startup -b -Y master/Adults.blend --python-exit-code 1 --python src/axial_form.py -- $master
blender --factory-startup -b -Y $master --python-exit-code 1 --python axial/library.py -- "$work/Axial.blend"
foreach ($inputFile in $master,'master/Forearm.blend','master/Growth.blend'){
  blender --factory-startup -b -Y $inputFile --python-exit-code 1 --python src/bake.py -- $stage
}
blender --factory-startup -b -Y --python-exit-code 1 --python src/correct.py -- $stage
blender --factory-startup -b -Y master/Hair.blend --python-exit-code 1 --python src/hair_bake.py -- $stage
blender --factory-startup -b -Y master/Oral.blend --python-exit-code 1 --python src/oral_bake.py -- $stage
$env:LIVS_THIGH=(New-Item -ItemType Directory "$work/raw").FullName
& $godot --headless --path $stage -s (Resolve-Path axial/poses.gd) --quit-after 90 *> "$work/poses.log"
if (Select-String -Path "$work/poses.log" -Pattern 'ERROR:'){throw 'Godot error'}
foreach ($test in 'check','gap'){
  blender --factory-startup -b -Y $master --python-exit-code 1 --python "axial/$test.py" -- $env:LIVS_THIGH "$work/$test.csv"
}
python axial/audit.py
```

gap.py と library.py は新候補専用。audit.py は保存済み3版を照合する。今回の反復では同一のP2.48aから変更のない髪と口腔、成長用データを再利用した。描画は試験コピー内だけで lab.gd の BUILD を P2.49b に変更。[試験前](before.png)に標準矢印とI字の実描画を読み取り専用で確認した後、LIVS_P2_CAPTURE を新しい専用ディレクトリに設定して `& $godot --path $stage --fixed-fps 30 --quit-after 120 -s (Resolve-Path axial/preview.gd)` を実行。[試験後](after.png)の実描画も確認。未確認・異常時は画面操作しない。補助ポインターは変更しない。
