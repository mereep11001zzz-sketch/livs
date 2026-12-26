# WORLD113 上空大気の独立した地球参照
## 現状：数値原本未取得
NOAA PSLのNCEP/NCAR Reanalysis 1、1991–2020年の月別長期平均を公式データセットとして特定。U/V成分、気温、比湿、地表気圧。実データ取得を10経路で試したが、受信数値ゼロ。HTTP原本・OPeNDAPテキスト・NCSS・ERDDAP代替・別クラウドERA5・ブラウザーでも未取得。接続タイムアウトを公開データ自体の不存在とは扱わない。再現用スクリプトは構文確認のみで、実原本での実行・検証は未完。数値CSVは生成していない。

## 出典と資料の区分
- [NOAA PSL NCEP-NCAR Reanalysis 1](https://psl.noaa.gov/data/gridded/data.ncep.reanalysis.html) は観測を同化したモデル再解析、実況観測そのものではない。圧力面2.5°格子（73×144）、17圧力面。
- [U風1991–2020メタデータ](https://psl.noaa.gov/thredds/dodsC/Datasets/ncep.reanalysis.derived/pressure/uwnd.mon.ltm.1991-2020.nc.html) はm/s、1991年1月～2020年12月、12か月の長期平均を明示。V風も同名体系。風の向きは東向きU・北向きV成分で表す。
- [比湿の公式メタデータ](https://psl.noaa.gov/thredds/dodsC/Datasets/ncep.reanalysis.derived/pressure/shum.mon.ltm.1991-2020.nc.html) はg/kg。対象圧力面の存在は実原本で再確認する。
- [地表気圧の公式メタデータ](https://psl.noaa.gov/thredds/dodsC/Datasets/ncep.reanalysis/Monthlies/surface/pres.mon.ltm.1991-2020.nc.html) はmillibars、同期間。圧力面が月平均地表気圧より大きいと地中に相当するため除外する。月平均判定は全時点で地上だったことを保証しない。
- [WeatherBench2](https://weatherbench2.readthedocs.io/en/latest/data-guide.html) の1990–2019年ERA5 climatology は別基準期間・別再解析の代替候補、NOAAの1991–2020原本と混在させない。

## 物理方向についてのみ根拠あり
- [NOAA PSL Atlas](https://psl.noaa.gov/data/ncep_reanalysis/examples.html)：インド季節風は夏冬の風向反転が重要。これは地域・季節の方向の参考で、LIVS各セルの風速を指定する数値表ではない。
- [NOAA Climate.gov ジェット気流](https://www.climate.gov/news-features/blogs/enso/what-jet-stream)：中緯度上空に偏西風の強い帯、温度差や季節に伴って移動。一定の緯度帯を固定して全時期・地域を同じ風にする根拠ではない。
- [オマーン気象局 Monsoon](https://met.caa.gov.om/en/publication/monsoon/) と [Fresh Winds](https://met.caa.gov.om/en/publication/fresh-winds/) は夏の主に南西風、冬の北～北西風、沿岸の季節条件を説明。地表現象であり925/850/700/500hPa各点の数値の代用不可。
- [オマーン気象局沿岸冷却](https://met.caa.gov.om/en/publication/how-the-indian-monsoon-affects-the-temperature-along-the-southeast-coast-of-oman/) は湧昇、雲量、湿潤風の複合効果でドファール沿岸が夏季に他地域より涼しいことを説明。LIVSの水分・雲・湧昇の独立数値検証は別課題。

## 再取得・検証設計（凍結）
sites.jsonは表層担当の原本（17固定アンカーのR03逆変換＋C6逆移動、5国参考都市、補助ドファール1地点、計23地点）の複製。Earth座標への最近傍2.5°セルを採択。地球の点と世界の点は同一ではない。月別U/V/air/shum、925/850/700/500hPaを対象、出典の単位・期間・座標・有効年数を保存、地中候補と有効年数不足は比較対象外。DJF/MAM/JJA/SONは地球暦の月日数で加重、南半球の季節名と混同しない。ベクトル成分を平均してから向きを計算し、平均風速とベクトル平均速度の差を保持する。国・地点別の係数調整には使わない。地球上の数値が回収できないままLIVS気候の物理精度合格を宣言してはならない。

実行例: `python retrieve_and_sample.py /path/to/raw-noaa-data`（依存: Python, numpy, netCDF4, curl）。原本取得後、全地点の月別・季節別CSVと原本SHAを生成。圧力面/地表気圧欠落の場合は欠損数値を出力または明示的に停止する。保存したHTTP試行ログはエラー証拠であり、データ取得成功証拠ではない。
