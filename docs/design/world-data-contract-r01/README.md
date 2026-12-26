# WORLD101-D | 共通データ契約 R01（設計候補、実装前）
基準：W100固定 72b30f8fbf833685b3a2dd630f00b53fa539b0ac、W99固定 2b774cf5120a12e9cce89d213bc2d88188a187cb。既存 WCF01–68、human-liv-action-contract-r01、runtime-action-state-r01、01-experience、01-human-liv-life-foundations、03-things-and-places、04-daily-life、06-continuity、livs-native-engine、W94–99 世界機能設計を置換せず、外側の共通境界だけ規定する。

**確定済み設計を維持するもの:** 個体・実物ID、状態・履歴の保持、遠方簡略化、法的権限と物理の分離、共通時刻、個別休息による回復（時間スキップではない）、生物時間の独立、実際の在庫/供給/役割、世界権威の確定、ログアウト後の自律、分岐保存、知識と世界事実の分離。生産座標、1m、採用作風も変更しない。
**新規提案:** 下記のID表記、整数時刻表現、外側エンベロープ、トランザクション境界、データ参照、障害時フェンス、検査条件。これらは設計の合格候補。ゲーム実装・性能・地理・国別台帳の承認を意味しない。

## 1. 識別/参照
- 世界 lineage_id と branch_id を復元しても勝手に再発行しない。実体の恒久IDは type:opaque（例 liv:01、obj:01、org:01、account:01）。世界は world:...、分岐 branch:...。参照完全キーは (world_id,branch_id,id)。分岐は同じ過去IDを引き継いでも独立した現実。世界間コピーは新ID+出典を記録する。新規発行は世界権威の一意制約・発行記録を通す。種/設計図/製造ロットは別IDである。設計図のlive IDは blueprint:... 等を使用し、design:... は設計候補参照の予約接頭辞とする。
- revision は対象ストリーム単位の非負整数十進文字列、schema_version の整数 major.minor.patch と別物。書込は expected_revision を一致させる。モデル/生成ルール/データ版は不変版参照で保存し、表示格上げで変更しない。
- provenance は設計資料用の DesignRef（commit、path、raw_key、catalog_version、status）。N01…N30 / P001…P142 / U-… / R-… は原本の候補キーで、live IDと混在させない。unknownは欠損理由つきnull、0は確認済み数値の0。DesignMap は設計キーと将来生成した実体IDの版付き対応（1対多も可）であり、値を直接権威状態に注入しない。
- W100監査は172国域候補・356都市候補・528ゾーン、想定人口5億（都市3.5億、農村1.5億）、候補世帯236058650、候補組織224。国名等の未知は未知。W91–99 は時期・母数・領域・単位・出典を付けた DesignAggregate としてのみ保存。保健・教育・文化・商業などの役割枠、通信需要、食事/修理等の需要値は実体数/実設備/在庫/同時提供能力ではない。W99余暇等はW96由来の場合は derivation_refs で連結し重複集計しない。同一国・同一時期・異なる分野の人口を足さない。都市catchment/非都市aggregateの表現を勝手に自治体に変換しない。

## 2. 座標・時間
| データ | 共通規約 |
|---|---|
| 身体・実物・建物 | 右+X、前+Y、上+Z、m、kg、s、N、J、W、K、rad; 計算でmmを使う場合は境界で×0.001を一度。glTFへの変換(-x,z,y)は一度、鏡像なし。既存EX01の試験場(X東/Z北/Y上)を改名しない |
| 世界座標 | 球面緯度/経度rad、緯度±π/2、経度[-π,π)、標高m、planet_model版、R=1,250,000m設計候補。地表重力・大気は独立設定。region ENU (E,N,U) を基準に局所frameの版/起点/基底を参照する |
| 車両・建物内 | parent frame・local座標を保存、親子循環禁止。世界変換は親の姿勢と版で再現する。LOD変更では同じID/状態版 |
| 世界時間 | 既存 Time.world_min を維持し、整数文字列 world_time_us（世界経過 μs）を精密表示に追加する案。world_min=整数除算 60,000,000。tick_id/commit_seqは時刻と別の論理順序。日時・曜日・地域時差は投影。1日実時間約2h=12倍、年56日、月14日×4、週7日、月相29.5日独立 |
| 動作/生物 | action_seconds は実行シミュレーション秒（時計速度で二重に乗算しない）。bio_time_us は生物的累積時間で独立・種別設定版参照。栄養/疲労/回復は実際の活動履歴から、短期回復と長期成長を別に適用 |
共有世界で個人だけ未来へ移動しない。単独プレイの許可された時間進めは全世界の同じ因果ルールで処理する。認識/通信/法の公示・発効・受領・把握時刻は別々。

