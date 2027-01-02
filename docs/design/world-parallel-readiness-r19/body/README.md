# LIVS R19-C 手首独立自由度・有限掌接触

R18の厳格な終端13自由度状態を、各解像度で同じ保存点から読み込み、片側の掌に絶対角θ（相対手首角θ−肩角−肘角）を追加した。旧13座標・速度・32kg総質量・0.15kg掌質量・慣性テンソル・初期COMを保持する。掌は長70×厚40×幅50mmのR18仮定の箱であり、現実の人体計測値ではない。反対腕と手の形状はR18のまま、指なし。

## 計算方法
- 13正質量剛体、14自由度。掌回転に伴うCOM変位と慣性テンソル回転、ヤコビアン、重力・慣性・全身体への連成を計算。手首慣性の解析値0.000175 kg m²。手首の内部トルク補正写像は肩・肘に負、絶対掌角に正で作用し、独立回転を無質量の演出にしない。
- 両足と平面掌の各4隅で独立反力を求め、掌の各点ヤコビアンから一般化力とモーメントへ戻す。摩擦係数0.4、片側接触の非負反力、全体角運動量、内部並進力の和0、従来補正20N/3Nm条件。補正は仮定で、筋肉・腱の容量ではない。
- 陽性候補は上向き・下向き回転、水平復帰、机へ接近、8N目標押付、保持2.4秒、解除、終端停止。4隅の実際の終端ギャップ1e-10m以下、非貫通1µm、外部家具の衝突許容基準1mmは変更なし。姿勢を直接書き換えず速度を積分。連続外部幾何は回転掌の全頂点と保守的AABB、R07の脚Lipschitz境界を拡張して監査。接触時刻の内部連続力、傾いた掌の1点/2点接触・衝撃、指先、筋力、全自己接触はまだ未成立。
- 旧候補selectedは接触/非接触LPの最小補正を選択し、非線形再解法中のモード切替を許す。改善候補gentleはモード別に非線形反復・侵入検査、接近中荷重0・別相で8Nへ増加。各解像度のselectedで実行済み前3相の終端状態・履歴から連続継承し、再初期化しない。R18とselected旧失敗を維持。

## 再現
親のR18固定公開原本とreadback SHAが一致することを要求する。CPUのみ。
```sh
cd parallel-r19/body
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python controls.py
python run.py 120 selected
python run.py 240 selected
python run.py 480 selected
python run.py 120 tilted-negative
python run.py 120 overload-negative
python audit.py 120 selected
python run_v2.py 120 gentle
python audit.py 120 gentle
python replay.py
python summary.py selected
python summary.py gentle
python plot.py
```
240/480のgentle/監査も同様。試験不合格と実測未取得を保存する。単一CPU代表物理モデルであり、W142実機ボディ、同一リヴ、描画やゲーム、臨床等の成立・採用は0。

## 固定結果
候補8、受理点10,158、監査128,315/128,317（受理区間のみ、失敗を成功と数えない）、連続外部幾何区間20,662。旧selected収束False、gentle収束True。120旧陽性/傾斜負例の再実行SHA一致True、改善候補120再実行SHA一致True。

候補 | 分割 | 全工程 | 保持 | 終端 | 厳格監査 | 受理点 | 反力/掌N
---|---:|---|---|---|---|---:|---:
selected | 120 | True | True | True | True | 840 | 7.936923759297981
selected | 240 | False | False | False | False | 820 | 未成立
selected | 480 | False | False | False | False | 1640 | 未成立
gentle | 120 | True | True | True | True | 960 | 8.027714355956041
gentle | 240 | True | True | True | True | 1920 | 8.027703720381865
gentle | 480 | True | True | True | True | 3840 | 8.027702684584753

負例：−0.9rad指令は−0.43660057rad止まり（目標不合格、数値運動のみ完了）。500N指令は18点後に机衝突で拒否。実人体・実機ヒトリヴ0。

480途中保存：None
