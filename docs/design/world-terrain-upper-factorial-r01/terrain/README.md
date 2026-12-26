# WORLD115｜地形 E（観測地形参照による局所比較候補・採用なし）
W114固定 39cf7b36eb489f8f95fba4a2e3b163d4c0383974。D標高原本 c190ef4d... を保存したまま、地形の役割の違いを実際の地球地形原本で比較する。気候・降水目標、国単位補正、点の気候データは地形変更計算に使わない。既定の36地点・12群は動かさない。177国の領域ID・陸海・沿岸・全水面・397拠点のセルと標高を保持、旧Lの936補正セルとDの706補正セルも完全保持。

## 実物地形原本
- [EarthScope GMT Earth Relief distribution](https://data.earthscope.org/archive/gmt/static/server/earth/earth_relief/) から [6 arcmin pixel grid](https://data.earthscope.org/archive/gmt/static/server/earth/earth_relief/earth_relief_06m_p.grd) を実取得（HTTP200、8,390,056 bytes、SHA d14721201a98cc407363d85e0488be30840844277a055701ac7b8a0757e7c17d）。
- ファイル実メタデータ: SRTM15_V2.4、3600×1800、6分角格子、11.2km fullwidth Gaussian filtering、格子登録pixel、標高縮尺0.5m、CF-1.7。原典 [Tozer et al. 2019](https://doi.org/10.1029/2019EA000658)、[GMT earth relief documentation](https://www.generic-mapping-tools.org/remote-datasets/earth-relief.html)。最新GMT文書の版・フィルターとダウンロードファイル実版の記載が異なる場合は、実ファイル内メタデータを優先する。
- 10分角も取得成功したが、6分角を先に優先する契約で未使用。6分角gridline URLは404。元データそのままの実地球標高でも、ゲーム側の実際の測量でもない。地球側0.1°の平均化済み地形参照である。
- source-relief-crops.npz は元の座標軸と半メートル単位の元格子整数を12地理群分、全補間領域を含めて抽出した原本部分集合。完全原本は別保存、部分集合から再構築したE標高9,000,000 bytesと全3 patch/coarse NPZのバイトSHAが一致。compact-replay-validation.json に記録。再取得不要で再現可能。

## 比較設計
geometry-freeze.json で範囲・保護・物理地形判定を先に固定。対象10群は3固定点から半径15km完全混合・45kmまでコサイン減衰。Dhofar/Hajar群は保護。R03連続写像とC6逆移動により地球側格子を双線形補間し、既存D標高との混合。元データの海底を陸地に輸入しないため、標高0以下の参照は除外、0〜150mは混合強度を減らす。既存拠点・補正セル近傍も滑らかに保護する。本工程は地形の粗い不足を示す比較であり、局所地形を完成させるものではない。

## 実計算
17,089陸地セル、905粗格子、約74,565km²（世界陸地の約1.03%）を変更。標高差−4,292〜+2,213m。Dの全陸地1,664,541セルと全水体、全397拠点、L/D補正セルを維持。E完全配列SHA 04c3aa18fb1085990bf1905fdf9cee56dd96fe26527064abe0e49c4afdc94800。E-from-D / E-from-C patch は cell_id int32 と height_m int16 の上書き形式。coarse-height-delta は変化した粗格子のD/E陸地平均標高と陸分率を保存。

固定点の高地>海岸かつ内陸の単純順位はD 3/11→E 10/11（Hajarの海岸は水面なので順位対象外）。高地−海岸150m以上4/11→10/11、高地−内陸100m以上2/12→12/12。ただし順位を物理合格としない。独立した海岸低地＋海まで20km以内は4/11→4/11。海岸から遠い地点の位置と海域の不整合は標高操作では修正不可。海底混入防止のためJericho負標高谷・NiigataやMirbatの元データの混合水面をそのまま採用せず、分離未完とした。沿岸Hajarの水面不一致はそのまま。

例：Jais 30→982m、Taurus 57→1810m、Hebron 40→668m、Shillong 166→1332m、Ghats 169→1012m、Nikko 82→972m。Bariloche内陸4340→904m。Seattleは2579→1919mで依然低地ではなく、元世界海岸距離87.7km。Cascadesでは局所差分が既存広域山地と大きく衝突。実際の地球沿岸とLIVSの沿岸が一致しない状態で標高だけを混合することの限界。

## 重大な未合格条件
変更隣接辺の勾配p95 5.48→15.89%、p99 8.66→26.91%、最大26.97→143.44%。40%超0→128辺、60%超0→52辺、100%超0→6辺。最高差はCascadesの1.687km間にE標高2,602→182m。地球より水平距離が短く、垂直標高を維持するため勾配は増すが、特に元地形と海岸対応の不一致が原因の急崖候補を地形の完成として受け入れられない。新しい地形で水路・生態・都市・交通の実成立を確認するまではE不採用。3枚の実数値比較図は過度な局所混合の形状も隠さず示す。地形修正案同士の気候比較に使用可能だが、気候合格・地理の最終採用を意味しない。

Hajar群の保護は固定点近傍12kmで完全・20kmまで移行に限るため、UAE対象域が広いHajar図の北側に変更として現れる。Hajar全域無変更という意味ではない。Hajar固定3地点のD/E標高不変、Dhofarの旧D補正706セル完全不変。地形連続性の合格にはさらに広域山脈と接続する処理が必要。

再現手順：build-terrain.py WORK SHARED source-relief-crops.npz D-height_m.bin fixed-geometry-sites.json hubs.json D-from-L-height-patch.npz D-from-C-height-patch.npz を実行。SHAREDはW109から保存済みL-from-C-height-patch.npz・W106 combined-land-topology.npz・W108 territorial-allocation-W108.npzを含む。E_OUTPUT環境変数で別出力先を指定できる。既存成果物は上書きしない。完全原本grdを指定した場合はsource cropも生成。既存環境のlibnetcdfを利用するが、cropのみの再計算にはPython/NumPy/SciPyで足りる。
