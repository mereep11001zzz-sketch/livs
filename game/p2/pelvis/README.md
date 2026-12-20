# P2.47　骨盤から大腿への接続

[前版](https://github.com/mereep11001zzz-sketch/livs/tree/aa5ecf33f797ba2e7f3fd76833bce969936f6c38/game/p2) の作業ツリーとリモート先端の一致を確認。未コミット変更なし。P2の開始点は bb2e74f。対象は標準成人M・Fのみ。P2.46では大腿の交差検査に膝側の骨を使用した。今回は骨盤を含む全身の骨と比較した。過去の合格範囲を広げて扱わない。

## 参照・適用台帳

| 資料と位置 | 確認した範囲と反映 | 区分と条件 |
|---|---|---|
| [OpenStax, Anatomy and Physiology 2e §8.3](https://openstax.org/books/anatomy-and-physiology-2e/pages/8-3-the-pelvic-girdle-and-pelvis) 2026年6月12日表記、図8.13の内外側面 | 図を開き、腸骨翼と下前腸骨棘、寛骨臼、恥骨の上下枝と閉鎖孔の位置関係を確認。P47-A 骨盤の翼と弓を成人ごとの支点に沿って構成。骨の指標位置の照合に使用 | 参照のみ。掲載ページの CC BY-NC-SA 4.0。図、輪郭、テクスチャは転用しない |
| [StatPearls, Anterior Thigh Muscles](https://www.ncbi.nlm.nih.gov/sites/books/NBK538425/) 2023年3月17日、Quadriceps femoris 段落 | P47-B 深層の中間広筋を大腿骨の前外側へ回し、表面の大腿直筋と分ける | 参照のみ。CC BY-NC-ND 4.0、文章と図の収録なし |
| [StatPearls, NBK534842](https://www.ncbi.nlm.nih.gov/sites/books/NBK534842/) 2023年10月24日、内側区画の説明と図注 | P47-C 内転筋群の近位端を恥骨側へ。単一の短い起始で全内転筋を表せるとは判断しない | 参照のみ。本文 CC BY-NC-ND 4.0、図注は Henry Vandyke Carter、PD 表記。図像自体は不使用 |
| [British Journal of Radiology, doi 10.1259/bjr.20220278](https://academic.oup.com/view-large/figure/448033236/bjr.20220278.g006.jpeg) 図6 a–b の出版社図注 | P47-C 大腿直筋の直頭と反回頭の位置の違いを確認。今回は直頭側の代理接続。負傷例の寸法は使わない。画像の実読は未確認 | 図注の参照のみ。権利未確認の画像は保存・転載しない |
| [RadioGraphics, doi 10.1148/rg.240061](https://pubs.rsna.org/doi/full/10.1148/rg.240061) 近位ハムストリングの解説、図2・6の図注 | 内外側の筋を分け、坐骨への付着と共同腱は今回の達成から除外。次の検証で個別に扱う | 記事・図注の参照のみ。画像と本文の再配布なし |
| [前版の台帳](../thigh/README.md) Emaほか Fig.1 と OpenSim Rajagopal2016 XML 40000 | P47-B/C。男女それぞれの資料と recfem_r、addlong_r、vasint_r、vaslat_r、vasmed_r の PathPoint を確認。骨盤と大腿骨のどちらで駆動するかを区別 | 参照のみ。外部モデルや点座標を同梱しない |

### 原本

[Adults.blend](../master/Adults.blend) の StructureM/F で骨盤の翼、恥骨と坐骨側の弓、仙骨側の位置を変更。各成人の左右の大腿骨と皮膚を基準とし、下端の高さと前後位置を個別に調整した。MuscleM/F の RF・Add の先端2列は Root、続く筋腹は ThighL/R で駆動する。各付着端の各頂点を骨盤三角形の重心座標で保持し、体型変更時にも同じ位置を使用する。骨面との試作用クリアランスは0.12 mm。筋端の生体計測値ではない。Drive.M/F の thigh に対象三角形、重み、各区画の頂点範囲を格納した。

P47-A は骨盤等の Root 所有面と皮膚を比較。三角形の交差と、35頂点おきの外向き半直線の奇偶を別に検査。min_clearance_mm は骨側頂点から皮膚の最近点までの距離で、面間の最小値とは異なる。P47-B は左右の大腿骨長の32、40、50、60、70%で0.5度ごとに輪郭まで投射。筋区画間の境界を軸からずらして深層と表層で異なる角度にした。P47-C はRFとAddの両側で骨面の対応点との最大距離を採取。Span は先端列中心から4列目中心までの直線距離。腱の伸び率とは区別する。

## 手順

Blender 4.4.0、Godot 4.5.1 stable、Python 3.11。game/p2 から実行する。$prior は aa5ecf3 から取得した旧 Adults.blend、$work は別の新規作業場所。$stage は app と同じ原本から生成した12個の bin を含む。生成スクリプトは元のトポロジーと付着未設定を前提にする。

```powershell
blender --factory-startup -b -Y $prior --python-exit-code 1 --python src/pelvis.py -- $work/Adults.blend
blender --factory-startup -b -Y $prior --python-exit-code 1 --python pelvis/rays.py -- $work/before.csv
blender --factory-startup -b -Y master/Adults.blend --python-exit-code 1 --python pelvis/rays.py -- $work/after.csv
blender --factory-startup -b -Y master/Adults.blend --python-exit-code 1 --python thigh/check_master.py
foreach ($case in 'controls','stride') {
  $env:LIVS_THIGH=(New-Item -ItemType Directory "$work/$case").FullName
  & $godot --headless --path $stage -s (Resolve-Path "pelvis/$case.gd") --quit-after 70
  blender --factory-startup -b -Y --python-exit-code 1 --python thigh/intersections.py -- $env:LIVS_THIGH "$work/$case.csv"
  blender --factory-startup -b -Y master/Adults.blend --python-exit-code 1 --python pelvis/check.py -- $env:LIVS_THIGH "$work/$case-bone.csv"
}
python build.py --godot $godot --out $export
```

### 失敗と再検査

[P2.46の30条件](before-bone.csv)で骨盤等の Root 所有面が毎回皮膚を横切り、[10件](before-contact.csv)で筋が骨にも交差した。初回の隙間調整では安静時にMで614、Fで571組の非隣接筋面が重なった。次に筋間の境界面を調整し、近位の内側広筋を大腿骨に寄せた。骨盤側を固定するだけでは深い屈曲時に内転筋が折れ、女性の骨盤側の付着が外皮から出た。骨盤の前後位置と内転筋の移行部を修正。さらに[軽量版を含む試験](before-fit.csv)で支持層と皮膚の交差7件が残り、四頭筋前面の支持層外側を再調整した。

### 再試験

[0.5度刻みの旧版](before.csv)では各7,200方向中M326、F368方向で筋に当たらなかった。[新版](after.csv)は両方0。5断面での離散測定に限る。[体型・姿勢212件](controls.csv)と[歩行制御384件](stride.csv)では内層間・皮膚の対象交差が0。[骨盤の比較](controls-bone.csv)と[歩行時の測定](stride-bone.csv)でも同じ。9で左右の付着点を追いながら屈曲・伸展・歩行を記録した。股関節の全方向と、各筋の解剖学的な起始停止は未達。

## Win64

ソース `0d98d2ac509d989e99dc054daabbb9eef752ebcd` の[書き出し](../evidence/pelvis47/export.log)と新規取得から作った[12ファイルの照合](../evidence/pelvis47/rebuild.log)。Dドライブの専用試験場所でP2.46の全5ファイルと照合後、P2.47の全5ファイルへ差し替えた。両版で同じ試験リンクを使用。[実行ファイルのパス・PID・EXE/PCKのハッシュ](../evidence/pelvis47/launch.log)を保存。標準の矢印・I字の実描画は[操作前](../evidence/pelvis47/before.png)と[操作後](../evidence/pelvis47/after.png)に明暗両背景で確認し、補助ポインターを維持した。常設先と本人のセーブには触れていない。本人試遊は未検証。

[742件](../evidence/pelvis47/live.csv)で筋・支持層・大腿皮膚の対象交差は0。[同じ742件](../evidence/pelvis47/pelvic.csv)で骨盤と皮膚の交差は0、骨頂点からの最短距離4.5532 mm、付着端の最大オフセット0.12009 mm。標準と軽量で共通の内部層を使い、全身皮膚は別メッシュ。[動作中の記録](../evidence/pelvis47/thigh-run.jsonl)の表示値と独立に計算した460組のオフセットとスパンを照合した。安静・視点切替・編集時は各区間の最後のフレーム、move- は全フレームを採取した。操作の実時間と動画の30 fpsは異なる。計測器はGPU画面から奥行きを推定せず、描画フレームのボーン行列と補正変位を使う。

### 皮膚の潰れは未達

[折れと伸縮](../evidence/pelvis47/folds.csv)は股関節を0、膝を1とした軸の −0.12〜0.32、半径142 mm内の安静時三角形を同じインデックスで追跡。斜めになっても実面積を使う。最大角度は面法線間。自己交差がなくても大きく折れた箇所がある。P2.46と共通の安静・歩行・しゃがみのフレームで同じ傾向が残った。

| 皮膚 | 最小面積比 | 最大角度 | 最大角度のフレーム |
|---|---:|---:|---:|
| M 標準 |0.2934|157.99°|234|
| F 標準 |0.3935|117.93°|307|
| M 軽量 |0.1047|132.61°|573|
| F 軽量 |0.0583|154.10°|573|

[該当頂点のログ](../evidence/pelvis47/witness.log)と[軽量573](../evidence/pelvis47/flex-573.jpg)、[標準234](../evidence/pelvis47/flex-234.jpg)を照合。軽量Fの三角形 6963・6966・5225 は安静時192.32 mm²から約11.21 mm²へ縮んだ。次は股関節前面のウェイトと屈曲補正を修正し、接地、隣接面、内部層と骨盤の交差を再検査する。腸骨翼や仙骨は簡略形状で、骨盤の骨同士の全接触や関節軟骨は今回の試験外。

### 追試

[試験手順](../thigh/README.md)と同じ専用リンク・パスの安全確認、カーソル検査を行う。新しい試験ツリーの evidence/pelvis47 に操作前後のPNGと出力・再生成のログを用意してから収集する。以下の最後の1行は提出済み証拠だけを読む場合にも使用できる。

```powershell
foreach ($case in 'body/bench','body/thigh','full','restore') {
  python play_win.py $link $exe P2.47 "$runs/$case" --suite ($case.Split('/')[-1])
}
$ev='evidence/pelvis47'
$raw="$runs/body/thigh"
blender --factory-startup -b -Y --python-exit-code 1 --python thigh/intersections.py -- $raw "$ev/live.csv"
blender --factory-startup -b -Y master/Adults.blend --python-exit-code 1 --python pelvis/check.py -- $raw "$ev/pelvic.csv"
blender --factory-startup -b -Y master/Adults.blend --python-exit-code 1 --python thigh/areas.py -- $raw "$ev/areas.csv"
python pelvis/folds.py $raw "$ev/folds.csv"
python pelvis/witness.py $raw > "$ev/witness.log"
python thigh/collect.py $runs $ffmpeg --pelvis
python thigh/audit.py $ffmpeg --pelvis
```
