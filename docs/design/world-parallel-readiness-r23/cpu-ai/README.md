# R23 E1 — CPU可変物体・閉境界LOS・手から地面までの支持権限

## 今回の差分
R22で実測された手の接触と、同意済み共同支持をつないだ。R23は固定120Nモデルの条件を外し、物体長/幅/重心/重量と個別上限を入力から選択し、身体が実際に地面へ荷重を伝達できたかを支持条件に追加する。

- R22の汎用選択（材料点・重量・重心・個別上限・各人の観測経路0クリア/1障害/2未知とコスト）は変更せず、物体寸法と重心を入力から取る。材料点0〜1000mmの固定条件を置かない。支持反力は厳密有理数で各個人上限を満たす正反力、最小既知経路コストから選択。
- Dの閉境界LOSは整数mmと有理数比較。角への接触・辺への接線は厳密に遮蔽、±1mmの近接対照を明示。実位置のmm丸めが必要なら障害を1mm保守的に拡大し、視距離を1199mmに縮小。既知セルだけの経路。物体長/半幅で床上障害・目標立ち位置が変わる。
- 新規同期セッション設定：実物体の重量mN・許容差mN・必要連続tick数を明示、参加者招待後/実開始前に固定。R23実試験は許容100mN、必要30tick。従来の120N APIは未設定の互換試験のみ、実設定済みセッションの新モードを旧APIで迂回できない。
- 1実物理tickの接触、各人の実手反力、ベンチ支持、幾何/平衡、姿勢安定に加えて、両者のgrounded/transfer証拠を追記。0=偽、1=確認、2=不明。不明は棄却して隠さず記録し、連続性を切る。身体が鉛直荷重を床に正しく渡せず、補助ぶつかり止め（bumper）が支えた力はリヴの成果に混ぜない。
- 独立した実測身体モデルの腿脚反力・身体重量・手下向き反力・姿勢/速度・モーメントを監査。実手反力だけが一致しても身体が不成立なら同期資格0。R22の現在tick接触証跡、個別同意と権限、過去累積/epoch別証跡・旧grant/lease拒否、共同成果1件を維持。
- R22まで1544＋新規可変荷重/接地/伝達82＝1626/1626 CPU C ABI契約合格。独立LOSオラクル試験1037/1037を別枠で追加。合計2663限定試験。LOSは整数外積による線分交差・端点包含とPython Fractionの独立slabの双方で検査。1024乱数、角・辺±1mm、逆順、静止接点、丸めpad、従来小数floatの5偽陰性再現。全13試験JSONと静的/共有ライブラリの独立再構築が完全一致。
- 時計は1物理tick60Hz、世界+24q、権限・計算・描画・同意や拒否は勝手に時間を進めない。

## 原本・再現
`grasp_policy.cpp`、`shared_sync.cpp`、`live_route_r23.h/.cpp`、`shared_slot.cpp`、`shared_coop.cpp`、全`verify_*.py`、`plan_oracle.py`、`rebuild.sh`、`rebuild.log`。CPUのみ、各実証計画・物理の原本はD/E3を参照する。

```sh
./rebuild.sh /tmp/livs-r23-rebuild
python verify_grounded.py --lib /tmp/livs-r23-rebuild/liblivs_route_r23.so --out /tmp/livs-r23-rebuild
python verify_los.py --out /tmp/livs-r23-rebuild
# verify_frontier_r23.py / verify_temporal_r23.py / verify_task_r23.py /
# verify_scheduler.py / verify_clock.py / verify_occurrence.py /
# verify_binding.py / verify_slot.py / verify_coop.py / verify_sync.py / verify_grasp.py も同引数
```

これは縮約身体・物体の候補と実測に基づく契約検証。人体の骨格・関節・五指・実筋肉・足底接触や複雑な姿勢バランスの完成ではない。現物のBMI/筋力をこの合成値から推定しない。Dの信頼済み実計算がgrounded/transfer証拠を出す前提。外部から任意の偽フラグ注入を防ぐ認証境界、分散同期、全世界規模の自律・描画は未実証。

