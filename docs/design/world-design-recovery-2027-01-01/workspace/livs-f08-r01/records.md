# F08補足レコード
全レコードのself/context/as_of/eventはF01/F02と整合。F08は既存12種を上書きせず、元の意味契約を参照する12 Core型の形状・局所不変条件を候補化する。表示・候補レコードは提案記録の時刻/イベントを参照し、行為確定とは別。

| 型 | 中核データ |
|---|---|
| IntentCore | actor、controller、mode、goal、priority、basis（本人の知識・意思）、重要性、delegation、時刻/期限 |
| InputSampleCore | device/channel/profile、sequence、phase(press/hold/release/axis/reset)、value、制御権、入力時刻、世界取込時刻。不正端末操作の手順なし。 |
| AffordanceCore | actor、target、機能/原語、condition references、knowledge status、予測結果。名前だけでは判定しない。 |
| ConstraintCore | 種別（physical/body/knowledge/permission/consent/time/resource）、対象、状態(allowed/blocked/unknown)、basis。 |
| PlanCore | intent、actor、plan version/step refs、status、predicted requirements、代替案、次の評価時点 |
| DelegationCore | author/individual、scope、予算条件参照、重要意思許可、開始/終了、status/取消 |
| ActionAttemptCore | actor、intent/plan、既存Command、ControlLease、対象、state、Reservation参照、開始/終端時刻 |
| ActionProgressCore | attempt、経過/物理秒、確定effect index、実状態差分と消費参照、進捗、world chronology |
| OutcomeCore | attempt、success/partial/failed/interrupted/cancelled、実結果参照・既確定進捗、残処理、理由、Receipt参照 |
| ExperienceCore | actor、attempt/outcome、実経験秒/結果、F05技能差分参照 |
| HandoffCore | individual、from/to mode、旧/新lease、位置/身体/行為進捗snapshot、切替確定イベント |
| AutonomyProposalCore | individual、knowledge/wants/values/schedule/context、intent候補、chosen候補または保留、PendingDecision参照 |

F02 Command/Receipt/ControlLease/PendingDecisionの独自複製は禁止。ActionProgressに実効果を参照し、W101 Delta/CommitEventの既存境界で更新。状態版・参照の寿命、権威epoch、同一ID・再送の重複排除、権利/予約/身体/環境の横断照合を製品検査する。
## 局所規則
- Intentの希望と権利・制御権は別。期限は提案時点より前にしない。委任モードの候補は委任参照必須。
- InputSampleの値域・phaseの契約はF17の入力マッピング候補。解除/reset時の値をゼロ、入力列を個体と制御epochに接続。物理動作を指示する特殊な武器制御入力は対象外。
- Planの候補は成功確定ではない。Constraintのunknownは成功許可にしない。候補順と本物の成立結果は別。
- ActionAttemptのactorとCommand.actor_id、ControlLease.individualが一致。実行中はactiveな制御権・開始時刻が必須、終端状態は終了時刻、終了≥開始。全権限・予約の実参照解決とepoch連鎖は後続製品検査。
- 進捗時刻は非減少、実消費は存在する確定差分だけ、未確定予測とは別。終端成功は実結果と確定Receipt、部分/中断なら既実行分と残を保持、失敗理由を明示。
- Experienceは実行済みのOutcome/行為を参照し、経験量は実際の経過に基づく。完了・中断のどちらでも活動を記録可能、未実行の架空経験は拒否。
- Handoffは同一個体、旧leaseの解除/失効と新leaseのactiveを一つの確定境界で扱う。譲渡は対象実体/現在場所/身体/進捗参照を保存。制御epochと新権威が異なる場合を検査する。
- AutonomyProposalの採択は候補列内のみ。重要判断は委任境界またはPendingDecisionへ。提案や保留だけでは実行しない。
