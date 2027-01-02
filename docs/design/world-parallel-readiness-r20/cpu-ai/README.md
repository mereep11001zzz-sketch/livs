# R20 E1 — CPU自律行動・協働使用／独立使用

## 今回の位置
R19の「明示された排他スロット単位の権限」を維持し、共有作業に別の協働ポリシーを追加した。物体全体を一律一人用とはしない。日常の家具運搬・通路交差を対象に、旧世代の権限・行動履歴・物理変位を次の使用者へ流用しない。

- R19までの325件をR20の別ABIで再実行。新規協働契約78件、計403/403合格。CPUのみ。静的/共有ライブラリ独立再構築のバイト列と9個のJSON結果が完全一致。
- 作業者ごとの招待、同意、grant/lease、現在世界時刻、同じ物体・同じスロット・同じセッションへの明示的紐付けが必要。参加人数は登録した容量・最小人数を使う。
- 物体の初期物理姿勢と基準IDは共同で同じ値。全参加者の同意・開始が成立する前に駆動しない。途中参加はこの試験の対象外。拒否・撤回・先行解除はセッションを中止。期限は半開区間。
- 実物理の接触と駆動の両方がある各参加者の新規実行だけを数える。個別の貢献証跡IDを積み、最小人数分が成立して、物体の現在変位が共有初期位置から100mm以上の場合のみ共同成果を1件確定。貢献2件を成果2件にしない。
- 全参加者解除後、新セッションは異なるgrant/leaseと新しい初期位置・基準IDが要る。旧権限・旧基準ID・旧貢献証跡・旧成果証跡は流用不可。旧解除の完全同一リプレイは保存状態無変更、現在の新セッションを解除しない。
- 容量で定義した別スロットは明示的に独立使用可能。排他と協働の二重登録はネイティブ側の単一ポリシー選択で防ぎ、二つの独立コーディネータを直接無制限に呼べる製品APIとしては認定しない。
- 観測は各リヴへの現実に得られた手掛かりだけを渡す。不可視ならbusy/emptyのどちらでも同じ[0,0]で、相手の計画・権限・同意状態を漏らさない。コーディネータの詳細statusはネイティブ実証監査専用。
- 世界時計は1物理tickにつき24q、q=1/185世界秒。権限・相談・同意は時計を勝手に進めない。

## 原本と再現
`live_route_r20.h/.cpp`、`shared_slot.cpp`、`shared_coop.cpp`、`rebuild.sh`、`verify_*.py`、`*TESTS.json`、`TEST-RESULTS.json`、`rebuild.log` が再現原本。R19原本は変更なし。

```sh
./rebuild.sh /tmp/livs-r20-rebuild
python verify_coop.py --lib /tmp/livs-r20-rebuild/liblivs_route_r20.so --out /tmp/livs-r20-rebuild
# 同じ引数で verify_frontier_r20.py / verify_temporal_r20.py /
# verify_task_r20.py / verify_scheduler.py / verify_clock.py /
# verify_occurrence.py / verify_binding.py / verify_slot.py
```

全403合格は限定された契約・CPU実行経路の合格であり、全リヴの自律性や全32章完成、人体の実際の両手把持、協働意図の自然言語交渉、ネットワーク競合、世界人口に対する性能、Windows実機性能ではない。協働実行の物理証拠はDのホストが実物理から生成することが前提で、任意に偽造されたフラグを受け取る外部APIではない。セーブのチェックサムは破損検出であって暗号署名・セキュリティ境界ではない。

## ネイティブ実証の独立監査（D canonical 8条件）
- 協働：Aya/Renとも実接触・実駆動127tick、個人の貢献証跡200041/200042、共同の成果200050だけをt240に確定。実物体移動1154.135mm。片方だけの貢献後の確定拒否と、同一成果再送時の状態保存は独立リプレイ一致。
- 1人だけ駆動する対照：実際に物体は移動していても、127/0の貢献、個人証跡1件だけ、共同成果0件。同意不足対照は駆動指令を両者とも遮断、貢献0/0、移動0mm、共同成果0件。
- 排他所有の引き継ぎ：旧Aya使用からRenの新grantへ、実物理新規駆動まで旧物体の変位は借用しない。Renの新証跡200031はt661、接触130tick・実変位1041.301mm。旧証跡の流用・旧解除・古いgrantを拒否。同じ物理前半521tick・新駆動0の対照では新証跡0。協働の第2セッションは今回の実ネイティブ未実施（78件内の合成契約では検証）。
- 通路交差：初版固定800mmの側方見通し・掃引はt114に床境界に阻まれ停止、元軌跡ではRen z1546.164mm、未到着。初版の独立監査1077/1077は完全一致。改訂式を旧軌跡に当てた247差分も残し、異なる版を同じ結果として扱わない。
- 改訂版は残り必要離隔から50〜800mmの見通し・掃引距離を再計算。実際の局所視線と床・扉・家具・物体の保守的3球掃引、相手予測距離で正負方向を判断（固定+Z命令ではない。ただし両方可能時は決定論的に+Zを優先）。t67に+Zが選択、両者が互いの初期方向の反対側まで到達。最小実距離680.161mm、リヴ同士の接触0。無制御対照は最小300.000mm・301tick接触・両者未到着。現在のルールから独立にPython/NumPyで見通し・掃引・指令を1077/1077再現した。
- 視線中心線の可視性と保守的な周辺掃引は同じではない。掃引全体の視覚的観測や未知世界の一般ルート探索・自然な社会的学習まで成立とはしない。合格範囲は固定された局所環境の実測選択と衝突回避だけ。
- 8条件のネイティブ照合、本体のC ABI状態・物理証跡・世界時刻・ローカル候補・旧版対照の合計29751/29751、さらに独立条件比較36/36。7条件は初回・正本のtrace、slot/coop、physics19が完全同一。初版固定掃引の追加1077件は別枠。改訂式を意図的に適用した負例247差分は正本合格数に含めない。

### 実証の再照合
R20の同階層 `../contract` がD原本。CPU再構築時は `--lib /tmp/livs-r20-rebuild/liblivs_route_r20.so` を加える。正本8条件を以下で検査する。

```sh
for id in A-coop A-coop-one A-coop-no-consent B-other; do
 python audit_coop.py --directory "../contract/evidence/${id}20" --command "../contract/input/${id}-r20.txt" --out "/tmp/${id}.json"
done
for id in A-handoff A-handoff-nodrive A-auto-cross A-cross-control; do
 python audit_exclusive.py --directory "../contract/evidence/${id}20" --command "../contract/input/${id}-r20.txt" --manifest ../contract/input/A-alt78-fixture.tsv --out "/tmp/${id}.json"
done
python audit_cross.py --directory ../contract/evidence/A-auto-cross20 --manifest ../contract/input/A-alt78-fixture.tsv --out /tmp/cross-final.json
python audit_cross.py --directory ../contract/evidence/initial-A-auto-cross --manifest ../contract/input/A-alt78-fixture.tsv --fixed-horizon --out /tmp/cross-initial.json
python compare_native.py
```

除外：実証で渡す物理フラグに対する不正な外部注入防止、実ワールド同期の分散合意、個別の全身体動作、全人物の長期自然学習。今後は同じ物体への協働再利用の実機化、実接触部位・荷重分担、参加者別同意/観測の拡張、スケジューラの合成を継続する。
