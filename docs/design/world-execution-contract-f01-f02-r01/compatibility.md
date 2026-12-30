# WORLD101/W130・既存仕様との互換性監査

## 固定原本と今回の差分
WORLD101の既存原本スキーマは `urn:livs:world101:contract:0.1.0`、取得Git blob `a87c3b55caf084c3c4673dfc04279b43cf854605`。18トップレベルレコード、35定義。原本をコピーして形状検査に使うが、一行も上書きしない。W130の人工61/61・新人工33/33・177国アダプタ9/9と、W142の限定診断の判定を変更しない。

| 原本 | 確認された意味の境界 | 今回の補足候補 |
|---|---|---|
| WorldContext, LiveRef, EntityState | world/branch/revision/型版、権威、LOD、payload_ref | WorldBaseline、EntityLifecycle。IDの正本・生存状態・候補／実体分離は意味検査。 |
| DesignRef, DesignAggregate, DesignMap | 版/出典/候補・未知、実体生成Receipt | 標準世界の固定版、承認記録、事前創作と進行中参加の区別。引用した設計原本の採否を独立判断。 |
| Delta | before_revision/after_revisionはCounter、null不可 | EntityLifecycleでmintの未存在と初期rev0、終端・LODを区別。旧Deltaを変更しない。 |
| TimeRef, BioClock | 世界us/min/tick、行動秒・生物累積 | ClockStateで倍率分数/停止・継続/現在参加数の設計追加、過去史の符号付き精度はHistoryFactLinkで別に。 |
| Command, Receipt | 期待版・権威・payload hash、pending/committed/rejected/interrupted | 同一実体の複数期待版、呼出権限、再送一度、親要求と進捗確定の関連の意味検査。 |
| Reservation, Claim, Inventory, LedgerPosting, Rights | 資源枠、在庫・移送、通貨別収支・権利 | F09/F10で個別契約を具体化。F02は原子性・確定順・版・中断結果の保持。 |
| FactRef, KnowledgeRef、MP01–20 | 事実・知識・参加/予約/権限・個別委任 | HistoryFactLink、EntryProposal、ControlLease、PendingDecisionの9補足型の内4つで関係と意思を参照。 |
| CommitEvent | 差分、原因、受領証、関連台帳、規則版 | CommitBundleManifest（補足記録に対応する確定索引）。旧型単体を新manifestへ置換しない。 |
| Snapshot, Migration, Branch, Transfer | 保存・版移行・分岐・地域移管 | CheckpointManifestの必要実ペイロード索引。復旧・地域・分岐の検査条件を明確化。 |

### 既存の12行動レコード
Individual, Observation, Belief, Intent, Affordance, Action, Constraint, Outcome, Experience, Time, Save, UI の正本は維持。今回の9補足型は外側の世界境界・明示された不足を表す設計案。既存EntityState.payload_ref等で内側のレコードを参照する。旧型は閉じた形状なので未知列を入れた旧Readerに処理させない、認識できない補足型の必須記録がある世界を旧readerで勝手に上書きしない。既存版の移行と完全な再生は次工程で検証する。

### 数値・方式の扱い
- 確定方向：1日約現実2h、14日月・7日週・56日年、成長速度は別設定、ソロ分岐、個人の共有世界時刻飛ばしなし、既存史不変、同一実体と有限資源。データ形式の詳細（十進整数時間・versionなど）はW101候補を維持。
- 仕様候補：新補足スキーマの名前・列挙・ID発行記録・確定/保存索引はレビュー用。具体的な生成アルゴリズム・新規成人の許容条件の細部・歴史精度規則/F14親族法、署名・権限・永続化・DB/分散・ログ容量/保持期間・正規化ハッシュ・tick幅/負荷は未確定。候補の数値・型を本採用としない。
- 設計データの構造上の検査と意味検査は別。例えば旧型の前版0は不在を表現できない、同一IDで違うrevisionは配列uniqueItemsだけで弾けない、world_minとusの商、参照する世界/分岐、親族循環、権利/正規化/保存再生は形状検証だけでは保証されない。
- F01/F02の29要求に52受入れ候補を対応させた。今回の26人工fixtureはスキーマ検査と一部意味検査。製品の52ケースはすべて未実施。新規の人体・気候・実ゲーム（Windows、120FPS/60モード、100人、5億個体規模）は検証なし。制作AUTHは変更しない。

## 出典
- 14cc36980356b5760657fc4a51b561cb4dbf3d3c: world-experience-foundations-r01/audit-and-handoff.md, foundation-matrix.tsv（固定版差分照合済み）
- d5e609c3833c864e887794707d95dfa14275998a: world-player-experience-depth-r01/chapter-31.md, README.md, audit.md（前工程の照合済み本文より）
- docs/design/world-data-contract-r01/README.md と world-contract.schema.json（原本Git blob a87c3b55...、W130 source-audit.tsv記載と一致）, verify_contract.py（ec8fb860...）、synthetic-fixtures.json（a363b2ba...）、validation-results.json（575844c6...）、handoff.csv（3f9d1549...）
- docs/design/world-production-inputs-r01/w130-contract/README.md、source-audit.tsv、contract-map.csv、docs/design/human-liv-action-contract-r01/production-fields.csv（d26f6374...）、human-liv-multiplayer-entry-r01/multi-contract.csv（960f269f...）、06-continuity.md、world-calendar-r01/README.md
- W142固定3fadb6a0b528159322c16410ca8af8971d62d94cの限定試験は前工程の照合記録を参照。今回実機再検証はしない。
