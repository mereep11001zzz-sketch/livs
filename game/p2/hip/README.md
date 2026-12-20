# P2.48　股関節の皮膚補正

開始時にレビュー枝のリモートと作業ツリーが [59e9082](https://github.com/mereep11001zzz-sketch/livs/tree/59e908284692cbcb8f65ed6ba15d2cad11b1bae9/game/p2) で一致。未コミットなし。P2開始点 bb2e74f。P2.47の[成人原本](../master/Adults.blend)と専用前腕の形状を維持し、書き出し時に生成する局所ポーズ補正を変更した。P2-03・06とH02・04・05・09・10の部分試験。

## 参照台帳

| 参照箇所 | 設計と試験 | 区分 |
|---|---|---|
| [Lewis・Cordner・Fong, Pose Space Deformation, SIGGRAPH 2000](https://www.scribblethink.org/Work/PSD/PSD.pdf) PDF 5頁の Pose Space と Sculpt の説明 | P48-A　しゃがみの終端と中間、左右の屈曲を分離。最終ポーズの差分をボーン変換前へ戻し、共通のしゃがみ成分を除いて片脚の補正量を決める | 論文参照のみ。実装と係数は本試験用。図・外部コード・形状は使用しない |
| [Müller・Heidelberger・Hennix・Ratcliff, Position Based Dynamics, VRIPHYS 2006](https://matthias-research.github.io/pages/publications/posBasedDyn.pdf) §4 図4、隣り合う面の法線と二面角 | P48-B　辺長、面積、法線角と局所的な曲がりを併用。安静時にも存在する折れと動作で新たに90度を超えた辺を区別 | 数学的な関係を参照。人体の許容値には用いない。論文やソルバーの同梱なし |
| [前版の骨盤と大腿の台帳](../pelvis/README.md) | P48-C　腸骨前面・恥骨側を保護し、骨盤上の付着端を追跡。筋と支持層の変位は別途検査 | 参照のみ。外部の標本・画像・コードは追加していない |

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

次はWin64で前版と同じ操作を再生し、9→Lの画面表示を各フレームの座標と照合する。全身の骨と皮膚の交差は部位別に分離して記録する。