## D正本11条件・独立監査
- 校正：物体1.0m・120N・重心650mm、支持150/950mm →45/75N。別試験物体1.4m・幅0.2m・140N・重心850mm、支持候補200/1200mm、各上限60/100N →49/91N（実測一致）。身体質量55/70kg、脚追加上限80/120N。
- 同幾何の開放・可視障害対照では、終点は空いているが直線掃引は障害に当たる。既知セル経路を選択して迂回。両者t360実手支持開始、t480に物体高さ>.90m、t1020の平衡49/91N、連続448/累積454同期資格、共同成果230050。
- 同じ物体・経路・手上限/手接触・最終手反力49/91N（梁のベンチ反力0）で、Ayaの脚追加上限を20Nだけにした対照。正常Aya脚反力588.55N（体重539.55N+手49N）、Ren777.70N（686.70+91）、bumper0。弱脚Aya脚559.55Nに留まり、残り29Nをbumperが支持。最大下沈み105.197mm、bumperピーク194.008N。右リヴ自体の実支持は成立していても、共同のbody-ready条件は不成立。物体は一時的に持ち上がり最終手反力が一致するが、同期資格0/成果0。
- 物体幅増加による到達不能、片方同意不足、力上限不足、誤権限、角遮蔽で既知経路なしの対照は支持力/成果なし。現物と実手が接触しない場合に予定位置だけから権限を得ない。
- 片方撤回ではt1020までの累積454同期資格を保持しつつ連続0/共同成果0。第2セッションは旧共同成果230050・旧接触証跡を引き継がず、実現在接触/新権限と新基準を取得。新セッションの新規240資格、成果230060。
- 正本のネイティブLOS176入力（角/接線、鏡像、反転、±1mm）を独立整数外積/包含/逆順とFractionで704/704合格。旧小数float実装を同じ入力で再現すると16差分（閉境界接点を誤って透過）。現行はすべて厳密遮蔽。実Dの知覚格子74,074セルの内容も独立再現。
- 実身体の鉛直荷重の衝撃量およびピッチ角運動量を、実際の前後速度と手・脚・bumper平均力から独立照合。最大鉛直残差1.299e−14 N·s、ピッチ残差7.495e−16 N·m·s、物体鉛直残差2.887e−15 N·s。実足最大移動16.667mm/tick、肩相対手最大移動7.500mm/tick。これは縮約E3モデルの内部整合性で、人体の現物妥当性測定ではない。
- 正本11条件+LOS独立監査363,177件、初版/正本・対照・保存経路109件、7分割保存点そのものの独立監査138,211件、合計501,497件全件合格。重複範囲のチェックを実験数とは混同しない。分割連結trace、最終物理/同期/接触権限/state/SHAは正本と完全一致。
- 初版は身体 readiness が成立しない場合でも診断文字列が `stable_actual_support` と読める問題があった（弱脚対照436行、一般正常の安定化途上31行等）。資格台帳と物理原本は最初から正しい（弱脚0）。正本診断文字列は両者のgrounded/transferに一致する場合だけ `stable_actual_grounded_support` とし、config欄を明記。初版11条件の物理/sync/graspは正本とバイト一致、trace内容は診断文字列/config以外一致。初版の独立監査352,552件と誤表示集計を保存。追加されたconfig欄を初回監査が見落とした監査側差分も別記し、正本を変えず監査を修正。
- グラフ `R23-body-load-and-los.png` は正本の実足経路、角閉境界の±1mm模式図、正常/弱脚の手反力・体重超過脚反力・bumper力・沈み量・連続資格。ベンチ/bumper力をリヴの力に混ぜない。

### 実ネイティブ再照合
```sh
for id in calibration general-open general-blocked grazing-hidden weak-body wide-reach insufficient-cap wrong-authority no-consent new-session withdraw; do
 c="$id"; case "$c" in general-*|grazing-hidden|weak-body|wide-reach) c=main;; esac
 python audit_native.py --directory "../contract/evidence/${id}23" --command "../contract/input/${c}-r23.txt" --out "/tmp/${id}.json"
done
python audit_los.py --input ../contract/input/closed-los-r23.txt --native ../contract/evidence/closed-los.jsonl --out /tmp/los.json
python compare_native.py
```

残課題：候補段階の身体荷重/平衡能力は観測済み身体パラメータからの一般的予測へ発展可能だが、この回は弱脚を実物理で失敗させる対照を維持し、合計手上限だけから能力を断定しない。動的な姿勢・脚踏み替え・実筋力・両手・足底接地・把持による身体反力の現物基準が必要。
