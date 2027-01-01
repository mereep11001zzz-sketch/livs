# R16 参照・評価範囲
- [R15固定版](https://github.com/mereep11001zzz-sketch/livs/tree/233dfaf8f912073a245451251edc3166c1601e69/docs/design/world-physical-climate-qualification-r15): 59本の降水柱、蒸発・凝結・昇華、氷凝集代理通風、物理域外の保持、実行出力と不合格判定。R16は物理参照を変更せず数値表現と交換順序を比較する。
- [Gierens and Bretl 2009](https://doi.org/10.5194/acp-9-7481-2009): 氷の昇華に伴う粒数損失と質量損失が単一関係にならないこと、湿度往復時の人工的消失。R16の同N/M反例、粒径二乗解析試験は独自入力。論文の実測再現ではない。
- [ARCA box](https://doi.org/10.5194/gmd-15-7257-2022): 固定格子と移動平均方式の数値拡散の違い。R16は固定格子内の複数実質量群という独自の有限容量近似であり、ARCAそのものの再現ではない。
- [PyCHAM](https://doi.org/10.5194/gmd-14-675-2021): moving-centre と full-moving の分布の広がり差。凝結と合流による分布圧縮が残ることを考慮。
- [Bin vs Lagrangian super-droplet](https://doi.org/10.5194/acp-21-4059-2021): 雲滴成長でスペクトル幅と数値拡散が変わる。R16は物理空間の流体モデルやスーパー水滴法を実装したものではない。
- [University of Warsaw Lagrangian Cloud Model](https://doi.org/10.5194/gmd-12-2587-2019): 半径二乗による凝結計算。R16局所参照はR15の同連続体式を独立ODE積分したもの。更新後の液相・氷相と蒸気・熱を同時に解くが、外部観測やLESとの一致は未検証。
