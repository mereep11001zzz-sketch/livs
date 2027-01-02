# R23-C 掌から腕・胴・両足・固定天板脚への荷重伝達

R22 farの固定公開原本/readback SHAと完全な15自由度終端座標・速度を照合して継承する。13剛体32kg・0.15kgの掌・1mm外部家具基準・1µm非貫通・1e-10m接点ギャップ・3Nm/20N補正・12N掌法線上限を保持。人体計測値なし。

- 旧天板0.7mの原本は変更せず、合成の高卓0.715m・低卓0.685m、幅x .72–1.43m/z±.65m、板厚40mm、4脚の位置と長さを同寸法に接続させた別fixture。支持幅外対照はx .96–1.43m。旧椅子・床・足支持は同じ。
- 高卓固定点(.855,.715,.415)m、pitch−.18/roll+.24。低卓逆roll(-.27,-.20)では同じxzへの横移動が拒否され、別の近いz=.37mを対照。実順動力学で移動→接近→4N保持→8N保持→10N保持→解除→帰還→停止、各保持2.4秒。実法線指令誤差≤.15N、旧1mm世界点・±.02rad姿勢、終端15mm安全余裕を要求する。初回高卓120は旧終端高さへ戻る候補だったが、終端相中にプロセスexit137で終了、13相完了ログのみ残り、軌跡原本・厳格15mmは未確認。完了扱いしない。修正版は上向き腕運動で15mm以上を確保する。
- 指令30Nは同じ12Ncapで拒否。8N中にcap0に切り替える撤去負例は「卓面形状は維持するが支持能力を撤去した不成立条件」であり、テーブルの実際の落下/移動シミュレーションではない。支持幅外では接触反力が0なため保持拒否。失敗状態と受理接頭辞を保持。
- 独立load_auditは実行軌跡の各相7以上の時点と反力/速度ピークで各剛体Newton–Eulerを再計算。4本の鎖（旧脚/新脚/活動腕/反対腕）の遠位側直接合計と親子再帰、各剛体の局所合力・モーメント、胴の全鎖閉合を照合。関節の等反力・トルクを符号付きで保存し、筋・腱・関節容量ではなく拘束付きモデルの需要量と明記。掌の力増加と両足反力減少を実測数値で比較する。
- 固定天板へは掌反力の逆向きの力・同一点逆モーメントを作用。天板4脚の床反力の**増分静的**LP（法線非負、摩擦0.4）を別検査。天板自身の重量/剛性/破壊などは未計測・未実装。旧合成45/75Nや120N支持oracleを身体掌容量へ適用しない。
- 連続外部幾何は旧角度Lipschitz境界を新天板境界へ適用。厳密連続衝撃、任意姿勢・歩き直し、指、筋、全自己衝突、実人体/実機同一リヴ・製品許可なし。

## 再現CPU
```sh
cd parallel-r23/body
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python controls.py
python run.py 120 raised
python run.py 240 raised
python run.py 480 raised
python run.py 120 lower
python run.py 120 lower-near
python run.py 120 overload
python run.py 120 unsupported
python run.py 120 withdrawal
python audit.py 120 raised
python load_audit.py 120 raised
python replay.py
python summary.py raised
python plot.py
```
他分割・負例も同様の監査。元480もexit137で終了したため、保存済みshift/tilt 960点の原本R23-raised-480-interrupted-prefix.jsonからrun_resume.pyで連続再開。初期状態、前2相、各制約は同じ。祖先原本のハッシュ確認後に不要な履歴メモリを解放する以外は動力学を変えない。初回中断候補は run_initial.py と R23-INITIAL-120-INTERRUPTED.json、およびログを保持。完全な原本は未取得。minified JSONは可逆、最終480で途中複製を削除。

## 固定結果
候補8、受理点15,873、監査318,074/318,078（受理区間のみ）、荷重ledger38,676/38,676、連続外部幾何区間31,780。候補の収束：[('raised', True), ('lower-near', False)]。選定120陽性/対照再実行SHA一致True。

候補 | 分割 | 全工程 | 保持 | 終端 | 厳格監査 | 受理点 | 掌荷重4/8/10N
---|---:|---|---|---|---|---:|---
raised | 120 | True | True | True | True | 1680 | 4.002366/8.002366/10.002366
raised | 240 | True | True | True | True | 3360 | 4.002367/8.002367/10.002367
raised | 480 | True | True | True | True | 6720 | 4.002371/8.002371/10.002371
lower-near | 120 | True | True | True | True | 1680 | 4.002871/8.002871/10.002871

低卓別点は120対照のみで精度収束未評価。内部力は筋容量・人体実測ではない。
