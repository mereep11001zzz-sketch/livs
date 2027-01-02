# R20-C 傾斜掌の有限縁接触（仮想身体14自由度）

R19の固定公開原本・readback SHAを照合し、各分割の実行終端14座標と14速度をそのまま初期状態にした。R19の13正質量剛体、32kg、掌0.15kg、70×40×50mm箱、骨格・机形状・1mm家具基準、1µm非貫通・1e-10m接触ギャップ基準を変更していない。人体計測値ではない。

## 物理モデル
- 回転掌の下側4頂点の内、傾斜符号で幾何的に低い2隅だけを接触候補にする。各頂点反力は個別の作用位置・片側非負法線・摩擦係数0.4・角運動量・ニュートン・オイラー式に従う。上側の2隅を無荷重とし、全頂点の非貫通を検査する。接触の位置を固定値に書き換えず、非線形端点を反復して速度から積分。
- 傾斜接触中に絶対掌角ゼロを課さない。片軸回転で横2隅の速度が一致する縮約モデルのため、片角荷重が静力学的に不定となる。初回inclinedは一方に荷重が集中する許容解を返した。balancedは同じ物理条件・補正最小値+1e-8内で2隅法線反力等分を第2解として選択する。均等圧力が現実に唯一成立するという主張ではない。
- 初回の同時荷重解除・挙上では接触解除後に再接触し、実行不合格。unload候補は既に実行したbalanced前4相を完全継承して予圧解除・挙上を分離。各相の補正制限はR19と同じ20N/3Nm。event候補は接触を避ける補正と接触解の選択基準を分離する。両足支持のみの予測で掌が卓面を横切る場合は縁接触解を要求し、非貫通・接触反力が成立しなければ拒否する。接触時刻の分割収束基準0.05秒を保持し、240/480のtilt相のみ既存balanced実行履歴から継承する。負例は誤った上縁接触・500N過負荷。反対傾斜も対照として実行。
- 連続外部家具幾何はR19の全頂点Lipschitz計算を用いる。連続時間における力・衝撃の厳密解、独立3Dロールによる1点接触、指・手首2軸目、筋力、全自己接触、実測人体は未成立。

## 再現
```sh
cd parallel-r20/body
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python controls.py
python run.py 120 inclined
python run.py 120 wrong-edge
python run.py 120 overload
python run.py 120 opposite
python run_balanced.py 120 balanced
python run_unload.py 120 unload
python audit.py 120 unload
python summary.py unload
python replay.py
python run_event.py 120 event
python replay_event.py
```
240/480は同じ分割引数で。CPUのみ。W142実機の同一ヒトリヴ、フル身体、ゲーム操作、臨床・製品許可は0。

## 固定結果
候補13、受理点20,887（継承区間は候補ごとの集計）、監査276,527/276,527（受理区間のみ）、連続外部幾何区間42,044。各候補の収束：[('balanced', False), ('unload', False), ('event', True)]。旧120対照SHA一致True・event120一致True。

候補 | 分割 | 全工程 | 保持 | 終端 | 厳格監査 | 受理点 | 掌反力N | 2隅荷重点
---|---:|---|---|---|---|---:|---:|---:
balanced | 120 | False | True | False | False | 531 | 8.001083049873749 | 120
balanced | 240 | True | True | True | False | 1680 | 8.001001794951764 | 240
balanced | 480 | True | True | True | True | 3360 | 8.000980843700656 | 480
unload | 120 | True | True | True | False | 960 | 8.001083049873749 | 120
unload | 240 | True | True | True | False | 1920 | 8.001001794951764 | 240
unload | 480 | True | True | True | True | 3840 | 8.000980843700656 | 480
event | 120 | True | True | True | True | 960 | 8.00216933524258 | 120
event | 240 | True | True | True | True | 1920 | 8.002170893662601 | 240
event | 480 | True | True | True | True | 3840 | 8.002174030600765 | 480

誤上縁・500N過負荷を拒否。静的に非一意な圧力配分の一つを選択した結果であり、実人体・実機ヒトリヴ0。
