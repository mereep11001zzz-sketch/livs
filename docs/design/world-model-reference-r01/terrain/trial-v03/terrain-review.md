# WORLD103 N08/N12 地形不足の診断と局地詳細候補

地球の実在地形は標高スケール参照のみ。既存LIVS原本の国境・海岸・面積・都市座標・W51/W60世界粗格子は変更なし。

## 原因
- W51 600x300 coarse interpolated to 3000x1500; G02 only strengthens ocean trench, not terrestrial arc
- 142E/37N 450m broad Gaussian is insufficient to form island ridges
- G03 old European mountain guide is central/south, no dedicated northern Scandinavian ridge
- coast-distance taper at 24km and land shoreline cap 40m suppress narrow islands/peninsulas
- W71 changed island outline and routing locally; it did not solve mountain terrain

## 候補比較
| 国 | 旧最高標高 | 候補最高標高 | 500m超旧→候補 | 1500m超旧→候補 | 細分面積 | 河川出口仮診断 |
|---|---:|---:|---:|---:|---:|---|
| N08 ミナシロ | 267m | 2847m | 0.0→59.9% | 0.0→18.3% | 23,321.96 km² | 海岸 20,569・国境 0・内水 811セル |
| N12 スキェルナ | 223m | 2188m | 0.0→57.5% | 0.0→12.6% | 36,560.28 km² | 海岸 19,528・国境 13,988・内水 0セル |

全セルを海岸/内水/未検証の越境ハンドオフへ分配。充填面の逆勾配・循環・累積損失なし。生標高の逆勾配は貯留/地形調整が必要であり、実河川の合格ではない。

### 追加欧州4か国（原本のみ）
- N10 エルヴァン：面積 15,760 km²、標高 109〜1450m、人口候補 162,280。
- N11 ブレイノル：面積 3,299 km²、標高 15〜98m、人口候補 92,405。
- N13 ヴェルシア：面積 3,089 km²、標高 332〜1218m、人口候補 362,922。
- N14 ドレヴァニ：面積 24,182 km²、標高 40〜1386m、人口候補 359,194。

## 未確認・採用前の依存
- Subcell subdivision 2x2 equal-area cells is local design only; no actual river data or erosion model
- Source coast/political boundary/hub parent cells locked to preserve continuity; border handoffs unresolved
- 55 percent nearest-neighbour diagnostic grid slope cap is a provisional small-scale screening parameter, not a real cliff limit; trial-v01 revealed 140 percent steps on N12 narrow high-latitude subcells
- Ridge amplitude and route paths are fictional test parameters, not real summit or river measurements
- W58 climate, W64 soils, W65 resource conditions are stale for changed terrain; recalculate local climate/water/soil/resources, then transport/urban suitability before promotion
- N12 border-crossing geology must be jointly verified across neighbouring countries; no border clipping accepted as final physical ridge
- No marine/cross-border infrastructure verified and no species/biome acceptance

## 実在資料（標高目安のみ）
- Japan GSI Fuji 3776m as real-world scale only：https://www.gsi.go.jp/WNEW/PRESS-RELEASE/keikaku61003.html
- GSI mountain inventory morphology：https://maps.gsi.go.jp/3d/mountain/mountain.html
- Norway NVE survey and Galdhopiggen 2469 as scale only：https://publikasjoner.nve.no/rapport/2021/rapport2021_31.pdf#page=85
- SSB mapping authority geography：https://www.ssb.no/en/befolkning/artikler-og-publikasjoner/_attachment/225814?_ts=14d005aeb20#page=8
