# R15 物理参照と適用範囲

- [WRF v4.5.2 P3, 固定コミット a8eb846](https://github.com/wrf-model/WRF/blob/a8eb846859cb39d0acfd1d3297ea9992ce66424a/phys/module_mp_p3.F#L2531-L2539): 粘性係数、分子拡散係数、熱伝導率の式を原文から抽出、倍精度Fortranで実行。P3全体の再現ではない。取得原本・ライセンス・SHA256・実行入力出力を保存。
- [Crosbie et al. 2018, AMT 11, 5025–5048, Appendix A](https://doi.org/10.5194/amt-11-5025-2018): 球形粒子の拡散・熱抵抗と粒径二乗の変化。解析式との一致を検証。輸送係数の異なる近似も比較するが、一方を観測真値とは扱わない。
- [Pruppacher and Rasmussen 1979, wind tunnel water drops](https://journals.ametsoc.org/view/journals/atsc/36/7/1520-0469_1979_036_1255_awtiot_2_0_co_2.xml): 通風係数の実験近似。液滴用、氷への適用は比較用の代理。
- [Field et al. 2008, JAS 65, 376–391](https://doi.org/10.1175/2007JAS2391.1), [NASA ACEPWG summary](https://airbornescience.nasa.gov/acepwg/content/Determination_of_the_Combined_Ventilation_Factor_and_Capacitance_for_Ice_Crystal_Aggregates): 熱帯アンビル氷粒の航空機測定から推定された C/D × f の平均1.3、感度試験68%範囲0.6–1.9、X=14.9±1.7。観測原データの取得・原データによる独立検証ではない。論文の集約結果と比較。Hall-Pruppacherの係数はこの論文の比較から採用、C/D=.26は下記の理論範囲から選んだ値で、降水参照に合わせた値ではない。
- [Westbrook et al. 2008, JAS 65](https://doi.org/10.1175/2007JAS2315.1): 非球形氷粒の静止拡散容量、凝集雪に関する定量的研究。複雑凝集体の代理容量であり、個々の形状を同定していない。
- [Westbrook and Heymsfield 2011](https://doi.org/10.1175/JAS-D-11-017.1): 過冷却雲内の氷成長実験に対する既存モデル比較。温度・形状依存の誤差を考慮し、今回の球形／凝集近似だけでは実測合格としない。
- [Sublimation spectral analytic treatment, ACP 2009](https://doi.org/10.5194/acp-9-7481-2009): 蒸発時の質量・個数の非一意性を指摘。R15の固定リザーバー区分平均反例は独自作成の数学診断であり、論文の実験再現ではない。
- [R14 固定版](https://github.com/mereep11001zzz-sketch/livs/tree/1fb35f8dbe35459efdd7baecffb557a2e4ce6c5c/docs/design/world-physical-climate-qualification-r14): 元の降雪柱、保存台帳、地表基準、形状テーブル。WRF WSM6との差はモデル間比較。実気象観測の地表降水量ではない。

## 未検証
氷晶面付着係数、ケルビン効果・溶質・核生成、粒子表面温度と融解粒子の水膜、粒径・形状・着氷状態に応じた氷固有の熱/物質通風の分離、実測粒子の時系列。
