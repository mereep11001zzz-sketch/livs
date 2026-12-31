# LIVS　形状・個体入力・画像修正の実行試験

[17:10 の限定許可](https://github.com/mereep11001zzz-sketch/livs/blob/c97cbdfa2b14d7501aec9f10bd60827cd2ca29b3/docs/design/livs-skill-architecture-r01/README.md)に基づく `work/livs-executable-shape-skills-r01` の検証。原画・人体制作・ゲームは保留。基点・環境・[先に決めた判定条件](plan.md)は変更していない。

## 3能力の判定

|能力|実際の効果と限界|証拠|
|---|---|---|
|S1 局所編集|押し引き・+210 mm³・保積平滑化を2組で実行。ロック・アンカー・領域外の頂点移動0。平滑化で近傍平均との差の加重 RMS が0.0766→0.0375、0.0833→0.0428 mm。Jasper の端の角は残り、完全な丸みの回復は保留。|[Agate](data/0/controls.json) ・ [Jasper](data/1/controls.json)|
|S2 個体生成|同じ関数で2支持・3支持の別入力から生成。高さ2軸を別々に変更した差の和と複合が一致。支持の周縁は別軸で連動。元入力への復帰・2寸法変更後の操作移送を確認。範囲外、固定、誤原本・非対応分割など各10件を拒否。|[入力1](data/0/controls/spec.json) ・ [入力2](data/1/controls/spec.json) ・ [検査](../../../../tools/cloud/shape_skills/tests/control_trials.py)|
|S3 観測から形状を修正|2組×3欠陥で部位と操作が一致。6件とも未使用方向・断面・法線・独立目視で改善。正常2件は無変更。逆操作と別部位の退行は各組で拒否して元の形状に復帰。|[測定1](data/0/measured.json) ・ [測定2](data/1/measured.json) ・ [負例1](data/0/adversarial.json) ・ [負例2](data/1/adversarial.json)|

**結論**　この2組で機能と再利用を確認。欠陥を入れた6件の修正は外観改善を確認。別担当の[初読](review/initial.md)・[再読](review/recheck.md)は前後・数値を非開示。[初読対応](review/initial-order.json)・[再読対応](review/recheck-order.json)の trial が処置側。C・J は非対象部に変化を加えた退行案。B・H は無変更。正解は独立担当の[既知の非人体形状](../../../../tools/cloud/shape_skills/tests/oracle.py)。個人の好みや未知の人体、一般画像の奥行き、別環境・製品の品質は未検証。スキル定義の自動選択・技能ありなしの隔離比較は行っていない。

|例|処置|未使用4面の共通前景の距離 RMS（mm）|全頂点 最大半径差（mm）|
|---|---|---:|---:|
|Agate X3J|圧痕を引き戻す|0.6784 → 0.00012|0.00147|
|Agate B6Q|広い肩を支える|1.4458 → 0.00025|0.00941|
|Agate K4T|段を押し戻す|0.8841 → 0.00025|0.00235 未満|
|Jasper G7Y|圧痕を引き戻す|0.7371 → 0.00011|0.00132 未満|
|Jasper U5P|広い肩を支える|1.2257 → 0.00012|0.00305 未満|
|Jasper W2R|段を押し戻す|0.7672 → 0.00025|0.00339 未満|

[初回の棄却](data/0/initial/measured.json)では B6Q の最大二面角が6.48°→11.31°に増えた。隣り合う未観測2点が固定されていたため、観測された可動点だけに囲まれた1〜2点の穴に限り変位の曲率から補間。観測率に加えず、[推定ID](data/0/B6Q/result.json)に記録。最大角は6.48°に戻った。広い欠測、境界やロックは動かさない。各方向の views は距離 RMS、面方向の角度 RMS、マスク不一致画素数の順で各々 [前, 後]。正解と試作品は同じ三角分割で、合成距離は実カメラの雑音やスケール不明を含まない。小さな残差を現実の測定精度に換算しない。

## 実行する

[実装](../../../../tools/cloud/shape_skills/)は Python・NumPy・SciPy、撮影は Blender 4.3.2 の BVH 最前面と Cycles CPU。Pillow で比較。GUI操作/MCPによる任意実行は不要。配布原本は [1の生成](data/0/controls/original.blend)・[修正](data/0/B6Q/original.blend)・[2の生成](data/1/controls/original.blend)・[修正](data/1/U5P/original.blend)をダウンロードして Blender で開く。Surface が編集対象。生成用 NPZ には同じ頂点方向の半径、仕様、対応、ハッシュを保存した。すべての修正版を保持するのは検証のためで、製品採用ではない。

リポジトリ直下から新規出力先に実行。ツールは既存出力を上書きしない。

```bash
P=tools/cloud/shape_skills
E=docs/design/livs-skill-architecture-r01/executable-r01
O=$(mktemp -d)
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
A="$E/data/0/controls"
python3 "$P" generate "$A/spec.json" "$O/base.npz"
python3 "$P" inspect "$O/base.npz"
python3 "$P" change "$O/base.npz" "$A/combined.json" "$O/pair"
python3 "$P" edit "$O/base.npz" "$A/push.json" "$O/local"
python3 "$P" replay "$O/base.npz" "$O/local/layer.npz" "$O/from-delta.npz"
python3 "$P" capture "$O/base.npz" "$O/view" --blend
python3 "$P/tests/run.py" "$O/bench"
python3 "$P/tests/verify.py" "$E" "$O/bench" "$O/audit"
```

- `edit` は [押し](data/0/controls/push.json)・[引き](data/0/controls/pull.json)・[量](data/0/controls/volume.json)・[平滑化](data/0/controls/smooth.json)を選択。単位は mm・mm³。局所軸に対し半径を1とする接平面座標で中心・範囲・固定円を指定。押引きは原点からの放射方向。固定境界を残し体積は三角錐の和で求める。平滑化は押した後の原本に適用。`transfer 元.npz 先.npz 操作.json 新規出力先` は共通支持と分割のときだけ操作を再計算。
- `change` の部位IDに続く height、span、axis、shoulder はそれぞれ高さ、支持角、支持軸、周縁の張り。範囲や固定に矛盾する変更は失敗終了。各変更は before / after / layer と処理記録を分離。変更のない場合は差分なし。ロックと対応を無視した適用は拒否する。
- `capture` は原点基準の実寸正投影。観測用4面の深度、可視性、面方向だけを `repair` に渡す。正解の頂点は評価専用。視線を球面上に戻し、三角形内の逆半径が線形になる関係で支持と局所変位を求める。大きな不足では先に S2 を使う。棄却・保留時の selected は元原本。明示的な独立票は原本ペアのハッシュと理由を必須とする。
- 例として、上の実行後は次のコマンドで1件を採点できる。別の実験は `tests/blind.py 試験先 匿名画像先 非公開順序.json` で再評価。既存の票はこの検証の原本にだけ使う。

```bash
F="$O/bench/0"
python3 "$P" repair "$F/B6Q/original.npz" "$F/reference/observe.npz" "$F/B6Q/raw/observe.npz" "$O/try"
python3 "$P" review "$F/reference.npz" "$O/try" "$F/reference" "$F/B6Q/raw" "$F/B6Q/corrected" "$O/decision" --visual "$O/audit/B6Q-vote.json"
```

[復元結果](verified.json)　取得版 `10310a875006b1600824a43e8eb7051f3d7ba66a` で空の出力先へ[再実行70.515秒](time.json)。別取得 `9eb4f93a706f9f8d79386a2b60eb40021540f62d` の検査から照合。形状・判定値・距離等40組が一致。RGBA 180枚の最大差0階調、Blender 原本4点の再撮影差0。MCP は inspect_approved による目録、形状と投影検査は別起動の CLI。全画像は実行時だけ生成し、画像照合は verify に `--first 先行試験先` を付ける。
