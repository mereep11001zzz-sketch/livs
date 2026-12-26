# 地点選定と根拠（気候値に先立つ地理モチーフ）
- Oman の南部と北部気象点の区別は、[Oman 気象当局 2012年国別報告、観測点地図](https://coemct.met.gov.om/pluginfile.php/694/mod_resource/content/0/National%20Report_cyclone.pdf#page=3) にある Salalah, Qairoon Hairiti, Thumrait, Jabal Shams, Majis (Sohar) 等の地域名を参考にした。W114の座標は各地区の近似サンプルで、既存観測点の正確な場所・観測データではない。
- 高地・内陸の地域属性：[オマーン公的観光案内のJabal Shams](https://ironman.experienceoman.om/en/destination/jebs-6)、[Al Dakhiliyah](https://experienceoman.om/destinations/al-dakhiliyah)。
- UAE北部山地：[Ras Al Khaimah公的観光案内・地理](https://visitrasalkhaimah.com/about-ras-al-khaimah/geography/)、[Jebel Jais](https://visitrasalkhaimah.com/location/place/jebel-jais/)。山地・峠・盆地の標高をNASAの報告格子標高と同じものとしない。
- その他の都市・近傍山地の地名と座標は予め設計した地域モチーフの近似採取点。対象地点の行政的な中心、正確な頂上・気象観測所座標として出典確認した値ではない。緯度経度を意図する比較の位置として明示し、実際の応答値・格子標高・地理照合を後段の品質確認で評価する。現実の国や地域の政治的区分を設計へ導入するものではない。
- [NASA POWERのMethods](https://power.larc.nasa.gov/docs/methodology/)、[データ提供精度](https://power.larc.nasa.gov/docs/services/)、[格子標高の解釈](https://power.larc.nasa.gov/docs/faqs/data/)：標準気象格子0.5°×0.625°、標高は元の解像度格子平均。近接点は同一格子列を返しうる。実際の海岸／山頂／都市の固有値として扱わない。 
- W113との地点対応の再設計は別担当工程。W114増分36点はEarth座標固定、LIVS座標はnull。豪州の3点はC6のR04移設を考慮した投影が必要で、対応座標をここでは生成しない。
