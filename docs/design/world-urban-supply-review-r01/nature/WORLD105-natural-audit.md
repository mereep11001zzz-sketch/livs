# WORLD105 自然・領域の読取監査

既存領域・世界地形・原本は未変更。外交・実供給・法的境界は一切採用していない。

## P063 イェラド：原因確定
- 元地図参照のISR（実在国の地理ポリゴン；政治的採用なし）は185セル。変換後185、R03作者定義のスエズ拡幅cutに184が含まれ、陸地として生き残るのは1。R04・アトラスも1。
- PSX参照も47セル全て同cutで地理的に消失。その他LBN24、JOR352、SYR4、EGY2421セルを同cutで失う。
- P063の既存領域は4.363km²、旧W72人口候補189・都市人口162（中心人口ネリヤ130）、陸隣接P082のみ。食料候補面積0・給水実設備未検証。
- 原本のcore/filled復号SHAが両方一致したため、縮小原因は国境処理ではなく、海峡設計と地理参照の不整合。
- 既存陸内でISR/PSXの形をそのまま平行移動する幾何試験（±30セル）：最大重なり ISR 185/185、PSX 47/47。既存境界との重複 {'ISR': {'P069': 125, 'P082': 26, 'P125': 34}, 'PSX': {'P069': 38, 'P125': 9}}。領域を割り付けた結果ではない。

### 修復候補
- A local redesigned seaway preserving maritime continuity and intended independent region geographic room; would change physical coastline and require W51–W65 and W71/atlas W72–W99 dependent revalidation. Must not import literal real borders.
- B keep physical geography; re-anchor/re-shape local group after joint regional design. Translation-only best fit conflicts with existing territory; adjust affected jurisdictions with stable ID mapping, not naive overwrite.
- C leave deliberate microstate only if user affirmatively accepts, with explicit city-state area/territory and independent supply/transport validation. This does not satisfy the reference shape goal by itself.
- build-atlas enumerates active unmatched source labels in sorted order when assigning P###; introducing previously clipped source labels can shift later IDs. Preserve a stable explicit old-to-new fictional ID mapping, history links and all downstream references.

## 全172候補への波及
参照地理ポリゴンの変換後R03陸地との重なり率を計測。分割・統合国は同一参照分母を共有し、国別領域面積率と混同しない。追加島など参照なしは未定義。
75%未満の参照地理 15件、少なくとも1参照が75%未満の領域候補 10件。全177参照と全172国の対応はCSV/JSON。

| 参照コード | R03陸重なり | 主なcut損失 |
|---|---:|---|
| PSX | 0.0% (0/47) | suez_cut:47 |
| ARE | 0.0% (0/780) | south_cut:780 |
| QAT | 0.0% (0/125) | south_cut:125 |
| KWT | 0.0% (0/137) | south_cut:137 |
| OMN | 0.0% (0/3172) | south_cut:3172 |
| ISR | 0.5% (1/185) | suez_cut:184 |
| PAN | 3.0% (21/692) | central_cut:671 |
| YEM | 11.6% (515/4432) | south_cut:3917 |
| CRI | 28.6% (134/469) | central_cut:335 |
| IRN | 33.9% (5320/15711) | south_cut:10391 |
| SOL | 34.6% (601/1735) | south_cut:1134 |
| JOR | 54.6% (424/776) | suez_cut:352 |
| AZE | 55.7% (515/924) | south_cut:409 |
| SAU | 57.1% (10355/18129) | suez_cut:180, south_cut:7594 |
| EGY | 71.6% (6089/8510) | suez_cut:2421 |

## エルヴァン（N10）
- 3612陸セルすべて地形適性、すべて生育水分満足度1.0。温暖作物の生育期2区間条件は37セルのみ通過、降水依存候補37、水不足分類0、森林潜在3612。
- W88非森林農地0、森林歴史条件付き64.577km²、目標162.281km²に不足97.704km²。森林潜在は実際の森林被覆でない。寒冷作物の別仕様・実被覆・歴史/権利・貿易が未決。
- W59域内発生流出モデル年 4.875km³、水域近傍0、河川文脈27セル。旧W86・14日水需要候補 234,552,640L と同じ時刻・供給量ではない。水不足/余剰の確定不可。

## ミナシロ（N08）
- W71の水域近傍66セル、河川文脈0、局所自然はR4後未再計算。R4は地形・診断流路と固定気候の水収支のみ。
- R4仮流出（モデル年）乾燥/基準/湿潤 4.536km³ / 8.899km³ / 13.462km³。海岸・内水を分離。
- 旧W86・14日水需要候補 5,058,533,200L。モデル年と比較不可。取水・水質・貯水・処理・配水・環境流量・島間移送が未確認。

| W71島成分 | 面積km² | R4モデル年仮流出km³ | 都市候補 |
|---:|---:|---:|---|
| 2 | 16982.05 | 7.080 | N08-U01, N08-U03 |
| 1 | 4900.01 | 1.451 | N08-U02 |
| 3 | 1278.45 | 0.267 |  |
| 4 | 56.72 | 0.037 |  |
| 6 | 56.72 | 0.032 |  |
| 5 | 48.00 | 0.032 |  |

## W105人口候補への照合（旧数値を置き換えず別版）


- P063：W105人口203・都市174・地方29。14日水需要試算 324,800L。中心都市の実人数や供給の確認ではない。
- N10：W105人口3,994,103・都市2,327,920・地方1,666,183。14日需要 14×(120×2,327,920＋80×1,666,183)＝5,777,030,560L。
- N08：W105人口6,421,704・都市4,872,300・地方1,549,404。14日需要 14×(120×4,872,300＋80×1,549,404)＝9,920,796,480L。
- N08島成分3に W105の独立新拠点候補 N08-W105-P01（セル1043560）がある。旧W73拠点とは別の提案で正式採用・水供給確認なし。
- W105人口グリッドの整数集計と国別台帳は上記3国で一致。需要はゲーム内14日、W59/R4は四季モデル区間の和で異なる時間基準のため実供給過不足を判定しない。

## 合格扱い
- 元参照ラスタ・W65自然フィルター再現、W105人口と面積・各モデル量の照合のみ。法的領域、食料自給、実取水、実施設は未合格。
