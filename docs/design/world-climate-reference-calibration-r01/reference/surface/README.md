# WORLD113｜地球の地表気候参照・NASA POWER実データ

## 取得結果
23地点、23件すべてHTTP 200、実際の生JSONを保存。5変数 × 12月（＋APIのANN）を取得し、23地点×6項目＝138の数値/座標検査が合格。欠損・fill値なし。**NASA POWER/MERRA-2再解析に基づく地表気候参照**であり、個別地点の地上観測そのものではない。

- 2001年1月〜2020年12月のカスタム20年平均、NASA POWER Climatology API v2.10.2、AG community、LST。
- 公式 [Climatology API](https://power.larc.nasa.gov/docs/services/api/temporal/climatology/)、[気象データの方法論](https://power.larc.nasa.gov/docs/methodology/data/sources_meteorology/)。
- 入力T2M＝2m気温 °C、RH2M＝2m相対湿度%、PRECTOTCORR＝補正降水量 mm/day、WS10M＝10m風速 m/s、WD10M＝10m風向 度。
- 個別リクエストURL、取得時刻、HTTP情報、レスポンスSHA-256、API・単位・標高・期間・fill値・messagesを retrieval-manifest.json に保存。元のAPI responseは raw/ 内のJSON。独立の上層再解析1991〜2020参照とは平均期間が異なる。混同しない。
- 気候モデルの地球上のグリッド参照であり、施設・建築物・局地の地形・降水を解像する現地観測ではない。

## 地点の固定と独立性
固定W110の17地域アンカーはLIVSの経緯度を **R03連続参照変換**（[earth-hybrid.py](https://github.com/mereep11001zzz-sketch/livs/blob/9532b42d728887b32ff51b9ab7f1ebbf31457061/docs/design/world-map-draft-r03/earth-hybrid.py)）で地球側へ写した。R04で移動したC6だけは [R04の処理](https://github.com/mereep11001zzz-sketch/livs/blob/9532b42d728887b32ff51b9ab7f1ebbf31457061/docs/design/world-map-draft-r04/build-r04.py) の equal-area 475列西・32行南をまず逆変換し、同じR03を適用。元地点は無条件に陸へ移さず、すべて記録。W107の五つの地理モチーフはAbu Dhabi、Doha、Kuwait City、Muscat、Battirという地球側の代表地点（近似地理座標であってLIVSの国土平均・首都の確定位置ではない）。SalalahのみDhofarの季節風コントラスト用の補助地点。五つのモチーフとSalalahは17アンカーの校正対象に混入しない。NASAの応答座標は小数第3位への丸め、要求との差最大0.000496°（許容0.00051°）まで確認。

R03のNatural Earth public-domain陸域ソースの固定blob `04811d72fff2701ec67587e30ad8942675b511e3` を同じ投影・画素サイズでラスタ化して最近接点の陸／海/内水の別を診断。**地球側で水面に該当するC5-S・C7-C**は、陸地の校正基準から除外または個別照合し、元データを残す。C1-SとC6-Eは反対媒質画素への距離100km未満の沿岸注意。1:110m輪郭と等面積格子による近似であり、厳密な行政区・現代海岸線・地表観測分類ではない。5モチーフはすべて陸分類だが近岸・内水の100km以内にあり、局地的な海陸混合の可能性を残す。

## 集計定義
季節は北半球の暦でMAM（春）、JJA（夏）、SON（秋）、DJF（冬）。南半球では地元の季節名が逆だが月範囲を変更しない。降水は各月のAPI月平均日量×2001–2020の平均月日数（2月28.25日、年365.25日）の和で地球暦のmm/季・年を算出。気温・RH・風速は日数加重平均。APIのANN値は別保存しているが、丸めや日数重みなどで独立計算値と同一とは限らない。降水量の地球年／LIVSモデル年をそのまま同一の時間尺度と見なさない。

WD10Mは気象学的FROM方向、北0°から時計回り。円周平均は月方向平均の日数加重円平均で、向きの一貫性も0〜1で保存。風ベクトルの向き比較は東向き `-speed*sin(direction)`、北向き `-speed*cos(direction)` の月別近似を日数加重して計算した**proxy**。別々の月平均速さ・平均方向を掛けたものであり、時間別の成分の真の平均ではない。日・時刻別U/Vや上層参照を取得した場合も地表風とは別。実測雲・局地風速・実際のLIVS天気の判定や閾値採用をしない。

## 5地域の独立参照
|地点|地球暦の年降水 mm|MAM|JJA|SON|DJF|
|---|---:|---:|---:|---:|---:|
|Abu Dhabi|63.6|21.8|4.5|11.1|26.1|
|Doha|40.9|9.8|0.3|11.5|19.4|
|Kuwait City|46.5|11.8|0.6|6.6|27.4|
|Muscat|130.1|39.0|30.6|19.4|41.1|
|Battir|240.7|45.7|1.2|44.5|149.3|
|Salalah（Dhofar補助）|363.9|92.8|151.2|107.5|12.3|

例えばMuscatとSalalahは同一国モチーフ内で降水の季節性が異なる。全オマーン型国域を一つの降水量で判定しない。校正や地形変更は別工程。

## 再現
1. `python site-coordinates.py sites.json` — R03の変換と5近似地点＋補助。
2. `python retrieve-power.py` — NASAの直接HTTPS。4並列以下、30秒、2回まで。再取得でAPI更新があり得るので保存元データは維持。全レスポンスをハッシュ照合。
3. `python analyze-power.py --earth-land <ne_110m_land.geojson>` — 固定コミット `9532b42d728887b32ff51b9ab7f1ebbf31457061` の `docs/design/world-map-draft-r03/ne_110m_land.geojson` (SHA-256 9e0729ee253ca7d7a5c4ae9395fb1902264c5377c52e224d13dd85010e2835d9) を使用。
4. `seasonal-reference.json/csv` (4季×23行)、quality-review.json（138検査）、retrieval-manifest.json、sites.json、元23 JSONを確認。地球の参照データ収集のみ、モデル調整・採用なし。
