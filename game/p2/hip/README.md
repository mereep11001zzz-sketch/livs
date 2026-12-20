# P2.48　股関節の皮膚補正

開始時にレビュー枝のリモートと作業ツリーが [59e9082](https://github.com/mereep11001zzz-sketch/livs/tree/59e908284692cbcb8f65ed6ba15d2cad11b1bae9/game/p2) で一致。未コミットなし。P2開始点 bb2e74f。P2.47の[成人原本](../master/Adults.blend)と専用前腕の形状を維持し、書き出し時に生成する局所ポーズ補正を変更した。P2-03・06とH02・04・05・09・10の部分試験。

## 参照台帳

| 参照箇所 | 設計と試験 | 区分 |
|---|---|---|
| [Lewis・Cordner・Fong, Pose Space Deformation, SIGGRAPH 2000](https://www.scribblethink.org/Work/PSD/PSD.pdf) PDF 5頁の Pose Space と Sculpt の説明 | P48-A　しゃがみの終端と中間、左右の屈曲を分離。最終ポーズの差分をボーン変換前へ戻し、共通のしゃがみ成分を除いて片脚の補正量を決める | 論文参照のみ。実装と係数は本試験用。図・外部コード・形状は使用しない |
| [Müller・Heidelberger・Hennix・Ratcliff, Position Based Dynamics, VRIPHYS 2006](https://matthias-research.github.io/pages/publications/posBasedDyn.pdf) §4 図4、隣り合う面の法線と二面角 | P48-B　辺長、面積、法線角と局所的な曲がりを併用。安静時にも存在する折れと動作で新たに90度を超えた辺を区別 | 数学的な関係を参照。人体の許容値には用いない。論文やソルバーの同梱なし |
| [前版の骨盤と大腿の台帳](../pelvis/README.md) | P48-C　腸骨前面・恥骨側を保護し、骨盤上の付着端を追跡。筋と支持層の変位は別途検査 | 参照のみ。外部の標本・画像・コードは追加していない |
| [OpenStax, Anatomy and Physiology 2e §7.2 図7.5](https://openstax.org/books/anatomy-and-physiology-2e/pages/7-2-the-skull) | P48-D　側面像で頭蓋と下顎を区別。頭側の交差を集計し、今後は下顎・眼窩・頭蓋冠に分けて検査する | CC BY-NC-SA 4.0、図を参照しただけで同梱なし |
| [同 §7.3 図7.20・7.23](https://openstax.org/books/anatomy-and-physiology-2e/pages/7-3-the-vertebral-column) | P48-E　頸椎7、胸椎12、腰椎5と弯曲、棘突起・横突起の違いを確認。背面の正中付近と外側で深さを測定。現原本は椎体の所属・間隔とも要修正 | 同上、図から寸法を転記しない |
| [同 §7.4 図7.32](https://openstax.org/books/anatomy-and-physiology-2e/pages/7-4-the-thoracic-cage) | P48-F　左右12対の肋骨と胸骨・肋軟骨の経路を確認。現原本の11本の閉じた輪は構造未達。胸郭所有面の皮膚交差を独立記録 | 同上、図・素材は同梱なし |

## 原因と修正

旧版の女性軽量の完全屈曲で、対象の最小面積比は補正なしで0.276、旧補正ありで0.0583。単に旧補正を外すと辺長比の第5百分位が0.782から0.628に低下した。新しい[hip_form.py](../src/hip_form.py)で浅い屈曲と深い屈曲を分け、簡略化後の実際の三角形で再計算。左右の最終角度はIK後に採取する。通常時の追加計算はブレンド量の更新で、三角形ごとの統計と着色は検査画面だけで行う。

初期補正は[軽量Mの腸骨前面](crest-failure.csv)で交差。骨盤前面への移動を制限した。画面の細かい折れを平滑化した版で[3件の支持層接触](initial-contact.csv)を検出し、Mの内側前面で筋と支持層が一緒にたわむよう修正。[212件](controls.csv)と[384件](stride.csv)の対象交差は0。[骨盤](controls-bone.csv)と[足位置を拘束した歩行](stride-bone.csv)も照合した。

[対照試験](variants.gd)はM、F、専用前腕MX・FX（表のA・B）、各2解像度、基準と追加の2体型を比較。1条件26姿勢。[前版](variants-before.csv)と[新しい補正](variants-after.csv)の各624件で安静時に対応する同じ頂点・辺・三角形を追った。最小面積比は全体で0.02556から0.55716に改善。専用前腕MXの軽量・体型2ではしゃがみ途中の2コマで同じ辺が安静時89.77°から最大90.11°へ増加。別の[境界入力を含む212件](controls-patch.csv)ではF1-15-3の最小面積比が0.34375、Mの一部で新規90°超が残った。生体としての妥当性と境界全域は未達。

### 再現

game/p2からBlender 4.4.0、Godot 4.5.1 stable、Python 3.11を使用。下の $stage は当該ソースの app と原本から生成した12個の bin、$work は空の試験場所。前版比較はその版の app と bin で同じ variants.gd を使う。前版と新版のゲーム本体やセーブを混在させない。

```powershell
python build.py --godot $godot --out $export
foreach ($case in 'controls','stride','variants'){
  $env:LIVS_THIGH=(New-Item -ItemType Directory "$work/$case").FullName
  $source=if ($case -eq 'variants') {'hip'} else {'pelvis'}
  & $godot --headless --path $stage -s (Resolve-Path "$source/$case.gd") --quit-after 70
  if ($case -ne 'variants'){
    blender --factory-startup -b -Y --python-exit-code 1 --python thigh/intersections.py -- $env:LIVS_THIGH "$work/$case.csv"
    blender --factory-startup -b -Y master/Adults.blend --python-exit-code 1 --python pelvis/check.py -- $env:LIVS_THIGH "$work/$case-bone.csv"
  }
  if ($case -ne 'stride'){
    blender --factory-startup -b -Y --python-exit-code 1 --python hip/surface.py -- $env:LIVS_THIGH "$work/$case-patch.csv"
  }
}
```

## P2.48a　実機での再検査

[初回](initial/run.jsonl)は1体の筋量変更で54.315 ms、体節再設定で55.399 msとなり、仮予算50 msを超過した。初回の[ファイル表](initial/LIVS-P2.48-Win64.json)と実行記録を保存した。初回ZIPは重複を避けて配布しない。修正後は両方の解像度で接地・把持に使う座標を保ち、描画に必要な変形配列の展開と転送をその形状の初回表示まで遅らせる。

同じ専用ショートカットから同じパスの全5点を入れ替えて再起動した。[再測定](../evidence/hip48a/audit.log)の最長は筋量変更35.504 ms、体節再設定38.130 ms。初めて軽量にしたフレームは23.154 ms、標準にしたフレームは30.039 ms。4体のうち1体だけを切り替えた。初回と改訂版で[1,174標本と面構成16件のハッシュ](../evidence/hip48a/equivalence.log)は一致。動画と各表は改訂版から再作成した。

| しゃがみ16コマ | 旧最小面積比 | 新最小面積比 | 安静から新たに90°を超えた辺の最多数 |
|---|---:|---:|---:|
| M 標準 | 29.34% | 60.06% | 8 → 0 |
| M 軽量 | 10.47% | 63.88% | 9 → 0 |
| F 標準 | 39.35% | 68.15% | 6 → 0 |
| F 軽量 | 5.83% | 67.08% | 16 → 0 |

[旧版](previous.csv)と[新版](../evidence/hip48a/surface.csv)は安静時に各脚の長軸上の位置が−0.12〜0.32、大腿骨軸までの距離が142 mm未満の三角形を追跡。各面をそれ自身の安静時面積で割った。画面の90°超の数は静止時から存在する折れも含む。比較用CSVの new_over90 では同じ辺の安静時角度を参照した。数値と三角形は同じフレームで記録。動画のコマ番号は0始まり、秒に直す場合は30で割る。

### 背側で判明した別の失敗

[骨格の所有ボーン別集計](../evidence/hip48a/axial.csv)は三角形同士の交差数。310件すべてで Head・Neck・Ribs・Spine の各群が皮膚と交差した。Root は0。名称は駆動の区分で、例えば Ribs には胸椎の一部と肩甲骨の代理形状も含む。Head には口腔側の皮膚との交差も含み得るため、見える貫通の数とは区別する。

[安静時の背面](../evidence/hip48a/depth.csv)は原本軸で前後に光線を通し、皮膚に2回だけ当たる断面で背側位置を取得。幅±5 mm、高さ±6 mmの範囲で最も背側の骨頂点と比較した。標準Mは横2 mm・高さ1180 mmで約55.1 mm、標準Fは横2 mm・高さ1150 mmで約77.4 mm背面側へ出る。近傍点との差で、厳密な貫通深度ではない。安静時の骨頂点と編集原本の差は0.001 mm未満。背側の問題は安静時から存在し、表示を軽量にするだけでは解決しない。男女ごとの腰椎から胸椎への弯曲、肋骨・頸椎と頭蓋の順で作り直し、外皮・筋・支持層も再計測する。

### 追試

[試験手順](../thigh/README.md)と同じ専用リンク・パスの安全確認、カーソル検査を行う。新しい試験ツリーの evidence/hip48a に操作前後のPNGと出力・再生成のログを用意してから収集する。以下の最後の1行は提出済み証拠だけを読む場合にも使用できる。

```powershell
foreach ($case in 'body/bench','body/thigh','full','restore') {
  python play_win.py $link $exe P2.48a "$runs/$case" --suite ($case.Split('/')[-1])
}
$ev='evidence/hip48a'
$raw="$runs/body/thigh"
blender --factory-startup -b -Y --python-exit-code 1 --python thigh/intersections.py -- $raw "$ev/live.csv"
blender --factory-startup -b -Y master/Adults.blend --python-exit-code 1 --python pelvis/check.py -- $raw "$ev/pelvic.csv"
blender --factory-startup -b -Y master/Adults.blend --python-exit-code 1 --python thigh/areas.py -- $raw "$ev/areas.csv"
blender --factory-startup -b -Y --python-exit-code 1 --python hip/surface.py -- $raw "$ev/surface.csv"
foreach ($case in 'axial','depth') {
  blender --factory-startup -b -Y master/Adults.blend --python-exit-code 1 --python "hip/$case.py" -- $raw "$ev/$case.csv"
}
# $initial は初回版を同じ手順で実行した試験ツリー
python hip/equivalent.py $initial $runs > "$ev/equivalence.log"
python pelvis/folds.py $raw "$ev/folds.csv"
python pelvis/witness.py $raw > "$ev/witness.log"
python thigh/collect.py $runs $ffmpeg --hip
python thigh/audit.py $ffmpeg --hip
```
