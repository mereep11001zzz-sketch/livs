# R21 参照の範囲（研究候補）

- Morrison & Milbrandt (2015), [Parameterization of Cloud Microphysics Based on the Prediction of Bulk Ice Particle Properties. Part I](https://doi.org/10.1175/JAS-D-14-0065.1). 氷の全質量・着氷質量・着氷体積・個数の独立状態を持つP3の一次論文。LIVSにも同じ種類の保存量があることと連続着氷を区別する設計の根拠。P3の係数や観測を今回新規再実行した証拠ではない。
- Morrison et al., [A Complete Three-Moment Representation of Ice in the P3 Microphysics Scheme](https://doi.org/10.1029/2024MS004644). 収集による質量成長と自己収集の粒数変化を区別し、雲水収集が粒径分布を広げることを扱う一次論文。小滴より大きい氷の投影面積・落下速度を想定する近似も記載される。粒径分布の広がりは今回の凍結幾何・一群の平均成長モデルでは自動的に成立しないため、残課題として保持。
- 上記検索結果の要旨・本文抜粋を確認。DOI本文の再アクセスはツールで失敗したため、式の係数を移植・同定したとは主張しない。1%/0.1%/0.01%質量比境界は数値感度候補で、P3規格ではない。
- 参照の連続性：R20の凍結物理入力、R09–R19の個別WRF/PySDM等参照試験、R10 WSM6混相モデル地面降水0.208965743855 kg/m²を使用する。同値を合わせ込む目的にしない。モデル比較は独立観測の検証ではない。
