# F10 有限資源・予定・予約・倉庫・供給
## 責務と体験
存在する現物・施設・設備・時間枠・担当リヴ・供給に基づく体験。予約は期間限定の確保であり成功ではない。詳細操作、自律、委任でも同じ正本。F10は割当・予約・在庫所在帳・注文残・供給配分。F04物理、F05身体と必要量・医師技量、F06自然供給源、F09金銭・権利、F02時刻/確定、F03位置と接続。F07の観測と在庫事実は別。
## レコード候補
| レコード | 内容 |
|---|---|
| ResourcePoolRule | 対象・kind・capacity/unit・有効区間、根拠、占有専用/共有、適合規則、予定容量と現時容量。 |
| AllocationLine | 予約・claim index・pool・半開区間、確保/使用/解放量、状態・期限・確定receipt。 |
| ScheduleCommitment | actor、予約、活動/場所、開始終了・移動バッファ、予定/進行/完了/解除/欠席、委任。 |
| StockAllocation | W101 Inventoryの参照、lot/serial、予約、数量、単位、状態、品質と期限。 |
| StockMovementReceipt | 一意command/effect、receive/issue/relocate/consume/return/transform/loss、出入在庫/原因、実数量/単位、lot/serial。 |
| FulfillmentProgress | 注文/予約、目標・確定累積・残・単位、状態、前回受領、完了基準・再試行方針。 |
| SupplyPortCapacity | F04設備/F03接続、供給種、区間・容量率と単位、緩衝在庫、状態と原因。 |
| SupplyIntervalReceipt | 供給元/先、区間、要求/配分/受領/損失/戻り、同単位、確定根拠。 |
| ResourceIncident | 影響先/期間・容量版・原因・予約再配分/一部完了/取消/復旧、通知参照。 |
全て既存LiveRef/時点/確定イベント/版を参照。W101の既存型を改変しない。Quantityは非負有限、量子・単位は製品前固定、個数/席/人は整数。量と率、kg/L、kWh/Jの無根拠混用禁止。F04物理実体やF09通貨残高を複製しない。
## 実行遷移と不変条件
候補→全必須claimを一括確保（held、必要ならF09資金hold）→prepared/dispatched/arrived→executing→committed/interrupted/failed/cancelled。期限満了は未消費引当を解放。実行時に天候・人員・身体・権限・物資・設備も再確認。既確定分は消さず残だけ新attemptで再処理。F02 world/branch/command/effect indexと権威版・commit seqで重複確定を禁止。
半開区間[start,end)、start<end。重複割当の総和は容量内。予定容量低下時には影響と再配分・縮退を明示、架空成功禁止。仕事/学校/病院/交通は同じactor poolを使う。睡眠、移動時間、休業も条件。優先はゲーム世界の制度、同着は権威受理順と安定タイブレーク。
0≤reserved≤on_hand、free=on_hand-reserved。ただし品質不適合/期限切れの可用量は除く。個体のserial所在は唯一、バルクはlot単位の数量。引当の合計と残が一致。new=old+received-issued-actual_loss。配送中は実在の所在で一度だけ計上、W101 Transfer（地域権威移管）とは別、所有と支払はF09。変換はF04の入力出力収支。
供給量≤時変rateの積算+明示buffer、requested≥allocated≥delivered。配分量と損失/戻りの収支、供給停止時は実行不能または縮退。通信帯域と水量/電力量を別管理。復旧後に過去の欠落供給を架空補完しない。進捗0≤committed≤target、remaining=target−committed、取消済みでも既消費分を残す。金銭返金はF09の逆取引。
## 既存原本と例
WORLD101 schema a87c3b55caf084c3c4673dfc04279b43cf854605：Claim（actor,room,equipment,seat,storage,stock,service、開始終了・quantity/unit/compatibility）、Reservation（held/prepared/dispatched/arrived/executing/committed/cancelled/failed/interrupted）、Inventory（location,item_design,lot,serials,on_hand,reserved,stored/transit/received）、LedgerPosting、Transfer。W131の41予定×6条件、71占有区間、正常38/41/電気停止34/断水32/両道遮断28/在庫37/資金38、椅子不足は設計fixtureの証拠に限定。製品スタッフ、実身体、容量の実証にはならない。
店の最後の一品、医療のスタッフ・部屋、電気と水、交通の座席と実到着、食材の量と身体摂取、災害後の補給。架空装備は物品IDと有限の保管/入出庫のみ。武器機能等は対象にしない。
