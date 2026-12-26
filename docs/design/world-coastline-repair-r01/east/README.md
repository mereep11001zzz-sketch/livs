# WORLD106 東地中海・スエズ局地候補比較（未採用）

元W105はR03スエズ作者cutでISR参照185セル中184セル、PSX47セルすべてを消失。固定W105原本を保持し、元陸海マスクのうち該当地域のみ実際の候補パッチを生成した。参照名・ポリゴンは地理的な照合だけで政治的領域を意味しない。

|候補|新規陸セル|面積増 km²|海路4近傍|3×3/5×5通路|旧海路候補との重複|港海セル影響|
|---|---:|---:|---|---|---:|---:|
| A 原地形局地回復＋3セル航路 | 3,128 | 13,648.5 | 接続 | True/False | 6 | 5 |
| B 陸海不変・領域再配置比較（未配分） | 0 | 0.0 | 接続 | True/True | 0 | 0 |
| C 東側優先の部分回復＋5セル航路 | 731 | 3,189.6 | 接続 | True/True | 5 | 3 |

## 元参照との重なり（全世界の原整列；追加された陸セルは未割当）

| 地理参照 | 元の変換参照セル | 元陸重なり | A追加 | C追加 |
|---|---:|---:|---:|---:|
| ISR | 185 | 1 | 184 | 184 |
| PSX | 47 | 0 | 47 | 47 |
| LBN | 105 | 81 | 24 | 24 |
| JOR | 776 | 424 | 352 | 352 |
| SYR | 1735 | 1731 | 4 | 4 |
| EGY | 8510 | 6089 | 2328 | 82 |

Bは原陸海変化0。ISR/PSXの東20セル移動比較により既存領域との重複を確認するのみ。実際の境界案・領域移し替えではない。

## 守ったもの
- 全397現W105ハブの元位置・原領域ID・陸セルを維持。現陸地消失0、既存ID変更0。追加陸地にはID未割当。
- 元の大陸陸路分離を全球4近傍接続で保持。海路は局地北/南端口間、実候補海マスク上の4近傍接続を確認。3×3/5×5は格子上の通路証明のみ（水深・実航行ではない）。
- 旧航路候補・港海位置との交差は下流の再検証対象。勝手に修正しない。

## 不足・採用前条件
- No political territory assigned or new country count changed; newly restored land remains unassigned
- Maritime route 4-neighbour and corridor clearance 3×3 / 5×5 are grid connectivity only; depth, currents, vessel width and actual infrastructure unverified
- New land has no authoritative elevation, soil, climate, hydrology, habitat or settlement state; downstream recompute required
- B translation overlaps existing territory, no assignment; preserving old IDs mandatory
- Reference shapes are geometry analogies only, not political boundaries

patch NPZ: rows/colsは連続した全世界グリッド添字、landは局地候補boolean array、original_land・added_land・removed_land・ocean・reference_code_index・old_territory_indexは監査用。局地外は未変更。

## 追加C2比較・今回の推奨統合候補（未採用）

CはEGY地理参照の重なり率72.5%を残していたため、既存Cから別試験。元の東側・海路を維持したまま、EGY参照の隣接陸地を連続した1成分212セルだけ追加した。

- C2総追加943セル、4,114.61km²。既存陸の消失、既存領域ID変更、397ハブ位置変更はいずれも0。
- EGY参照の元変換8510セルに対し重なり6383セル＝75.0059%。75%は診断上の比較閾値で、正式な境界や現実の国土面積の採用条件ではない。
- 東側ISR/PSX/LBN/JOR/SYRの回復量はCと同じ。SAU38、EGY294を含む全復元セルは原本参照コードのみ記録し、領域未割当。
- 局地5×5海路4近傍接続を維持し、Cで既に影響した旧海路5経路・港海セル3を超える新規影響は0。旧大陸間分離も維持。
- 比較原本A/B/Cは保存。今回の**統合試験の推奨入力は east-C2-hybrid.npz**。これは未採用の候補であり、政治的国境・実港湾・最終地形の採用ではない。

C2詳細は east-C2-review.json と east-C2-comparison.png。独立再読込検査は validation.json。新陸の標高、水深、土壌、資源、気候・生態、交通、人口配置および境界の決定は未実施。
