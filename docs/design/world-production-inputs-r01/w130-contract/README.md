# WORLD130｜全章共通データ・入力境界 R01
基準固定 `e55d3f06fa900557832c38ad6b18a3dc0f57f37a`。C（177国台帳と全章の共通データ・合格表を並行）に対応。製品仕様/実装の開始・国人口の採用・人体外観の合格ではない。

## 既存契約を保存
WORLD101の `world-data-contract-r01` (schema urn:livs:world101:contract:0.1.0) を正本候補のまま保持する。既存 schema/検査スクリプトを固定Git blob同一で回収し、別の空フォルダで再実行した結果61/61。生成物2件（synthetic-fixtures.json、validation-results.json）のGit blob SHAも固定版と一致した。W130の新規33/33は別試験であり、二重に加算して実ゲーム合格とはしない。根拠は `source-audit.tsv` と `prior-replay.json`。

新規 `integration-probe.schema.json` は **統合試験入力 1.0.0** に対する閉じた検査器。W101の製品候補 schema_version、保存形式、12 recordを置換しない。試験の小さな整数は既存契約の decimal-string Counter/金額/world_minに境界で無損失に変換する必要があり、JS浮動小数の制約を製品に持ち込まない。世界ID/分岐ID/版付き実体IDは組で比較。既存の権利束、Observation/Belief、部品、予約、移管、LedgerPostingを単純な試験フィールドに縮退させない。対応は `contract-map.csv`。新しいID P01–P08 は試験領域ラベル、旧CT/MC/HL-Gを改名・追加合格扱いしない。

### 177国台帳の受け渡し（P01/P02）
- W108の国域候補ID／形状の版とW101の社会集計原本版を別列で保持。現実地名モデルは provenance として保持し、live IDに混入させない。
- 国：安定country_key、territory DesignRef（commit/path/raw_key/catalog_version/blob_sha）、population DesignAggregate（同一period/denominator/unit/derivation_refs）、社会/自然層それぞれの参照・状態/未確定理由。W130候補と旧版を混ぜた正式初期化禁止。
- 世界全体 177国・5億人・都市3.5億・農村1.5億。各国同一母数/時点で population = urban+rural。unknownはnull＋理由。集計上未割当は別の残差であり、新5国へ0/架空数を注入しない。重複国ID・不明国参照を拒否。旧版との差を記録する。
- 都市、catchment、農村集約、施設、交通のIDと粒度を分ける。397候補中心 / 528旧ゾーン / 356旧中心を直接同一視しない。施設需要や役割枠は実体・人材・在庫に変換しない。実生成・ID割当は DesignMap + generation Receipt が必要。人口集約と個別化済みIDの集合の重複を排除し、同一集計セルの総数で照合する。人口候補の厳密な migration 比較・元地域の保全は国台帳担当成果を参照し、この小fixtureは実177国のデータ検査ではない。
- 地域 geometry frame/terrain/water/climate/social版束を参照。未回収・未照合の自然層や社会層は欠損のまま保存。実世界初期化時にすべての必須層の参照を固定・検証してから authoritative mapping を行う。

