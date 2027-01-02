# R22-C 異なる世界座標への掌一点到達・荷重・帰還

固定R21の120/480 cornerおよび240 robustの終端15座標・15速度を完全継承し、公開原本/readback SHA一致を要求する。旧13正質量剛体・32kg・0.15kg掌・15自由度・1mm家具基準・1µm非貫通・1e-10m接触ギャップ・20N/3Nm補正制限・12N掌法線上限を維持。人体計測値ではない。

- 新しい**世界固定の接点** far(.855,.700,.415)m、near(.805,.700,.385)m。姿勢Rz(-.22)Rx(.20)、最低の1隅の位置を解析し、中心/手首位置と肩→手首の距離を逆算。肩のz拘束を保つため骨盤を横移動し、足支持点は動かさない。順動力学で横移動→傾斜→接近→予圧→保持2.4s→荷重解除→挙上→水平→骨盤帰還→停止。座標リセットなし、各点で全身力・角運動量、摩擦、非貫通、容量、他3隅ゼロ反力を検査。
- 脚・家具全体の連続外部幾何をR21の角度和Lipschitz上界で検査する。保持末尾0.5秒の姿勢±.02rad、世界固定点xz誤差≤1mmを追加独立判定。計画上の接点一致だけを実際の接触成立と数えない。
- 対照：x1.075mは固定肩・計画脚姿勢で腕長.428/.434m > .36mのためIK前拒否。z=.55mは腕単独到達可でも骨盤移動/足支持が必要、実経路で拒否される場合を保存。cap2N、誤った角を指定した負例も同じ身体で試験。全世界・歩き直した姿勢で物理的に到達不可能という主張ではない。
- 別体の静的held-out支持oracle：120N@材料x=.65m、支持点x=.15/.95m →45/75N、50/90N上限可、90/50N上限不可、片支持撤去不可。身体の掌は最大12Nで別物、120Nを手で支えたとの主張なし。
- R21のIPM fallbackを同じ制約・閾値で採用。連続内部力・衝撃時間、任意の接触変更、歩行/脚支持の自動選択、実人体、筋・指・全自己接触、W142実機同一身体・製品許可は未成立。

## CPU再現
```sh
cd parallel-r22/body
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python controls.py
python run.py 120 far
python run.py 240 far
python run.py 480 far
python run.py 120 near
python run.py 120 unreachable
python run.py 120 lateral-limit
python run.py 120 low-cap
python run.py 120 wrong-corner
python audit.py 120 far
python lateral_probe.py
python replay.py
python summary.py far
python plot.py
```
他ケース/分割も監査を実行。minified JSONは可逆で、受理点・全力/位置・失敗を保存。

## 固定結果
候補8、受理点10,404、監査176,792/176,792（受理区間のみ）、連続外部幾何区間20,830。各候補の収束：[('far', True), ('near', False)]。120陽性・誤角・低cap再実行SHA一致True。

候補 | 分割 | 全工程 | 保持 | 終端 | 厳格監査 | 受理点 | 掌反力N | 一点荷重点
---|---:|---|---|---|---|---:|---:|---:
far | 120 | True | True | True | True | 1200 | 8.002530206956875 | 120
far | 240 | True | True | True | True | 2400 | 8.002531401829916 | 240
far | 480 | True | True | True | True | 4800 | 8.002534801612732 | 480
near | 120 | True | True | True | True | 1200 | 8.002309137501681 | 120

一点反力の容量入力は人体組織の許容荷重ではない。固定点xz誤差1mm判定を保持。nearは120対照のみで精度収束未評価。実人体・実機ヒトリヴ0。
