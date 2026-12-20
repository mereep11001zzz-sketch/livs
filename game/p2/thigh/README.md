# P2.46　大腿の原本と断面比較

対象は成人 M・F の左右。P2開始点 bb2e74f、直前のレビュー枝 d324a24ce2417d4f2e897afeb8752f6f362d1207 を照合した。P2.45の成人原本だけを入力にした。P1の比較・入力・保存手順を引き継ぎ、旧人体やPipを変形に使わない。H04・H05の脚と屈曲の部分試験。全身や髪の総合認定を含まない。

## 参照台帳

| 一次資料と該当箇所 | 反映と検査 | 利用条件と区分 |
|---|---|---|
| [Emaほか、PLOS ONE 12, e0183148 (2017)](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0183148) Fig. 1、男女それぞれの大腿中央の横断MRI。競技者と対照の別を保持 | T1 大腿直筋 RF の深部に中間広筋 VI、外側に VL、内側に VM。位置関係を男女別に確認。個々の面積や比率を集団平均にしない | CC BY、原著と図を参照。図の再配布なし |
| [NLM Visible Human](https://www.nlm.nih.gov/research/visible/full_color_png.html) 男性 a_vm1950、女性 avf2680a | T1 男性近位で骨と外周を確認。女性の取得画像は足部のため大腿の根拠から除外。女性の中央断面は上の女性資料による | NLMの配布条件下で参照のみ。画像・テクスチャを同梱しない |
| [OpenSim Rajagopal2016](https://github.com/opensim-org/opensim-models/tree/master/Models/Rajagopal) XML 40000、recfem_r、vasint_r、vaslat_r、vasmed_r、bflh_r、semimem_r の付着先 | T2 骨盤からの経路と大腿骨からの経路を区別。大腿直筋末端は元の膝蓋上縁と同じ10点を使う。膝の最終姿勢で後面の圧縮を駆動。起始停止の全再現や皮膚の正解とは扱わない | モデルの利用許諾を転用に拡張せず参照のみ。座標・ファイルを取り込まない |

## 再現

Blender 4.4.0、Godot 4.5.1 stable、Python 3.11。以下は game/p2 から実行。出力は新規の試験フォルダーに置く。編集原本は [Adults.blend](../master/Adults.blend)。Muscle・Support の Compartment 頂点属性と ThighPaths に筋区画と左右の範囲を保存。独立した各皮膚と大腿骨から断面を取り、前面4筋、内転筋群、内外側の後面群、両端を閉じた支持層を構築。Quadriceps は表在部の筋腹の変位を各解像度の皮膚に補間する。筋力には接続しない。DepotThigh は既存の体積配分を受け、支持層の外面の移動に厚さ制限を設けた。支持層の実体積と配分目標の一致は別の検査を要する。

```powershell
# 直前の d324a24 から別途取得した Adults.blend を $prior に指定
blender --factory-startup -b -Y $prior --python-exit-code 1 --python thigh/stations.py -- before.csv
blender --factory-startup -b -Y $prior --python-exit-code 1 --python src/thigh.py -- $work/Adults.blend
blender --factory-startup -b -Y master/Adults.blend --python-exit-code 1 --python thigh/stations.py -- after.csv
blender --factory-startup -b -Y master/Adults.blend --python-exit-code 1 --python thigh/check_master.py
python build.py --godot $godot --out $export
# $stage は app に同じ原本から生成した全 bin を加えた場所
foreach($case in 'controls','stride'){
  $env:LIVS_THIGH=(New-Item -ItemType Directory "$work/$case").FullName
  & $godot --headless --path $stage -s (Resolve-Path "thigh/$case.gd") --quit-after 70
  blender --factory-startup -b -Y --python-exit-code 1 --python thigh/intersections.py -- $env:LIVS_THIGH "$work/$case.csv"
}
```

T1 は左右・股から膝まで32、40、50、60、70%・5度刻みで皮膚の最初の交点と同側の層の最外点を比較。骨や筋の投射がない方向は空欄。閉じた支持層の欠落と筋区画の間隙を分ける。T2 は標準・軽量を別々に検査。変形後の大腿筋と支持層、膝側の骨、全身皮膚の三角形を比較。同一メッシュでは頂点共有を除外。skin_fold は大腿軸の25〜80%、半径132 mm内に重心がある皮膚三角形と他の皮膚の交差。これは非融合・圧力や動きの自然さを完全に保証する検査ではない。

T3 は数字6で断面、左右キーで高さ、8で左右、Tab で対象、角括弧で項目、＋と－で変更、Nで軽量へ。5と7の検査画面では6は速度のまま。断面は選択した側の大腿軸に直交する平面と実際の安静時メッシュの交線から作る。両者とも外側が右。輪郭の内側の面積は cm²、Support は外輪と内輪の差。全身の動作は6で戻って W と C、Lで層を切替。内部を要求した時にだけ表示用形状を生成する。

修正前の仮試験では低脂肪時に支持層が裏返り、近位の軽量皮膚にも交差した。外面の変位上限と後面の厚さを変更。直接のポーズで収まっても歩行時の足位置を拘束すると384件中109件で支持層が皮膚と交差したため、左右の最終膝屈曲を別に反映した。[修正前の歩行](stride-before.csv)と[同じ384件](stride.csv)を比較し、交差は0件。直接姿勢の[修正前](fit-before.csv)と[修正後](controls.csv)も記録した。

## Win64 測定結果

ソース `52e34c9031b0fbc9cf3b27d6daa1016564692ab2`。[出力ログ](../evidence/thigh46/export.log)と、新規取得から作り直した[12ファイルの照合](../evidence/thigh46/rebuild.log)。外部資料の照合用 SHA-256 は Ema Fig.1 PNG `b5d667fe1031374fb72aa6c76086a4803d74e2e8099039e5fa4a01afb35ff73d`、Rajagopal osim `3f5c5f23e486073f2ad2aa4a4967ffe2fcdd582b1e355512bc54f70c36376bf4`。外部原本自体は同梱していない。

| T1 安静時、各720方向 | 皮膚より0.1 mm超外の筋 | 支持層の欠落 | 筋に当たらない方向 |
|---|---:|---:|---:|
| M [前](before.csv) → [後](after.csv) |22 → 0|150 → 0|0 → 52|
| F |220 → 0|144 → 0|12 → 54|

最大突出は旧M 4.869 mm、旧F 36.339 mm。新しい筋区画の間で筋のない方向が増えた。大腿骨周囲の中間広筋の広がり、薄い後面、股関節と膝の付着・滑走を含めて未達。後面と内転筋は群として簡略化した。全身の組織を合格と扱わない。

| T3 左中央 cm² | 四頭筋 −1 / 0 / +0.5 / +1 | 支持層 基準 / 脂肪+1 / そこから腹へ配分 |
|---|---|---|
| M |38.06 / 56.76 / 67.46 / 79.06|38.49 / 50.86 / 45.08|
| F |28.53 / 44.03 / 52.90 / 62.52|38.98 / 54.23 / 47.10|

[動画と同番号の記録](../evidence/thigh46/thigh-run.jsonl)のフレーム91と430でMのみ+1、Fの皮膚の変更点は0。両者+1の109と448で皮膚の最大変位は標準M 12.96、F 11.79 mm、軽量M 12.95、F 11.79 mm。各軸の16.4〜87.4%・半径127 mm外の0.001 mm超は四頭筋単独で0頂点。複合条件では脚以外も変わる。支持層断面積は筋による外周の変化にも連動し、全体脂肪量そのものを示さない。

[独立計算](areas.py)は両端の交点から三角形ごとに符号付き面積を積分する。ゲームの多角形とは別計算。[720件](../evidence/thigh46/areas.csv)で最大差0.000048 cm²。内部の比較用メッシュは標準と軽量で共有。皮膚は別トポロジー。[実行時の座標ダイジェスト](../evidence/thigh46/models.jsonl)と[512件の検査](../evidence/thigh46/live.csv)で、動作は全コマ、静止は各段階の末尾を採取。骨変換と補正量を同じフレームでCPU上で評価した。GPUの画素から3D座標を逆算した値ではない。一時座標ファイルは重複保存せず、下の操作で再生成する。

### Windows での再検査

試験先は `D:\LIVS-P2-bb2e74f\trial`。旧P2.45と新P2.46の全5ファイルを照合し、展開済みディレクトリ単位で入れ替えた。[同じ試験リンクから4回起動](../evidence/thigh46/launch.log)。[操作前](../evidence/thigh46/before.png)と[終了後](../evidence/thigh46/after.png)の矢印・I字を明暗両背景で確認。補助ポインター、常設版、本人のセーブは変更していない。本人試遊は未検証。

```powershell
# $link と $exe は専用試験リンクとその更新先、$runs は新しい試験記録先
foreach($case in 'body/bench','body/thigh','full','restore'){
  python play_win.py $link $exe P2.46 "$runs/$case" --suite ($case.Split('/')[-1])
}
blender --factory-startup -b -Y --python-exit-code 1 --python thigh/intersections.py -- "$runs/body/thigh" "$work/live.csv"
blender --factory-startup -b -Y master/Adults.blend --python-exit-code 1 --python thigh/areas.py -- "$runs/body/thigh" "$work/areas.csv"
# 提出済みの証拠だけを読み直す場合
python thigh/audit.py $ffmpeg
```

[collect.py](collect.py) は提出用の別作業ツリーで空の evidence/thigh46 に before.png、after.png、live.csv、areas.csv を置いてから `python thigh/collect.py $runs $ffmpeg` で使う。[監査結果](../evidence/thigh46/audit.log)と[全身と保存の実行記録](../evidence/thigh46/full-run.jsonl)を参照。次は前後面の区画間と筋端の接続を直し、骨盤・内転筋・股関節の屈曲を同条件で検査する。