### 全章の接続と世界側の確定
1. 序章・ヒトリヴ：個体恒久ID、種/家系/生来値/経験・身体版BodyState/DerivedBody、制御権。操作、委任、自律でID不変。実体化の詳細度を上げても所有・時間・場所は不変。CT01–10・MC01–14・HL-F01–115/HL-G001–115の元合格条件を保持。
2. 土地・自然：国行政境界と地域地理フレームを分離。世界地理（球面rad、標高m、仮固定R=1,250,000m、局所重力/大気独立）→地域ENU→個体局所右+X、前+Y、上+Z。glTF(-x,z,y)を一度、EX01はX東/Z北/Y上を維持。地形・気象・水・物理・描画は同じ参照版で照合。同じ世界時刻で気温/流量/移動を結ぶ。
3. 物・場所：設計版、実物ID、部品、素材、在庫、ロットを分離。座標/機能/接触と所有/使用権/収納/営業時間を区別。容器・個体化・搬送は数量を保存。試験で売買をトランザクションコピーに適用してから一括確定し、拒否時に変化を残さない。本番は物質/エネルギー/貨幣の別台帳、共用設備の容量／権限束を再検証する。
4. 生活：既存12 recordを使用（Individual/Observation/Belief/Intent/Affordance/Action/Constraint/Outcome/Experience/Time/Save/UI）。Reservation claimsで同じ個体・物・設備・時刻を占有。予約≠到着≠実施。行為の失敗/途中の実費や負荷は消さず、次の行為へ。P05の排他試験は単一容量の閉じた例、複数容量・重なり許可規則はW101の本来の条件を使用。
5. 社会：組織・規則・役割/承認・法令の適用範囲と時点、本人の知識は別。物理的に入れることと正当な権利は別。UI表示から個体知識を直接生成しない。P06の観測一種の例は、実際の伝聞・通信・誤情報・記憶まで再現したものではない。
6. 継続性：Time.world_min維持、世界時刻usの単一世界経過と順序・直接身体秒・生物累積時間を分離。実時間約2h＝世界1日、56日/年、4月×14日、7日/週、月29.5日相独立。個人休息は回復、マルチの世界時計を飛ばさない。単独・合意省略は世界側の許可された更新。無人継続/停止は作成時選択、重大選択は委任以外保留。地域移管は原権威からepoch更新、古い要求拒否。保存/イベント列の hash と branch 切替、復旧は分岐とは別。通貨を混同しない。P08はメモリ内の固定fixture replay。ディスク/クラッシュ、DB、分散並列実行はまだ未試験。
7. UI・操作：通常の世界表示／必要時検証表示、自由なカメラ、入力補助は状態正本に書かない。描画LODと世界LODを区別。作風と性能の両立 120FPS目標、60等は設定、Windows実機は未確認。WCF69–70も維持。
 
## 実行
JSON Schema Draft 2020-12 / Python標準ライブラリとjsonschema。 `python build_schema.py && python probe.py`。33/33（反例を期待どおり拒否したものを含む）、状態初期/最終とcommand/receipt journalを `probe-results.json` に完全保存。実行は合成2国10人の閉じた比較、177国の実行ではない。高度な権利、役割・資格、物理接触・疲労/回復量、都市計画、実人口、素材の連続保存則、電力/水供給、通信遅延、スケジューリング、実際の人体/描画は今回モデル化していない。単独メモリでの拒否・復旧は分散/永続化の証明でない。

## 制作再開時の受入れ手順候補
`production-gates.csv` は入口に追加する照合であり、既存G1〜G5/CT/115項目を減らさない。優先順は版束→同じ個体/実物ID生成→身体派生版→動作・物理→生活・予約・社会→時間と情報→保存/再開→操作/外観/性能。新制作への承認を意味しない。独立QAで不合格を確認した場合は原因の工程へ戻る。

### QA追加：実177国の ID/数値版照合
`catalog_adapter.py` は W108 原本の Git blob SHA 0e91a1fc14c141340d842ae72e5e0a3b9b1e7b1d、numeric namespace原本 6587d21bda3153c55e9de9a631e90ffbffe6c78e を照合した上で、W130国台帳担当の country-177.csv の全177安定ID→数値索引と namespace=W108 を厳密比較。旧1–172、新175–179、173/174特殊域は独立。CSVの行順変更は可、整数番号対応の交換は不可。国別・総人口の比較候補（5億/3.5億/1.5億）も照合。新5国の未確定自然入力と実人口/容量を勝手に0で埋めない。9/9（偽ID、数値入替、旧namespace、予約コード、重複、未決入力捏造、実人口捏造の7拒否 + 実台帳・行順入替の2正例）。`catalog-adapter-results.json` のledger_sha256に対応する版のみの結果。合成probeはworld-design scopeを拒否してこの専用adapterを要求するよう変更。これは候補台帳のID/比較収支検査で、人口生成・国境・社会の正式採用ではない。

再実行: `python catalog_adapter.py ../w130-country/country-177.csv <W108固定版country-ledger-177.csv> <W108固定版numeric-namespace-contract.json>`。原本2件は基準Gitから取得し、スクリプトが固定SHAを照合する。
