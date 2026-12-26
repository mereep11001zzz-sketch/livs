# WORLD116 静力学大気水柱の独立検証
**全球D静的柱で実算済み。気象力学・熱収支の解決や気候採用は未成立。**

## 設計
- 独立した基準湿潤空気質量（kg/m²）。海面標準圧101325Paを固定し、地表高さ・地表温度から乾燥線形気温減率6K/kmの静力学圧力を算出。層境界は地表圧の1/0.70/0.30倍。常に地面より上で、0.30倍より上の空気は計算外。天気による実際の海面圧や物理的空気の移動は未実装。
- 各層の面積あたり空気質量は差圧÷重力。乾燥気温プロファイルから温度、ジオポテンシャル高度、層中央圧を算出。標高を変えたとき圧力・質量が変わる。固定925、850、700、500hPa診断で地面より下・上端より上は無効としNaN。
- 比湿は水蒸気kg/湿潤空気kg。Murphy & Koop(2005)の飽和水蒸気圧から比湿を算出。273.15K未満は氷、以上は液水（液水と氷を個別指定も可能）。飽和水柱容量は圧力区間を5点Gauss-Legendre積分。これは層内各高度が飽和する形に対応した有効容量であり、層内の一様比湿を仮定して全位置が飽和という意味ではない。G旧箱の水柱代理値とは単位・物理意味が異なる。
- 超過容量だけから凝結、蒸気と凝結水の和を保持。潜熱はJ/m²で別記録。潜熱の熱収支還流は未実装（固定温度）、空気質量は圧力を決める基準状態であり、蒸発による気圧変化は未実装。水蒸気量は物理水の質量としてkg/m²=mm。
- 25細分ネイティブ地形を各サブ柱として計算し、粗セルへ面積で空気質量・水容量を厳密集約。気温・中心圧・中心高さは層質量加重の診断値。粗平均地形だけを使う有効柱も比較可能。

## 実算
- 58試験（静的な単位・埋没・飽和・潜熱・ネイティブ混合・4季節D原本検証等）、全合格。D原本SHA一致。4季節×300×600、各場所25ネイティブ柱。最大空気質量閉鎖残差8.185e-12 kg/m²、飽和調整残差0 mm（容量1.1倍の人工初期値試験）。実際の動的凝結量を意味しない。
- D全世界の飽和容量（粗格子水量の合計）は6.409〜6.837百万mm-cell。地表圧の最低34,727Pa、最高101,325Pa。ネイティブ面積集約と粗セル有効柱の飽和容量差RMSE .00995〜.03381mm。各季節の配列SHAと固定地点の数値抜粋を保存。
- 観測比較：IGRA 2001–2020 の被覆合格850hPa温度から、700hPa・500hPaの条件付き乾燥プロファイルを計算。700hPa T RMSE2.159K、高度差RMSE7.865m（33局季時刻、7局）、500hPa T3.600K、高度差35.995m（31局季時刻、7局）。観測850hPaから出発する診断であり、LIVS絶対地表温度・気圧の実測ではない。観測比湿比中央値は .577/.176、一定飽和率とした代理比は .640/.275。上層の飽和率は一律固定できない。
- ERA5 2001単年同じ条件付きプロファイルT RMSE2.052K/3.990K、23地点×4季節各92例。地球側の地表気圧マスクなしのため参考のみ。平年値や実測との絶対一致としない。

## 再現・インターフェース
physical_column.py はnumpyのみ。build_column(T_ground_C,L,h_land_m,native_height_m=None,native_land=None,tland_C=None,tsea_C=None) は粗2D場またはスカラー、native指定時は共通細分比と実体地表型配列を使用。air_mass_kg_m2 / capacity_mm / temperature_K / pressure_mid_Pa / qsat_kgkg / height_mid_m は層軸2、pressure/height_interfaces は境界軸3。surface_pressure_Pa は2D。condense(water_mm,capacity_mm,air_mass_kg_m2,T_K,fraction=1) は蒸気・凝結水・潜熱・潜在温度上昇を返す。qsat(T_K,p_Pa,phase="liquid"|"ice"|"equilibrium") とpressure_ground(T_K,z_m)も独立使用可。
validate_column.py は保存済みW111 D／W112 G／W114 IGRAとERA5の対応を読んで実算。quadrature-check.py は数値積分の独立検査。D-column-exact-samples.npz に23個以下の有効固定点を元配列float64のまま保存（実際の点数は coarse_cell_id）。全大配列は再現可能で重複保存しない。

## 出典
- Murphy & Koop (2005), Review of the vapour pressures of ice and supercooled water for atmospheric applications, https://doi.org/10.1256/qj.04.94
- NCAR EOL, Water Vapor Pressure Formulations, https://www.eol.ucar.edu/data-software/conventions-and-standards/water-vapor-pressure-formulations
- NOAA AOML, hypsometric equation, https://www.aoml.noaa.gov/ftp/hrd/annane/prelim_notes/hypsometric_equation.pdf
- NOAA NCEI IGRA2 https://www.ncei.noaa.gov/products/weather-balloon/integrated-global-radiosonde-archive ; ERA5 Planette https://github.com/PlanetteAI/planette_era5_archive ; W114保存値の出典と被覆情報は元資料に保持。
