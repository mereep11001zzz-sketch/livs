# W114 参照対応の事前規則（POWER新取得前）
W113のC5-S/C7-C/OMN Muscatの参照・品質フラグ・除外は永久保持。W110の評価領域/点/閾値、既存国域・都市・地形IDを変更しない。新しい比較対応は別IDで記録し、W110採点には投入しない。
- R03の原式はnative整数row/colの等積座標から連続Earth source点を生成し、rintしたsource rasterで原マッピングを照合。表示用native中心も別表示。R04 C6移動(-475,+32)は対象3点に該当しない。Earth source rasterはW113同じNatural Earth 1:110m原本（未拡張・未切断）をビット単位で再現。境界100km未満を沿岸要注意。
- C5-S：固定45km世界球面の内側かつW110固定の気象粗セルID（land_fraction>=.5）内の既存native landのみ。南米南東の低地草原の地理代理としてsource lon[-70,-55],lat[-46,-34]に限定し、世界地表標高<=1000m、source raster land。世界元点からの球面距離→source元点からの距離→nativeIDの最小順。地理しか見ない。植生実測/草原種は保証なし。
- C7-C：同じ固定30km＋粗セルIDかつ既存native land、source南極大陸側（lat<=-60）でEarth coast<=100km、model coast<=20km、world標高<=500mの沿岸代理。選択順は同上。該当なしなら本対応は未解決とし、W110の円・粗セル外を広げるのではなく、別IDの地理比較候補を作る。別候補は同じ南極/沿岸条件・世界緯度[-80,-60]・source元点から最近傍（tie world距離→ID）。露岩/氷床の観測は別途必要。海岸を越えた移動距離を公開。
- OMN-MUSCAT：元Earth点(58.41,23.61)を連続逆算し、そのworld native点が海であるか記録。W110固定OMN全2954個体IDのみ、Earth source raster land、source元点から100km以下、model海岸<=20km・world高さ<=200mの沿岸低地代理。source元点との距離→world逆算点距離→ID最小。100km以内に不在なら元対応未解決、同じ国域から別IDで最寄り対応（距離制約のみ除外）として報告。
- 上記の選定は標高/位置/ID/地理のみで実行し、POWER降水・気温の取得結果を参照しない。原W113候補のland flagsやW110ゲートは変えない。新たなPOWER要求は固定選定JSONのhashを作成後のみ。取得不能は未取得。実Earth季節とLIVSモデル季の絶対量を直接等置しない。
