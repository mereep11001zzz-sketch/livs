# LIVS W142 共通実行 D・R23（閉境界視界・縮約身体荷重、CPU限定実証）

R22の実経路/手プロキシ/同期支持を保持し、視線の接線境界を修正した別native mode、物体の寸法/幅/COM/荷重と、身体側の有限の縦荷重・ピッチ反作用を同一状態へ追加した。実人体・掌/筋骨格・任意3D物体ではなく縮約プロキシ。一般的な人体の支持・歩行・握力・健康/安全・運搬の成立を証明しない。既存R22の失敗原本/回帰を上書きしない。

## 1. 閉境界視界修正

R22の独立監査で実際に生じた接線1セル（左actor(-500,-800)mm から(550,-450)mm、rect(-300,-650,-50,-550)mm、角(-50,-650)mmに厳密に接する）で、旧浮動小数slabがclearと誤分類した。旧の実結果を保持し、新R23ではmm整数・有理数区間の閉辺判定を行う。分母正、比較は128bit積（交差範囲に等号を含む）。入力数値の丸めで隠れたセルをclearにしないよう、実足のmm丸め誤差が1e−6mmを超える場合はrect1mm膨張・観測範囲1199mmへ狭める。mm整数入力の閉境界はそのまま1200mm範囲。既知clear以外を経路へ入れない。

- native `--r23-los` 176ケース（±1mm、閉角、axis、反転、鏡映、逆向き、端点）を独立Python Fractionで完全照合。旧実問題角は明示hit=true、−1mm clear/＋1mm hit。
- E2別実装1195/1195、実格子101,010セル/502経路点の幾何照合不一致0。旧R22の同一座標を新R23 actual観測でもunknownへ分類。実grazing-hiddenケースはno route/defer・足移動0・支持0。
- 現行規則は定義したmm平面矩形と有限観測範囲の限定規則。全面3D視界や一般の浮動点境界の完全性とはしない。
- `R23-POLICY-PREFLIGHT.sha256` の元ソースを fixture 入力生成前に固定、`R23-PLANNER-FROZEN.txt` の汎用plannerブロックは最終版でもバイト同一。初回表示の `stable_actual_support` が身体ready未成立にも出る残課題を、最終ではgrounded/transferを含むラベルへ修正し、configをtraceに追加。判定・実物理・一般plannerを変更していない。初回実ソース・バイナリ・結果も保持。これは別fixture入力/尺度検証であって、開発者が入力値を知らない盲検ではない。

## 2. 物体寸法と身体反力の連成

E3新縮約ソルバー（60Hz、32substep）。長さL、半幅H、COM材料座標、荷重W（物体質量W/g）、二人の身体質量、脚余力上限、脚ばね剛性を外部fixture入力。手上向き反力は同じ瞬間に身体手位置への下向き力として作用し、有限質量/脚ばね・減衰/脚上限/下方bumper/有限ピッチ慣性で縦反力・姿勢を積分。肩高さ1.05m+実身体変位、肩z=実足z+1.05sin(実ピッチ)。身体の動きで手も連続変位する。手は相対到達半径.60m/相対速度.45m/s、足最大1m/s、手上昇最大.10m/s。手/物体/障害物接触はE3実測、実人体の接触とは区別。

既知clearの保守拡張セルのみ4近傍BFS（mm格子x[-1500,3000]、z[-2000,-200]、50mm、壁と梁の実半幅+186mm拡張）。目標stanceは実梁半幅から決める `z=−ceil((halfwidth_mm+310)/50)*50`、材料点に最も近い50mmの足位置へ移動。一般E1に実観測経路status/cost、材料COM/点、荷重W、各人capを渡して支点組合せを選ぶ。幅/長さ/配置の入力から実経路・実手の近接を導き、未観測/不成立のものを補完しない。

同期支持の成果判定は30実物理tick連続。R22のfresh precontact receipt、同意、grant/session/lease、実contact率1、手反力>0・cap内、ベンチ反力厳密0、合計Wとの誤差<.1N、モーメント誤差<.1Nm、梁高さ(.90,1.05)m、|theta|<.02rad、|vz|<.001m/s、|omega|<.005rad/sに、実身体ready・脚地面反力/実下向き手荷重/縦・角速度を追加。E3 body-readyは両者q>−.06m、|body vy|<.001、leg>0、bumper<.01N、leg−mg−hand_down誤差<.1N、|pitch|<.12rad、|pitchrate|<.005、復元トルク+手モーメント誤差<.1Nm。nativeは更にbumper厳密0と実手下向き力=実梁支持力を確認し、現在の両身体readyを含めたground/transferフラグを渡す。身体ごとの実反力はそれぞれ保存。未知/非成立は同期貢献0、既存の過去成果は歴史として別に扱う。dynamic荷重・tolerance100mN・required30はsession毎immutable configure、旧固定120N sampleバイパスを使わない。

## 3. 実結果（11条件）