## 3. 既存の行動契約と接続
既存12種 Individual, Observation, Belief, Intent, Affordance, Action, Constraint, Outcome, Experience, Time, Save, UI（production-fields.csv 記載順）の既存プロデューサーとフィールドを保持（本契約では中身を再定義しない）。EntityState の payload_ref が対象の既存レコード＋版を指す。身体契約側の BodyState/DerivedBody の整合版を同一書込境界でコミットし、身体由来の質量/力を別表で独立更新しない。
- Actor=世界内の行為者、controller=手動入力/自律/委任/世界システム。actorと認証主体・権限主体を混同しない。Intentは希望、Actionは開始済みの実行、Outcomeは確定事実。Observationは知覚された情報、Beliefは本人の利用可能知識・出典・確信度、Factは権威による状態。UIが見せる情報≠Livの知識。閲覧権限と取得済みの記憶は区別する。
- ソースを読み取っただけでは本人に知られない。法令は発効時刻＋適用範囲で世界が判定。知らなかった世界内違反は実際の制度反応として扱い、ゲームの不正操作/無権限書込はサーバーが拒否する。物理的に可能≠正当な権限。
- Command(actor_id,controller_id,authority_epoch,expected revisions,command_id,payload_hash) は既存Intent/Actionへ接続。権限・知識・位置・物理・資源・版を実行段階で再検査。同じIDと同じ内容の再送は同じ確定Receipt、同じIDで異なる内容は拒否。予約=権利/時間枠の確保（作業実績や物品移転ではない）。
- 予約→準備→出発(必要時)→到着→実行→確定または中断/失敗→残り予約解放/再計画。到着や予約だけでサービス、授業、治療、売買完了を付与しない。失敗しても実際に費やした時間、疲労、素材、費用や出来事を消さない。資源引当・実際の移転・状態更新・イベント・確定受領証の一貫性を保つ。部分実行を隠して取り消さない。 
- EntityStateは authority_region と authority_epoch を持つ。処理移管が未確定なら元権威に戻る、確定以降は移管先だけが書ける。旧epochの初回操作拒否。確定済み応答が失われた再送は元の受領証を返す。クライアント予測、補正、局所描画は権威の状態変更でない。

## 4. 在庫・所有・物質・貨幣
- Inventoryの実在場所に数量/単位/個体ID（必要に応じロット）を保持。on_hand−reserved≥0、予約数量増加時に検査。配送: 発送時sourceからtransitへ、到着/検収時transitからdestinationへ。発送済みを着荷扱いしない。容器と内容の重複集計を防止。ロットから個体化は同一transaction、単位変換と数量保存、serial mint once。
- 所有権（法律上のRights）と使用権・保管場所は別。物自体を権利者IDと同一視しない。公共・共同・法人・個人・許可・期限を参照して権利束を検査。1物品・1所有形態ではなく、持分や貸借等は権利種別で明示する。移転は同じ取引の状態と権利記録を結ぶ。
- LedgerPosting：物質kg/数量、エネルギーJ、貨幣は通貨IDごとの最小単位整数（decimal string）、別々にバランスを検査。通貨換算/加工は専用取引項目・変換則版と入出力を記録。1つの同一通貨の貸借合計=0。異通貨を相殺しない。質量変換で大気・水分・廃棄や損失を明示。エネルギー源・使用・放熱も同様。地理集計及び予測需要から在庫を作らない。材料/電力の物理残差は許容差の見直しまで暫定。実費のかからない予測は実績台帳へ投稿しない。

