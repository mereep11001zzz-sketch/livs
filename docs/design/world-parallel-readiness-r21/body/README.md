# R21-C 3D独立掌ロール・一点接触・反力上限制約

固定R20各分割の終端14自由度情報・公開原本/readback SHAを照合して継承。片側掌のRz(pitch)Rx(roll)により15自由度へ拡張し、追加roll角・速度は0で開始する。総32kg、13正質量剛体、掌0.15kg・70×40×50mm箱の質量・慣性テンソル、初期形状、旧14次元の動力学ブロックを保持。実人体計測値ではない。

- 掌4下隅のうち既知の傾斜/ロール符号に対し幾何的最低の1隅だけを接触候補とする。全8頂点を非貫通検査。各物理接点のヤコビアン、法線非負、摩擦係数0.4、掌反力上限12N、内部並進力和0、全体運動量・角運動量、20N/3Nm仮想補正制限。roll軸正慣性と反力トルクを計算。
- 両足支持のみの予測が卓面を越える場合に接触解を要求し、他3隅の反力を0にする。座標の直接変更・補正クリップなし。接触端の実ギャップ≤1e-10m、非貫通1µm、連続家具幾何の1mm閾値を維持。姿勢最終0.5秒のpitchとroll誤差も独立に≤0.02rad。旧2点条件の10mm離隔をそのまま一点へ適用できないため、隣接頂点の正離隔4mmを別設計条件とする（旧R20合否不変更）。
- 接近・8N予圧・2.4秒保持・荷重解除・挙上・水平化・終端の8相。接触反力cap2N負例と誤角接触負例、反対roll符号、x方向+30mm移動対照。capは架空の設計制約で身体組織の許容力ではない。
- 共通支持の独立oracle：120Nをx=.70mに作用、垂直支持点0/1mで36/84N、cap50/90可・90/50不可、左.5mへ移動72/48N可、片側撤去不可。身体やW142の実測と混同しない。
- 連続家具幾何はR20のLipschitz境界を角度和で拡張。ロールから別接触角への自動遷移、連続衝撃、全身体3D関節/自己衝突、筋・指、実身体/実機同一リヴ、製品許可は未成立。

## 再現CPU
```sh
cd parallel-r21/body
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python controls.py
python run.py 120 corner
python run.py 240 corner
python run.py 480 corner
python run.py 120 low-cap
python run.py 120 wrong-corner
python run.py 120 opposite
python run.py 120 shifted
python audit.py 120 corner
python replay.py
python summary.py corner
python plot.py
```
240初回は接触第2非線形反復でHiGHS status4、同一状態でIPMに再解法すると実ギャップ0・横ずれ約1.2e-15m・法線0.006072N。元不合格保持。python run_robust.py 240 robust は元の解が数値エラーの場合のみ同一制約でIPMへ切り替える。selected比較は正常な元120/480とfallback240を用いる（その時点で元の解法に成功した区間は同一政策）。
同じ監査を各ケース/分割で実行。原本は可逆minified JSONで保存、最終480では途中チェックポイントの複製を削除する。

## 固定結果
候補8、受理点9,591、監査145,592/145,592（受理区間のみ）、連続外部幾何区間19,182。各候補の収束：[('corner', False), ('selected', True)]。120陽性・誤角・低cap再実行SHA一致True。

候補 | 分割 | 全工程 | 保持 | 終端 | 厳格監査 | 受理点 | 掌反力N | 一点荷重点
---|---:|---|---|---|---|---:|---:|---:
corner | 120 | True | True | True | True | 960 | 8.002397743818184 | 120
corner | 240 | False | False | False | False | 449 | 未成立 | 0
corner | 480 | True | True | True | True | 3840 | 8.00240292225873 | 480
corner | 120 | True | True | True | True | 960 | 8.002397743818184 | 120
robust | 240 | True | True | True | True | 1920 | 8.002399511881448 | 240
corner | 480 | True | True | True | True | 3840 | 8.00240292225873 | 480

一点反力の容量入力は人体組織の許容荷重ではない。実人体・実機ヒトリヴ0。
