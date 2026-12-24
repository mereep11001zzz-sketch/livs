# 第9稿の実撮影と比較条件

[適用した設計指針](https://github.com/mereep11001zzz-sketch/livs/blob/9e32ae388bff61f51ea398df4467696896ec0661/docs/design/livs-skill-architecture-r01/nano-code2video-r01/README.md)のうち、[重複処理の整理](https://github.com/mereep11001zzz-sketch/livs/blob/9e32ae388bff61f51ea398df4467696896ec0661/.agents/skills/livs-lean-engineering/SKILL.md)と[実3Dの撮影](https://github.com/mereep11001zzz-sketch/livs/blob/9e32ae388bff61f51ea398df4467696896ec0661/.agents/skills/livs-procedural-lookdev/SKILL.md)を参照した。併読した[Blender の注意点](https://github.com/mereep11001zzz-sketch/livs/blob/9e32ae388bff61f51ea398df4467696896ec0661/.agents/skills/livs-procedural-lookdev/references/blender.md)に沿い、検証機は[受入時の CPU 環境](../START.md)を継続。抽象曲面の3視点の予備試験は、独立した比較でも人体の外観の証明でもない。この工程で外部の人体モデル、造形スクリプトや画像からの3D出力を追加していない。

## 固定した条件

- 大きさは [共通契約](../CONTRACT.md) の mm、Blender 内は m。+X は本人の右、+Y は前、+Z は上。カメラごとの原点・向き・画角・解像度・姿勢は [男性](../M01/r09/cameras.json) と [女性](../F01/r09/cameras.json) の表に保存。原画角は各人の両瞳を合わせる透視。真横・正背面の診断には正投影。原画角と全身四面は初稿から固定。第1稿は70台で、未撮影だった11台の近端または遠端だけを調整し、10台を追加した。投影と縮尺に変更はない。両者とも第2〜9稿は全80台の台帳がバイト単位で一致した。第9稿の体表・下着・両眼の対応は [原本の検査](review-r09-technical.md) と [開き直し](open-files.json) を参照。
- [共通の照明関数](../shared/lighting.py) による面光源。Cycles CPU、seed 421 固定、AgX、露出 −0.68。4灯の X をすべて反転する診断と、1灯のみ移す検査を区別。背景の色と強度は維持した。

|灯|位置 X, Y, Z　m|出力 W|直径 m|
|---|---|---:|---:|
|主光 Key|1.85, 1.25, 2.85|191|1.39|
|補助光 Fill|−1.62, 1.27, 1.88|55|1.80|
|斜め後方 Turn|−0.94, −2.10, 2.50|119|1.75|
|後方 Back|1.70, −1.35, 1.55|45|1.82|

|比較|固定・操作|実画と検査|
|---|---|---|
|第8稿と第9稿|同一個体・同じ姿勢の同じカメラ。通常は各人90枚、原画角の顔は1000角、左右35°は896角、四面は1408角、48サンプル。|[男性](../M01/r09/renders.csv) ・ [女性](../F01/r09/renders.csv) ・ [追加を含む230対の独立検査](index-r09.md)|
|面の傾き|[撮影版を開き](../shared/uniform.py)全顔を同一灰色に切り替え、保存光と反転光。下着と接続部は原本の材質のまま反転。704角、24サンプル。|[照明の照合](lighting.csv) ・ [中間の面と局所断面](surface/README.md)|
|仮材質|[同じ3カメラ](finish_probe.py)の灰色、仮の濃淡、仮色。表面と材質割り当てを照合。704角、24サンプル。|[照合結果](finish-r09.csv) ・ [M01](../views/r09/M01-finish.jpg) ・ [F01](../views/r09/F01-finish.jpg)|
|斜めの瞳|灰色の6枚を再利用し、主光または補助光のみの反転と両眼の反射設定を組み合わせる。形とカメラは固定。|[主光検査を先に固定](eye-light-plan.md) ・ [補助光の追加検査](eye-light/README.md) ・ [別担当の目視](eye-light-observation.md)|
|支持面の試作|指定部位以外を保ち、単一材は対応する単一材と、通常は通常と比べた。初読後に A/B 対応を公開。|[試作20対](support/README.md) ・ [初読](support-first.md) ・ [判定と原画像](support-review.md)|

## 使い回した処理と独立した検査

撮影切替、材質の一時変更、光源設定は共通処理に寄せた。個体の生成、観察、照合は分けた。[支持面の図](support_pairs.py)と[改稿の図](../views/changes.py)は同じ表示差の換算を使い、色ごと・ページごとに強調度を変えていない。監査側は[別の光源表](verify_lighting.py)を使い、[光線を戻す検査](check_eye_light.py)では画素の明るさから眼の輪郭を決めていない。撮影版の通常正面は撮影スクリプトを使わない起動でも再描画した。2人ともRGBAの差は0画素、PNGに残る日付と処理時間は異なる。

[造形スキル](skills.md) ・ [曲面制御と復元](hybrid.md) ・ [21領域の統合](../parts/README.md) ・ [目の入力と限界](../parts/h02/README.md) ・ [再現手順](../REPRODUCE.md)