- calibration23: L1m、H.04m、COM.65m、W120N、材料点.15/.95m、hand cap50/90N。実支持45/75N、梁z=.943625m、身体leg584.55/761.70N、身体変位−.00375/−.004167m、bumper0、ready1、459連続、成果230050。
- general-open23: L1.4m、H.10m、COM.85m、W140N、材料点.2/1.2m、cap60/100N、身体55/70kg、余力80/120N、脚k12k/18kN/m。足21/21セルを実移動、手実接触、梁z=.94237m、実支持49/91N、脚地面588.55/777.70N（mg+各手荷重）、身体変位−.004083/−.005056m、pitch実復元と手モーメント±22.05/40.95Nm。bumper0、ready1、448連続、2新貢献230041/230042、共有230050。初lift tick480。
- general-blocked23: 同じ開始/目標/寸法/荷重と身体、rect x[-.28,-.10]m,z[-.78,-.71]m。直接body掃引は障害物に当たるが終点clear。観測したA経路はopenの+x先行から+z先行（z−.50）へ変化、実体足位置経路完了・body block0・手実接触。同じ49/91N、脚地面荷重、共有230050。
- grazing-hidden23: 旧接線座標を含む遮蔽rect。unknown修正がactual格子へ反映、defer、足移動0・力入力0、梁ベンチ42/78N、成果0。手の局所移動は実数値proxyに許されており、全姿勢凍結ではない。
- weak-body23: generalと同じ梁と実hand cap、左脚余力だけ20Nへ。**梁は実際に49/91Nで持ち上がるが左身体q−.100829m、leg559.55N、bumper29N、ready0**。人体側に実負荷問題があり、連続0・同期成果0。力合計と梁高さだけの誤った合格を拒否。
- wide-reach23: 半幅.16m、目標足z−.50m。実足経路完了でも到達制約で実hand contact0、支持力0、ベンチ55/85N、body-readyは無荷重で1。成果0。足の位置成功と実hand接触を混同しない。
- insufficient-cap23: 右hand cap80Nでは必要91Nを満たせず、E1がdefer・力入力0・成果0。
- no-consent23: 実足/手が位置到達しcontact1/1でも、Ren未同意なので力入力0・成果0。
- withdraw23: 正常保持後Aya最初の貢献のみ、入力撤去で実手接触0、左実手荷重0/残存右99.17N、ベンチ40.83N、梁傾斜/動的。旧貢献履歴保持、現在連続0、共有0。
- new-session23: 旧general-open最初1020tick完全一致、旧session23001の成果保持、両者release、新session23002とその時点の実物体baseline23012。旧contact receiptと早すぎる貢献を拒否。新しい240実物理tick、独立貢献230051/230052、共有230060。物体/身体状態をリセットしない。
- wrong-authority23: world権限拒否、足移動0、実支持0。手の局所退避動作の完全停止を主張しない。

独立の身体縦・ピッチ運動量/梁縦運動量収支を全実tickで検査。E1別計算の最大身体縦impulse残差1.3e−14N·s未満、身体ピッチ・梁も独立一致。E3 root command-only replayは11ケース10,625tick、95restore cuts・61,652suffix ticks、192,387/192,387 exact state64、作用反作用・ground capacity・fresh receipt・LOSなど。E1 canonical+LOS+matched+7保存prefix計501,497合格。旧R23初回ラベル誤判定は保存、実権限成果は変えていない。E2独立LOS/実観測/path auditは別証拠としてSHA固定。

## 4. 時計、保存、診断

1物理tick=24q（標準世界日24h=現実185分、1q=1/185世界秒）。同一物体/足・手プロキシ・体荷重・同期権限/receipt時計。管理/同意/描画は進めない。7保存/再開（選定直後、代替途中、実接触前力、loaded grounded、weak loaded、旧→新session、withdraw）で物理/sync/grasp bin、状態、計画原本、trace連結、最終PPM一致。診断図は実梁の長さ/幅、実手/足/肩と反力矢印、計測値を表示。人体モデル/衝突メッシュを描いたものではない。RGB/ID/図形レイヤ深度を参照描画と厳密照合。フレーム/overlay変更で状態・権限・時間同一。CPU簡易描画であり製品FPS/Windows未検証。

Native CLI:
```
build/livs_w142_r23 --r23 FIXTURE COMMANDS STATE|- OUT VALIDATE CADENCE OVERLAY
build/livs_w142_r23 --r23-los INPUT OUT
```
実行 `bash build23.sh` / `bash run23.sh` / `bash prior_r22_regression.sh` / `bash replay.sh`。旧--r22以前を保持。新361/361。試験用明示入力はハーネス、一般プレイヤーが他者の同意/権限を発行できることを意味しない。一般3D物理/実人体の支持・筋肉/手指/握力/反射、全世界の自律探索/視界、製品Windows・FPS、正式採用は未検証。

### 最終の独立再実行

旧3198件の17結果JSONはR22固定原本とすべてバイト一致。新361件を合わせ3559/3559合格。別の新規ディレクトリからネイティブを独立再コンパイル、全旧回帰・R23実行・397決定的証拠SHA照合まで、`bash replay.sh`の一回の完全再実行で終了コード0、397/397一致。E1とE3アーカイブも独立再コンパイルでバイト一致。旧不成立/初回表示原本は保全。
