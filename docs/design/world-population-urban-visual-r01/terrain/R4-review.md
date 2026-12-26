# WORLD104 R4：局地地形・集水再検証（未採用）

WORLD103 R2/R3 と原本を保持。地形形状の数値候補・集水/水収支は実河川・実気候ではない。

## 旧案比較

### N08
- 旧R3最高 2847m → R4 2931m。凹凸p99 166m、谷刻みp99 38m。
- 生標高逆勾配 3→0、診断上の窪地 9→0、最大充填 46→0m。
- R3低地 3,800細胞中、排水補正で変わった細胞 4。固定境界・ハブは変化0。
- 参考シナリオ年流出 8.90 km³（四季モデル区間の和、未校正）。乾燥/湿潤比較 4.54/13.46 km³。越境・内水は海への流出と分離。

### N12
- 旧R3最高 2188m → R4 2310m。凹凸p99 173m、谷刻みp99 60m。
- 生標高逆勾配 11→0、診断上の窪地 22→0、最大充填 8→0m。
- R3低地 4,882細胞中、排水補正で変わった細胞 0。固定境界・ハブは変化0。
- 参考シナリオ年流出 3.84 km³（四季モデル区間の和、未校正）。乾燥/湿潤比較 2.64/5.05 km³。越境・内水は海への流出と分離。

## 欧州追加4国：修正候補の優先度
- N10 エルヴァン：priority 2: min 109m/median 775m/max 1450m; compare lower plains and source catchment, preserve highland where supported
- N11 ブレイノル：priority 1: max 98m, almost flat island relief; verify coastal highlands and actual drainage before local patch
- N13 ヴェルシア：priority 1: minimum 332m despite Adriatic-like country reference; verify coastline vs inland placement and actual port eligibility; do not force coast
- N14 ドレヴァニ：priority 2: median 1038m/min 40m; compare lowland extent and river plain, G03 broad uplift may over-dominate

## 残る検証
- Actual precipitation response to ridge windward/leeward not simulated; ±25% is scenario range not statistical confidence
- Soil capacity and material become stale; W65 resource/economic/city and transport must be recalculated before world integration
- N12 cross-border terminal handoff remains unresolved; count and volume explicitly separated from sea
- R4 geomorphology is generated local candidate; no measured real-world DEM or true physical erosion calibrated
- Fine scale 2x equal-area diagnostic ~1.09km²; no village roads/river mesh/fjord coast shape solved
- If locked pit or cuts conflict with settlement engineering, require further local review; no automatic global promotion
