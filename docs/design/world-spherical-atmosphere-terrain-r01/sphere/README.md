# WORLD118 球面運動量・等温柱の検証候補

W117 は平面の運動量と球面の質量/トレーサーを個別に実証。本候補では半径 1,250 km の球面上で、単一等温大気柱の面密度 M、接平面運動量 Mv、蒸気トレーサー Q=Mq を同時に更新。地表圧力 ps=gM。T=285 K 固定、c²=RdT。ギザギザした緯度経度格子や極端な極セルは避け、20×4^level 個の球面三角セル、球面正確面積・大円弧長・面法線を計算する。共有面で質量と蒸気を等量逆向きに移す。接平面間は大円上の平行移動、圧力はポテンシャルの高い方へ等温静水圧再構成し、明示RK2と局所Coriolis回転を用いる。地形の運動量源は各面の再構成圧力との差で離散化。ローカルのCFL制約を適用。

これは等温・単層・第一空間次数の水平動力学試験であり、実際の全球気候ではない。運動量の接平面投影を行うため角運動量厳密保存を保証せず、音速ベースのRusanov散逸も大きい。全エネルギーを予報せず、湿度は受動トレーサー。鉛直交換、潜熱、放射、雲、乱流、境界層、地形や海の実データとの統合は別ゲート。計測された未達はそのまま記録する。

参照（手法の参考、コードの移植ではない）:
- Käppeli & Mishra, Well-balanced schemes for the Euler equations with gravitation: https://www.research-collection.ethz.ch/entities/publication/229629ea-7020-4f61-9425-ff4507ed99b6
- Subich, Higher-order finite volume differential operators with selective upwinding on the icosahedral spherical grid: https://www.sciencedirect.com/science/article/pii/S0021999118302869
- W117: `docs/design/world-conservative-dynamics-comparator-r01/dynamics/`

再現: Python 3.12、numpy 2.3.5、scipy 1.17.0。 `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python run.py` で実際の検査JSONとNPZを生成。(R=1250000 m, g=9.80665 m/s², rotation=24h)。合格表: rest (flat/8500m), paired budgets, pressure feedback, tracer boundedness, analytic l=1 acoustic wave resolution series, rotating zonal balanced flow resolution series; exact axial angular momentum and jet RMS gates are reported separately. 地表圧力と速度の初期・終値は同じ球面セルの配列で保存。