## 5. 全分野共通の予定拘束
Reservation.claims は actor/room/equipment/seat/storage/stock/service 等の Resource ID、使用量、[start,end) の世界時刻を用いる。actorは領域横断の同じ個体IDで、勤務/授業/医療/イベント、移動、休憩などが同じScheduleで照合される。標準はactorの時間占有を1とする。兼ねられる活動は明示的兼用規則でのみ許す。単なる同席と施術/担当等の必要仕事を分ける。設備同時使用容量、不在、移動所要、資格、権限、疲労は各分野が再確認。到着予定は実到着ではない。予約の交換は全引用資源同時成功か失敗。中断/予約取消後は未実施枠を解放、進行済み分は履歴のまま。W91の計画役割から架空の労働者を増殖させない。スタッフ不足、未予約、遅刻、休診・欠員の結果や代替は実在候補により決まる。

## 6. 履歴・スナップショット・分岐・配送
- CommitEvent は command_id、commit_seq、対象版の差分前後、原因、世界時刻、outcome_ref、関連台帳・権威移管を記録。atomic visibility（フェンス・状態・確定Receiptを部分公開しない）。設計では論理的な全順序を要求、実装方法は未選定（単一サーバーで全世界を物理的に直列化する意味ではない）。
- Snapshotは schema_version / data_bundle / rule_bundle / commit_seq / hash / branch / world_time を固定、以降の確定イベント列を再生し状態とreceiptを照合する。チェックサム不一致・破損時は旧版保存＋復旧ログ。確定取引の重複/消失をテスト。履歴の過去参照や圧縮は因果・重要な個体や権利の経緯を保持。
- ゲームで過去へ戻る場合は別branch: 元の親とfork_seqを保存、同じ過去IDを引き継ぐが分岐後の実績は混ざらない。マルチの同一世界では、個人が任意に世界の他人の既確定結果を巻き戻せない。障害復旧とプレイヤー分岐は別。
- Migrationは from/to schema version、変換版、入力/出力hash、旧保存先、検証結果を持つ。ID/因果/権利/残高が失われない。互換性不明の拡張は隔離して既存の世界を破壊しない。元版は保持。イベント再生は当時のルール版、更新後の挙動は明示移行点から。

## 7. 既存12種とのフィールド対応

|既存 record/key|権威|接続する新規境界|
|---|---|---|
|Individual / individual_id+body_revision|body+individual state|EntityState.self / payload_ref（個体の版と身体版を別管理）|
|Observation / individual_id+observation_id|sensor and perception|KnowledgeRef.observation_ref / observed_at|
|Belief / individual_id+subject_id+version|individual knowledge|KnowledgeRef.belief_ref / source_fact / confidence|
|Intent / command_id|player or autonomous agent|Command.command_id / actor_id / controller_id|
|Affordance / object_id+design_revision|world object|EntityState.payload_ref / Inventory / Rights|
|Action / action_id|world runtime|Reservation / Command / Receipt（action_idは既存）|
|Constraint / individual_id+resource_id|body/object/world runtimes|Reservation.claims / 物理成立前条件|
|Outcome / world_event_id|world ledger|CommitEvent / Receipt.outcome_ref / LedgerPosting|
|Experience / individual_id+event_id|individual cognition|KnowledgeRef / CommitEvent の関連参照|
|Time / world_id+tick_id|world authority|TimeRef / BioClock|
|Save / world_id+checkpoint_id|world authority|Snapshot / Branch / Migration / Transfer / Receipt|
|UI / player_id+view_id|player projection|KnowledgeRef / FactRef の権限に基づく投影、正本への直接書込不可|

## 8. 合格境界
schema validation + 意味論の別検査。負条件も入れる。整数金額/数量(個体)/ID重複/残高/二重予約/越権/法の時点/分岐混入/状態差分消失は不許容(0件)。SI連続量は検証例で絶対誤差1e-9kg/Jを使うだけで製品の物理誤差を約束しない。座標校正はm換算・向き・行列det+1（鏡像不可）・frame版の同一性を照合。SDK/ストレージ/通信/監査の実スケール・負荷・永続化・クラッシュ注入・120FPS目標・実機検証は別工程、合格未取得。
