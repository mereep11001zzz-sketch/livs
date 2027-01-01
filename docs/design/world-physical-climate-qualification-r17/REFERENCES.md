# R17 参照・適用範囲
- [R16 固定版](https://github.com/mereep11001zzz-sketch/livs/tree/842488efe8abb32afbe432ba2688865c7630c1a5/docs/design/world-physical-climate-qualification-r16): 衝突制限の実ルーチン6反例、66柱、粒径群・同時蒸気交換。R17は衝突候補の数値積分と予算を変更、物理的な効率や校正値は変更しない。
- [Bott 1998](https://journals.ametsoc.org/view/journals/atsc/55/13/1520-0469_1998_055_2284_afmftn_2.0.co_2.xml): stochastic collection equation の数値積分と保存・解像度の問題。R17はBott法自体の実装ではない。
- [Bott 2000](https://journals.ametsoc.org/view/journals/atsc/57/2/1520-0469_2000_057_0284_afmftn_2.0.co_2.xml): 二次元粒子分布を含む保存された収集。粒子状態の複数属性が必要。
- [Morrison et al. 2019](https://doi.org/10.1175/JAS-D-18-0174.1): 収集式陽解法の負濃度・時間刻み・数値拡散の問題。R17の指数型残存率はBottの指数補間とは異なる独自候補。
- [UWLCM 2.1](https://doi.org/10.5194/gmd-17-759-2024): 衝突合流の時間刻みや粒子数による収束評価。R17の固定形状柱はLESやスーパー水滴モデルの再現ではない。
- [Assessment of Hydrometeor Collection Rates, Part II](https://journals.ametsoc.org/view/journals/apme/46/1/jam2442.1.xml): 自己収集の二重計数回避、モーメント。定数核の離散解析解 N_k=τ^(k−1)/(1+τ)^(k+1), τ=K N_0 t/2 に対し、ΣN=1/(1+τ), ΣkN=1, Σk²N=1+2τ を独立に評価。
