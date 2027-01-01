# R04-D 共通基盤：外部参照49型の合成解決器・民生候補境界

**設計試験のみ。実際の権威・台帳・身体・通貨・権利・生活行為を成立させない。AUTH=false。**

基準は R03 固定コミット `49462b3b0d53b7d8e3557f9bba3500f7ed4544cf`。81点の R03 原本を固定取得済みマニフェストとSHA256で照合し、R03 472件／R02 396件／旧62件を独立コピーで再実行、主要出力を完全一致確認。旧39発行行と旧データ、旧ジャーナルはそのまま保持。今回24型を明示発行（63発行行）。識別子は発行台帳で事前に固定、内容ハッシュからIDを作らない。入力値はすべて人工検証用で、地理・戸籍・国制度などの実設定ではない。

## 1. 対象

49型中従来25型、今回24型。合成外部参照試験を49/49型に拡張したが、**実運用解決は0/49**。134型のうち自己参照85型の認定を増やしていない。

- F01/F02: EntityLifecycle, HistoryFactLink, EntryProposal, PendingDecision
- F03/F09: BoundaryLayer, ParcelChange, SpatialEdge, RightTerms, OrgRoleGrant, AuthorityDecision, ContractRevision, CurrencyDefinition, AccountBalanceView, FundsHold, FXQuote, SettlementManifest
- WORLD101: DesignRef, DesignAggregate, DesignMap, FactRef, KnowledgeRef, Migration, Branch, BioClock

元スキーマ・locator・期待する所有者の定義は変更なし。DesignRef と DesignAggregate は別名前空間の**目録行**でしかなく、解決応答も `CATALOGUE_RECORD_RESOLVED_FIXTURE`。この2型を人物・物体の実IDに変換できない。FactRef/KnowledgeRef/BioClockは外側にcontextを持たないため、主体/観察者/個体の明示contextを使用し、FactRefの二つのcontext不一致を拒否する。知識の出典は別途埋込みの事実関係と時系列を照合する。

24型ごとに正しい発行参照、原本照会、不正world/branch/contract/version/revision/region/epoch/type、権限、期限の境界、未発行、ハッシュをIDとする試み、誤所有者、消えた原本、ハッシュ不一致、未承認、重複ID・重複locator・重複原本・破損locator、未署名台帳相当のピン不一致を検証。目録とliveの分離も負対照。これは本物の署名鍵・分散システム・権限移管の実装ではない。

## 2. 合成境界の実行

- 資金候補：人工残高2500、仮保留500、仮手数料20、別途仮為替比3:2。100の人工同通貨借方と貸方の合計0、保留範囲・正確な版・通貨・期限・原因IDを照合する。120は別途算数上の仮為替値（実行・予約・交換・記帳なし）。保留期限、誤口座、過剰取込、無承認確定、合計不一致、因果不一致、異版保留を拒否。
- 土地区画：人工面積100→40＋60。面積許容0.001 m²を越す or ID重複を拒否。形状や権利は成立しない。
- 通路：幅1.2m、高さ2m、勾配0.04の人工入力で0.65m/1.7m/0.05候補の数値照合のみ。閉塞、時間外、超過を拒否。移動権限・物理歩行なし。
- 事実/知識：埋込み元FactRef一致と発効→公告→観察→受領の順を検証。時間逆転、異版リンクを拒否。事実・信念の実認定なし。
- 目録：DesignRef、DesignAggregate、DesignMapの原本一致と未マップ状態。異原本・実体化済みを装った記録を拒否。生成receipt未成立。
- 組織役職：拒否済み決定からの有効役職発行を認めない。別組織・別の決定・承認なしを拒否。役職発行なし。
- 意思決定/人生開始：未決定の時刻・期限および拒否済み入場を検証。確定記録を装った入場も実割当不可。
- 分岐：親branch、fork seq/state hashの実一致・不一致を検査するが、一致でも分岐実行を許可しない。移行もpending→passedラベルだけで採用しない。
- BioClock：状態投影の読取のみ、操作秒を世界時間/成長や人物生成と混同しない。

681/681（拒否期待を含む）限定試験。初回666/667では完全同一の土地ID・版の重複をsemantic gateの拒否と期待したが、スキーマuniqueItemsが先に拒否した。初期ログ・結果を保存し、完全重複はスキーマ、異版同IDは意味検査の別対照にした。この変更は拒否条件を緩めない。

## 3. 再現

```sh
export PYTHONDONTWRITEBYTECODE=1
python build_r04.py
python verify.py
sha256sum -c replay-before.sha256
```

- TRACK-SUMMARY.json / COVERAGE.json / TESTS.json / GATE-WITNESSES.json
- SOURCE-LOCK.json / replay-before.sha256 / replay.log
- verify-initial.log / RESULTS-initial.json / TESTS-initial.json：初回不合格履歴

本番のスケール、DB永続化・複数同時要求・権限移管・実gameplayのコミット、出生/歴史の真実性、区画形状、金融・権利・供給の実台帳を認定していない。全49型の合成ID解決により次段階の実装候補境界が揃ったが、型ごとの実所有者と実原本からの発行、実commit→復旧→再送の一貫性が次の独立ゲート。
