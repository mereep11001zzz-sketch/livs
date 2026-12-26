# WORLD110｜南沿岸山地の地理・解像度監査（設計根拠）
W109 L地形を固定した今回の比較に、外部標高を無断で混ぜない。地形担当のR03逆変換によるDhofar/Hajar実格子断面を根拠に、実在の参考地形とモデル解像度の違いを整理する。

- [オマーン政府の地理概要](https://www.omaninfo.om/en/pages/161/show/572/)：Dhofarの山地は東西約400km、山地幅は最大約23km、最高標高2,500m。南岸の一部には季節雨と平野があり、山地と内陸砂漠がつながる。
- [オマーン環境庁が提供するAl-Qara水文研究](https://www.ea.gov.om/media/2ujnmzs5/impact-of-the-al-qara-mountain-fogwater-forest-on-groundwater-recharge-in-salalah-coastal-aquifer-oman.pdf)：Al-Qara高原の標高は概ね700–900m、南斜面は急で谷を伴う。実地形の水循環と植生の関連を参考とし、LIVSの水量へ直接コピーしない。
- [オマーン気象局：モンスーン](https://met.caa.gov.om/en/publication/monsoon/)・[季節風と沿岸冷却](https://met.caa.gov.om/en/publication/how-the-indian-monsoon-affects-the-temperature-along-the-southeast-coast-of-oman/)：風上の雲・霧・小雨と乾いた内陸、季節的な海面冷却・湧昇の違いが重要。国全域の降水倍率ではこの違いを表現できない。
- [NOAA：全球の大気循環](https://www.noaa.gov/jetstream/global/global-atmospheric-circulations)、[NOAA気候用語](https://psl.noaa.gov/enso/glossary.html)：上昇と下降、亜熱帯高圧による乾燥を参照し、全球共通の背景凝結を抑える診断試験を別途実行。係数.5・ITCZ相対28°・幅8°は未校正のLIVS仮値で、資料から測った値ではない。

ETOPO2022は[NOAA公式データ](https://www.ncei.noaa.gov/products/etopo-global-relief-model)・[ERDDAP原本](https://coastwatch.pfeg.noaa.gov/erddap/griddap/ETOPO_2022_v1_15s_Lon0360.html)を候補にし、範囲15–28°N, 51–61°Eの少量抽出を試みたが、ネットワーク側の応答がなく（ETOPO1代替もHTTP503）、データバイトを取得できなかった。DEM標高を取得・適用したとは扱わない。公式地理記述とL格子の比較は可能。

## 解像度の意味
LIVSの水平距離が地球の半径比に概ね対応する場合（R03実際のゆがみは別途照合）、23km幅の現実地形は約4.5km幅になる。一方、native 1500×3000のセルは近隣緯度16°で約2km、気候300×600は約10km以上。山の高さは水平距離と同じ比率で縮めないという既決設定のため、細い山地が平均標高で消える。必要な次工程では、nativeでの山地候補と圧縮幅を確かめ、気候セルの**平均標高だけでなく風向別の高低差・障壁・風下の水分変化**を比較する。霧や低雲・沿岸冷却を独立した状態として扱う設計も必要。今回の比較では地形・国境・都市IDを一切変更していない。
