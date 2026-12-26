# WORLD114｜地球側気候参照の地域内対比拡張（36点・12組）

## 範囲・結果
WORLD113と同じNASA POWER実APIを使い、**新規36地点すべてHTTP200**、元のJSONを取得してSHA256保存。W113の23地点と同じ経緯度はゼロ。従来の17アンカーや5地域モチーフを置換・移動せず、比較用の地球側近似点だけを増やした。predeclaration.json（選定時刻・sites.jsonのSHA256）と retrieval-manifest.json の取得時刻・URL・元bytes SHA256を照合できる。全36地点×6項目＝216数値・座標検査合格。欠損なし。

- 元データ：NASA POWER MERRA2/POWER Climatology API v2.10.2、AG、LST、2001年1月〜2020年12月の20年気候平均。元5変数T2M（℃）、RH2M（%）、PRECTOTCORR（mm/day）、WS10M（m/s）、WD10M（度）。[NASA公式API](https://power.larc.nasa.gov/docs/services/api/temporal/climatology/)・[風向の定義](https://power.larc.nasa.gov/docs/methodology/data/sources_meteorology/)。
- W113と同じ列・値定義を保つ。地球暦平均月日数で日降水を月／季／年総量に換算。MAM・JJA・SON・DJFは北半球の月の区切りで、南半球の地元季節と逆になる。地球年mmとLIVSモデル年mmを絶対同値としない。
- 地点名・座標は地域モチーフ近似点、観測所・山頂の正確な測量位置ではない。NASA MERRA-2再解析の気象格子は0.5°×0.625°。報告格子標高は実地点標高とは異なるため、近接点の局地的風上・風下や標高差を必ず解像するわけではない。[公式データ精度](https://power.larc.nasa.gov/docs/services/)・[格子標高](https://power.larc.nasa.gov/docs/faqs/data/)。
- 風向は北から時計回りのFROM。円平均と、東向き -speed*sin(direction)、北向き -speed*cos(direction) の月別近似を日数加重したproxyを保存。実時間の風成分平均ではない。1991–2020の上層参照とは期間や高度が異なる。

## 対比組
|組|3地点の年降水量 mm（地球年）|
|---|---|
|Dhofar|Mirbat 301.1・Jabal Qara 363.9・Thumrait 127.8|
|Hajar|Sohar 124.5・Jabal Shams 143.4・Nizwa 143.4|
|UAE|Fujairah 117.2・Jebel Jais 109.2・Liwa 22.9|
|地中海南部|Antalya 827.2・Taurus 778.4・Konya 394.4|
|南レヴァント|Gaza 219.8・Hebron 240.7・Jericho 265.4|
|ベンガル湾モンスーン|Chattogram 3060.5・Shillong 3043.5・Sylhet 3707.7|
|西ガーツモンスーン|Mumbai 2508.6・Mahabaleshwar 1908.4・Pune 1729.6|
|Cascades|Seattle 1232.2・Snoqualmie 1762.5・Yakima 512.3|
|南アンデス|Valdivia 1110.4・Villarrica 1070.1・Bariloche 855.5|
|豪州北東部|Cairns 1935.9・Atherton 1888.4・Georgetown 750.8|
|ナミブ|Swakopmund 111.3・Windhoek 441.8・Gobabis 357.0|
|日本|Tokyo 1693.4・Nikko 1563.1・Niigata 1702.4|

DhofarのJJA（6–8月）降水は105.1・151.2・47.2mm。MediterraneanのAntalya・TaurusはDJF453.4・417.4mmに対しJJA28.6・18.1mm、レヴァント3地点もDJF134.0–172.6mmに対しJJA0.9–1.8mm。ベンガル湾・西ガーツはJJAが非常に多い。これは地域毎の季節性の参照であり、LIVSの未決しきい値や各山地の物理を確定するものではない。

## 品質の限界と回帰防止
- W113とW114の全5変数・全月・ANNの系列を照合したところ、W114を含む完全一致3組：PSX (Battir)＝LV-HEBRON、OMN-DHOFAR (Salalah)＝DH-QARA、HJ-SHAMS＝HJ-NIZWA。地点は異なるが数値は同一、独立の格子証拠として二重計上しない。12対比組のうち11組は組内3系列が異なる。
- 名目highland地点の報告格子標高が他2地点を上回るのは7/12組。Dhofar/Hajar/UAE/西ガーツ/南アンデスの5組ではこの単純な役割順位が未解像。例えばJabal Qaraは格子336.84m、Thumrait格子567.61m、Jebel Jais格子187.4m、Fujairah格子212.48m。現実の山頂の標高を解像する保証ではない。風上・風下の局所検証には細かい解像度・地形・観測を別途必要とする。
- R03の固定Natural Earth陸地1:110mの元図形をW113と同じ等面積格子で判定、36/36点が陸分類。粗格子の沿岸/内水近傍は注意として保存し、土地座標へのスナップをしない。
- seasonal-reference.jsonにはW113と同じメタデータ・季節集計・raw hash欄に、group/role/earth_continent/LIVS_continent_motif_hint/expected_contrast_design_question、元W113比較ID、同一系列と格子標高役割フラグを追加。LIVS経緯度は全地点null。豪州3地点はC6を意味するため、後でR03逆写像、R04のC6移動（x −475、y +32）を考慮する。ここではLIVSへの対応位置を勝手に採用しない。

## 再現
1. sites.json と predeclaration.json が問い合わせ前に固定した成果（predeclare-sites.py は履歴再現用。原本の選定時刻・ハッシュを上書きしない）。
2. retrieve-power.py で直接HTTPS取得。4並列、30秒、2試行以下。再取得可能だが元のraw JSONとmanifestを保持する。
3. python analyze-power.py --earth-land <R03のne_110m_land.geojson>：固定コミット9532b42d728887b32ff51b9ab7f1ebbf31457061、docs/design/world-map-draft-r03/ne_110m_land.geojson、SHA256 9e0729ee253ca7d7a5c4ae9395fb1902264c5377c52e224d13dd85010e2835d9。
4. python compare-pairs.py --prior <WORLD113の地表参照フォルダ>：固定基準fe8538a02917ed9e7bc5726292753eab2b491d23（docs/design/world-climate-reference-calibration-r01/reference/surface/）のW113先行23点と照合。先行原本はW114側に複製しない。
5. draw-pairs.py：36点12組の実際の季別降水図。組ごとに縦軸の目盛が異なる。図の標高はAPI格子平均。

成果：raw/36JSON、retrieval-manifest.json、predeclaration.json、sites.json、seasonal-reference.json/csv、paired-comparison.json/csv、quality-review.json、各再現スクリプト、地理出典ノート、図。データ取得・地域内対比のみで、LIVS採用値確定・モデル変更・ゲーム実装なし。
