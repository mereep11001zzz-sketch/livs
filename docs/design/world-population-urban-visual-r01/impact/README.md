# WORLD104 人口再配分候補の影響監査と再計算契約
固定3f30b73の各実生成スクリプトを照合、入力はW100で固定照合済みの原本データ。W101-C版（W100 72b30f8…起点の172候補・528ゾーン）は保持。ユーザーの意思に反して正式人口を移行しない。世界総人口5億、都市3.5億（70%）を維持する候補同士を比較する。

## 原本再現確認
impact.pyは固定原本の設計式を独立に再計算する。元データに対して528×22の地域比較＋172×7の国別需要比較＝12,820件、不一致0。W79の国別需要（都市/地方別、14世界日、最大剰余法）、W86水・電力・排水・同時接続、W87食事、W91年齢/仕事/技能/マッチ、W92世帯、W93住宅目標、W94教育の需要/合格上限、W95医療の要請/上限、W96商業5分野の比較上限、W97救急再参照、W98正常接続、W99余暇の再参照を同じ旧入力で再現した。実機や実際の人口、施設、国の生活量ではない。
 
## 入力と再導出
- candidate input = CSV raw_id, baseline_population, baseline_urban, candidate_population, candidate_urban, candidate_rural, 172一意ID。基準値は既存国別台帳と一致、整数、非負、都市≤総人口、全体500m・都市350mを必須。source commit・SHA-256を保存（候補の承認とは別）。
- 仮の地域投影では各国の新都市人口を旧都市圏シェアで正確な最大剰余配分し、旧U-/R- zone ID維持。国の新地方人口をR-へ。**これは空間人口グリッド、中心都市、個々の居住実態の新規設定ではない。** 新国/旧国の都市域・水・地形・収容力・人口密度・分水界と通信/交通等の成立は独立のW72/W73再計算ゲート。都市拠点の数・選定位置変更時は旧→新対応表、廃止/統合ID、人口の保存を確認し、後段計算を再実施。
- 地域と国ごとに旧/新/差を別ファイルで可視化。旧状態を新人口比で一括上書きする処理はしない。固定ルールを再導出し、残りの全依存の未計算欄・単位はdependency-contract.csv。未解決容量はnull/unknownを保持。
- W91同一人の仕事は設計上の人数/役割候補で実スタッフではない。W94の教育席とW95医療要請、W96商業提供、W99文化の枠を足して固有リヴ人数を算定しない。
- W79診療国別配分とW95年齢配分の世界総数50mは同じ。国別丸め差を独立表示する。W97救急はW95の100万要請を再参照。W98はW86同時接続135mの再参照。W99余暇はW96需要/上限を再参照。重複計上を禁止。
- 交通：W79全国乗車回数は再計算。W85の都市ごとの端末選定は中心人口30,000人以上又は主要拠点の条件と自然を用いるので、新ゾーンの移転/新ハブを判定するには地理人口グリッド必須。候補道路の距離/線路/海/空の物理を人数比で増減しない。
- 国の人口・都市比が変わればW80購買力/価格のprior、W81サービス、W82財政負担、W83司法、W84国際関係の需要評価に持ち込む。しかし政治形態、通貨、言語・文化、企業ブランド、国名を人口変更だけで変更しない。W88/W89土地利用/権利及びW90産業構造の新しい整合は再照合が必要。用途の面積配分は別計算。W93は住宅目標だけ正確再導出し、供給床面積/修理/価格/家計・マッチングは未計算と明記。
 
## 移行の合格順と責任
A. ORIGINAL: 固定commit/元データ/hash・旧値・172/528キーを保持し、候補CSV署名/版を受け入れる。B. PROJECTION: 全172/528候補の旧/新差を算出。C. SPATIAL: 自然原本(W52–65)とW72/W73グリッドを正式移行前に再確認、未検証地点を実人へ転換しない。D. DOMAIN: dependency-contract.csv順で再計算/独立QA。W79→W85/86→W87/89/90→W91→W92→W93/94/95→W96/97/98/99、W80/制度等の関連枝を同時照合する。E. APPROVAL: 変更された人口分布・地方/都市比、地理/国別生活をけーくんがレビュー。F. VERSION: 正本を上書きせずW101-D DesignRef→新しい DesignAggregate/DesignMapとして版を切り替え、影響する全分野のhash/更新元、原因/差分/判定を記録。後から新しく作った個体を旧合計差だけ理由に削除/生成しない。ゲーム社会で実際に発生する出生・死亡・移住は別のイベント台帳。未完の値は表示時「候補・再計算前」等で区別する。
 
## 再現と合格
`PYTHONDONTWRITEBYTECODE=1 python impact.py` で旧検査、`PYTHONDONTWRITEBYTECODE=1 python impact.py path/to/country-comparison.csv` で旧新候補差（CSV/圧縮JSON・監査報告）を出力。既存ソース拘束値を一切上書きしない。全体・国・zoneで整数人口/都市・世帯人数・年齢・仕事上限・食事42/人・需要の各国和・上限≤需要・地域の指標重複なしの制約を実行。基準12,820比較不一致0を保持し、候補にも全制約合格を要求。実体化/自然検証/全W72-W99依存の正式再計算/正式採用はこの監査の合格に含まれない。
 
Portable replay: env W104_BASE_INPUTS (原本 W100 inputs 命名の11ゾーン資料とW79 TSV)、W104_DESIGN_ROOT（固定docs/designのW90産業資料）、W104_LEDGER（W101-C gzip）を指定可能。source-manifest.json のSHA-256一致が必要。world_metricsと表値の単位は下記のとおり：
- population, urban_population, group_residents, age_*：人（候補）
- available_people, planned_slots, group_match_ceiling：就業可能人数、仕事枠、グループ単位対応上限（複数分野の実従事者ではない）
- households, stock_goal：世帯候補数、住宅目標戸数（実在戸数・空室率ではない）
- education_demand, education_ceiling：受講席相当、実児童数ではない
- health_demand/ceiling：primary/specialist受診相当、emergency要請相当、inpatient病床日相当、pharmacy提供相当、care支援時間相当
- grocery/diner/meals_14d：食事相当量、repair修理件数、clothes購入点数相当、leisure余暇利用相当、transit_14d乗車回数相当、clinic_W79_14d診療枠相当。全て14世界日。commerce_ceiling_*は同じ単位で人工提供上限。
- water_l_14d/wastewater_l_14d：L/14世界日、electricity_Wh_14d：Wh/14世界日、connections/digital_connected_normal：同時セッション相当、culture_leisure_demand/ceiling：余暇利用相当（W96）、safety_emergency_demand/ceiling：救急要請相当（W95）で重複集計しない。
