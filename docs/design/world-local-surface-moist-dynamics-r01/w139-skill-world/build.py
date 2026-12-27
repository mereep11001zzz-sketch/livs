import csv,json,re,subprocess,hashlib
from pathlib import Path
P=Path(__file__).resolve().parent;W=P.parent
repo=W/'livs-geo-cache'; commit=subprocess.check_output(['git','-C',str(repo),'rev-parse','57112fe'],text=True).strip()
files=['01-experience.md','01-liv.md','01-human-liv-life-foundations.md','02-land.md','03-things-and-places.md','04-daily-life.md','05-society.md','06-continuity.md','world-common-foundation-r01.md','livs-skill-architecture-r01/skill-map.csv','livs-skill-architecture-r01/skill-eval-standard.md']
sources=[];decisions={}
for f in files:
 path='docs/design/'+f
 raw=subprocess.check_output(['git','-C',str(repo),'show',commit+':'+path]);sources.append(dict(commit=commit,path=path,sha256=hashlib.sha256(raw).hexdigest()))
 for lineno,line in enumerate(raw.decode().splitlines(),1):
  m=re.match(r'^\|\s*([A-Z]+\d{2,3})\s',line)
  if m:
   fields=line.split('|');key=m.group(1)
   decisions[key]=dict(path=path,line=lineno,decision=fields[2].strip() if len(fields)>2 else '',validation=fields[3].strip() if len(fields)>3 else '')
  h=re.match(r'^## (HL-F\d+)[｜／]',line)
  if h:
   key=h.group(1);decisions[key]=dict(path=path,line=lineno,decision=line.lstrip('# '),validation='本文の既決条件と独立実機試験を照合')
# additional WORLD headings in society after 66, exact heading trace
 if f=='05-society.md':
  for lineno,line in enumerate(raw.decode().splitlines(),1):
   h=re.match(r'^## (WORLD\d+)[｜ ]',line)
   if h and h.group(1) not in decisions:decisions[h.group(1)]=dict(path=path,line=lineno,decision=line.lstrip('# '),validation='候補資料との照合と未実装検証')
catalog=[]
def add(id,domain,name,src,deps,reuse,positive,negative,compare):
 catalog.append(dict(candidate_id=id,domain=domain,candidate_name='livs-'+name,source_ids=src,dependencies=deps,existing_evidence_or_reuse=reuse,internal_technology='LIVS new causal contract and executable comparison; source reuse is reference only',positive_acceptance=positive,negative_fixture=negative,novel_comparison=compare,status='candidate_not_qualified',actual_game_proof=False,formal_adoption=False))
# Core causal/world contracts
add('SW01','基盤','world-identity-and-provenance','WCF01 WCF08 WCF28 LC01','engine-storage','persistent-world-state候補; W132国台帳','同型10個から割当・移動・変化・再読込でID/出所/数量完全一致','同一ID重複生成・ロット分割で数量差を拒否','イベントソースと型付き個体台帳の比較')
add('SW02','基盤','causal-state-and-affordance','WCF04 WCF05 LIFE01 LC04','SW01 SW19','autonomous-action候補','新規道具の形状・権利・能力から実行/代替/不能理由を導出','見た目同じで能力不適合、対象誤認を拒否','スキーマと接触証拠グラフ、未使用課題比較')
add('SW03','基盤','world-event-atomicity','WCF27 WCF54 WCF62','SW01 SW04','persistent-world-state候補','2人が同時に最後の品を購入、予約・在庫・履歴・支払を1件のみ成立','再送・順序逆転・部分失敗、重複0','イベントロックと因果トークンで再生比較')
add('SW04','基盤','authority-and-knowledge','WCF11 WCF29 WCF33 LAND14','SW01','共通権限設計','物理アクセス/許可/知覚/記録公開が独立し、本人が知る範囲のみ表示','非目撃者・期限切れ鍵・未許可閲覧を拒否','情報出所付き認識グラフと権利検査')
add('SW05','基盤','time-calendar-and-astronomy','WCF26 CONT03 WORLD07 WORLD09 WORLD12 WORLD21','SW01','世界暦/月相候補','一時計、12倍速、7日週、56日年、緯度/日照/時差/独立月相の境界往復一致','重複ログインで時間2倍、停止世界の経過、地域日周誤差を検出','時刻変換と物理時刻・成長時刻分離')
add('SW06','基盤','persistent-simulation-lod','WCF59 WCF60 WCF66 LC09 WCF22','SW01 SW03 SW05','地域集約と個体保持候補','近→遠→近/地域移管で同一個体・数量・関係/履歴維持、5億規模負荷測定','遠方集約で個体消失/出現、会計差、二重所有を拒否','階層イベント+集約境界と全詳細小規模照合')
add('SW07','基盤','reproducible-history-and-migration','WCF63 WCF64 CONT01 CONT05','SW01 SW03 SW05','persistent-world-state候補','保存再起動→旧版移行→ソロ分岐、元世界不変・所有/時刻/因果一致','クラッシュ/部分書込/古い版/他人生の無根拠能力転写を拒否','スナップショット+差分台帳+移行の破壊試験')
add('SW08','基盤','autonomy-control-handoff','WCF61 CONT02 CONT04 LIFE11 LIFE12','SW02 SW04 SW05 SW07','autonomous-action候補','本人操作/委任/離脱継続、期限付き就職を保留・承認・失効で一回実行','保留で全世界停止/勝手な転職/再接続二重実行拒否','期限付き意図と世界時計の独立処理')
add('SW09','基盤','long-horizon-scenario-qualification','LAND15 OBJ19 LIFE14 LC19','SW01 SW05 SW07','既存G1/G2/W139候補','独立した代表街区と未使用生態・物体・生活シナリオを固定seedから再現','局所の合格を全体/正式採用と誤表示しない','独立保持出典・一変更ごとに回帰＋未使用ケース')
# nature
add('SW10','土地自然','planet-multiscale-coordinate','LAND01 WORLD01 WORLD07 WORLD08 WORLD09 WORLD10 WORLD11 WORLD13 WORLD14 WORLD16 WORLD17 WORLD18 WORLD19 WORLD20 WORLD21','SW05','R04 Hstrict地図','球体/緯経度/極地/実寸m/局所原点の往復誤差上限を固定、7大陸海域連続','継ぎ目で陸海/個体位置変化、局所尺度の歪み','球面格子と局所メッシュ誤差/速度比較')
add('SW11','土地自然','geology-topography-and-landform','LAND02 LAND03 LAND04 WCF17','SW10','W121 Hstrict K5地形','標高地質と崖/洞窟/地下メッシュ一致、全境界標高・勾配・質量収支','孤立空洞/逆勾配/水系切断、自然地形を交通用に全体変形拒否','地質制約付き生成と多重解像度')
add('SW12','土地自然','earthworks-and-ground-contact','LAND05 WCF16','SW11 SW19','物理LOD候補','地層別掘削/埋立/排水/滑り/沈下が土砂量・道具・権利と一致','無権限・支持破綻・土砂消失・摩擦不連続拒否','地層状態と有限物質交換')
add('SW13','土地自然','hydrology-groundwater-and-snow','LAND08 LAND10 WCF18','SW11 SW05','W137水系候補/W139水量','全流域P-E-R-ΔS収支、貯留/雪/地下水/季節・排水の同状態再生','雨/融雪の二重計上、逆流勾配、未権利取水を拒否','既存バケットと保存則/観測校正の別モデル比較')
add('SW14','土地自然','global-weather-enthalpy-and-transport','LAND09 WCF19','SW10 SW11 SW13','W138不合格候補/気象検証','旧17/17・5対比・heldout30/30、全球質量・熱・水分・周期と局地視界一致','過湿/蒸気蓄積/地形補正のみ晴れを拒否','保存型新大気と研究モデル、独立地域保持回帰')
add('SW15','土地自然','surface-and-ocean-fluid','LAND06 LAND07','SW10 SW13 SW14','W54海流/水系候補','河川/海岸/船/浮力/濡れ/波/潮位/塩分を同じ水の状態で検証','泡だけで水位・浮力変化なし、地形貫通、断面質量不一致','浅水波と局所流体を同境界で比較')
add('SW16','土地自然','ecosystem-resource-cycle','LAND11 LAND12 WCF21 WCF23 LC12 LC15 LC16 LC18','SW11 SW13 SW14 SW01','W64生態/W137作物候補','生育・採取・分解・土壌還元・枯渇で資源物量を追跡、再生履歴保持','収穫だけで源が減らない、永続枯渇の自動補填','個体-群集境界と資源フロー')
add('SW17','土地自然','plant-physiology-and-propagation','LC11 LC12 LC13 LC14','SW16 SW13 SW14','W137 GDD試験・生育一次資料','気温・根域・水・栄養・剪定を変え、分岐/生育/収穫/遺伝が同履歴から再現','日数だけ一律拡縮、種子/資源の複製、根域不一致拒否','構造グラフ+環境制約と実験校正')
add('SW18','土地自然','animal-fungal-population-behavior','LC02 LC03 LC05 LC06 LC07 LC08 LC09 LC10 LC15 LC16 LC17 LC18','SW16 SW06 SW02','種別設計未実装','種固有感覚・移動・養育/群れ・繁殖・健康・死亡で同個体/資源の履歴一致','不適切な種構造/全知・無制約繁殖・死後個体複製拒否','個体シミュレーションと群集近似を比較')
add('SW19','物と場所','material-mechanical-contract','WCF02 WCF03 WCF06 OBJ02 OBJ04 OBJ05 OBJ06','SW01','deformable-physics/material-shading候補','機械/布材質の寸法・密度・接触・荷重・破損・外観を試験片と同様に再現','摩耗しても強度変化なし/干渉/非物理メッシュ拒否','構造・材質・描画の単一由来と実測')
add('SW20','物と場所','part-assembly-and-repair','OBJ01 OBJ03 WCF07','SW01 SW19 SW02','既存製造設計','新規部品互換/加工・分解・交換・工具・時間・部品在庫を照合','寸法不適合/工具なしでも組立、無料部品生成拒否','拘束グラフ+製造/組立行為グラフ')
add('SW21','物と場所','spatial-storage-and-placement','WCF09 WCF10 OBJ07 OBJ08','SW02 SW19','家具/容器設計','異体格/棚/容器で支持・内寸・質量/通行・取出・操作が成立','容器容量/重さ超過、物を壁内配置、通路塞ぎ拒否','空間インデックス+意味/物理制約')
add('SW22','物と場所','appliance-control-and-network-ports','OBJ09 OBJ10 OBJ16 WCF13','SW19 SW21','native-runtime候補','機器上操作と補助UI同状態、供給制約/流量/消費/故障で機能一致','無電力/未接続/容量超過でも稼働拒否','型付き接続点とネットワーク需要')
add('SW23','物と場所','building-space-and-structure','OBJ15 OBJ18 WCF39 WCF40 WCF41 WCF42 WCF43 LAND13','SW11 SW19 SW21 SW22 SW04','既存街区/建築設計','敷地/許可/費用/材料/施工/実寸/支持/動線/設備/改装を整合','無支持/不法配置/未施工部使用、住人や供給の消失拒否','制約生成と人の自由編集を同再計算')
add('SW24','物と場所','transport-vehicle-dynamics','OBJ11 OBJ12 OBJ13 OBJ14 WCF12 OBJ17','SW19 SW22 SW15 SW12','交通候補、車両基盤未実装','車重・積載・重心・燃料・車内個体/荷物/接触、故障/整備の差を実操作で測定','路面無視/車内転送・空燃料走行・整備無記録拒否','陸海空共通機体契約と専門物理')
add('SW25','物と場所','infrastructure-climate-and-sensing','WCF13 WCF14 WCF15 WCF20','SW14 SW22 SW23 SW04','W139水・施設試験','電水通信/断熱換気/音・臭気・視界/災害の局所到達と個体反応一致','停電断水で機器が動く、壁越し全知、供給の無限化拒否','ネットワーク状態と局所場の双方向連携')
# Life and economy
add('SW26','暮らし','recipe-food-and-material-transformation','WCF24 WCF25 LIFE02','SW16 SW19 SW20 SW01','W138穀類/豆/油は代理','原材料・重量/品質/鮮度・温度/時間/味・栄養をレシピ変更と実調理で照合','食料の無属性置換、在庫無し・品質/期限無視拒否','加工状態グラフ+物量/栄養（別単位）')
add('SW27','暮らし','domestic-care-and-cleaning','LIFE03 LIFE09','SW02 SW21 SW22','W137日次街区','洗濯/掃除/衛生・着替え/手入れで汚れ・水/電力/服・収納状態変化と時間保存','無水洗濯、汚れリセットのみ、衣服複製拒否','状態変化と実作業/委任の等価比較')
add('SW28','暮らし','shopping-and-retail-service','LIFE04 WCF55','SW03 SW21 SW26 SW33','店舗共通契約、実在庫候補','買物リスト/陳列/在庫/購入/代替/配送・料金・実着手の数量一致','欠品購入/二重予約/在庫無料生成拒否','需要推定と予約付き商品取引')
add('SW29','暮らし','work-training-and-skill-growth','LIFE05 LIFE06 LIFE13','SW02 SW08 SW26','adaptive-motion, 人生設計候補','同職業の直接/委任/失敗・練習から成果・報酬・経験・疲労差、回復/技能転移','無作業報酬・技能瞬間MAX・個体差消去拒否','経験事件と身体/技能別成長')
add('SW30','暮らし','life-planning-discovery-and-relationships','LIFE07 LIFE08 LIFE10 LIFE11 LIFE12 SOC01 SOC03 SOC04','SW02 SW04 SW08','自律行為候補','趣味発見/誘い/自由訪問・旅程/家族・日課/関係の選択と履歴、双方同意','強制関係・勝手な予定/無知識行動・拒否無視','目的/関係/資源の制約付き選択')
add('SW31','暮らし','rest-circadian-and-healthcare','LIFE13 CONT03 LC17','SW05 SW08 SW25','休息ミニゲーム方針/医療候補','睡眠/休息体力回復・時刻独立（マルチ）/疲労/受診予約/処置・待ち行列、回復の個体差','休息で他者時間飛ばし/連続回復乱用/無診断治癒拒否','生理状態・時間・サービス連結')
add('SW32','暮らし','autonomous-activity-session','LIFE01 LIFE14 WCF54','SW02 SW08 SW27 SW29 SW31','W139街区候補','24h/112日生活・勤務・買物・移動・休息、直接操作↔委任で実在庫/時刻一致','失敗を無視し予定終了、他者の所有や移動を創出拒否','意図→許可→移動→接触→結果の汎用行為')
# supply/world economy
add('SW33','社会経済','production-logistics-and-resilience','WCF35 WCF36 WCF57 WCF58','SW03 SW16 SW20 SW24 SW25','W139有限源/整数輸送候補','5国/街区、食料水/他品目・配送遅延/保管/リサイクル/不足と権利/備蓄・災害を保存','未契約輸入・二重取水/車両・輸送待ち即到着・廃棄消失拒否','複数資源フロー・予約・共有容量と頑健計画')
add('SW34','社会経済','traffic-demand-and-capacity','WCF37 WCF38 LIFE08','SW24 SW23 SW05','交通幾何候補','駅/道路/船/航空・時刻表、予約・積載・混雑/運休で経路/所要時間が実測変化','乗換不能・満員/貨客枠二重使用拒否','時間展開グラフ+個体交通量とLOD')
add('SW35','社会経済','organizations-and-governance','WCF30 WCF31 WCF32 WCF34 SOC05 SOC06 SOC12','SW04 SW03 SW07','組織・制度設計','組織作成・役職/選挙/規則・承認/権限・国地域制度改定の履歴と適用範囲','無権限投票/規則変更/旧制度消失拒否','版付き制度エンジン・権限グラフ')
add('SW36','社会経済','contract-and-dispute-procedure','SOC07 SOC14 WCF33 WCF54','SW03 SW04 SW35','契約/司法設計','雇用/売買/賃貸・変更/不履行→記録と証拠の相談/調停/司法手続、当事者/第三者の知識分離','架空証拠/無手続き処罰/秘密の全体共有拒否','状態付き契約と証拠手続の統合')
add('SW37','社会経済','market-credit-and-business','SOC08 SOC09 SOC10 WCF43','SW03 SW20 SW33 SW35','224事業原型、WORLD経済候補','売上/費用/需要/在庫/債務/賃金/投資・架空会社株債/合併と市場の整合。現実金融取引無し','無根拠通貨発行/企業資産複製・無供給売上拒否','複式台帳と需要供給モデル、制度差感度')
add('SW38','社会経済','fiscal-public-service-and-diplomacy','SOC11 SOC13 WCF56 WCF57 WCF58','SW35 SW36 SW37 SW34 SW33','WORLD財政/医療/移住候補','税収/借入/予算/公共施設人口容量/外交/条約/移住・供給経済変化を同会計で再生','収入無し公共資産増/権限無し移住・架空サービス容量拒否','地方財源/国際決済/資源・制度共通入力')
add('SW39','社会文化','civilization-history-and-population','WCF44 WCF45 WORLD02 WORLD03 WORLD05 WORLD06 WORLD15 WORLD22','SW10 SW16 SW05 SW07','WORLD66–99の国/人口候補','文明発祥/交流経路/歴史イベント→177地域・5億整数人口、家族/都市/居住/資源/文化整合','国境・文化で個体能力決め打ち、人口消失、因果/年代逆転拒否','因果歴史生成と地域需要制約、現実史コピーなし')
add('SW40','社会文化','language-and-communication','SOC02 SOC16 WCF47 WCF48 WCF53 WORLD23','SW04 SW30 SW35','架空言語/通信候補','自由発言/意図/音声・翻訳の表示と本人知識の分離、情報伝播・信頼/権限の結果','完全翻訳で本人即学習、未公開/未接触情報の全知拒否','多言語発話契約と情報伝播グラフ')
add('SW41','社会文化','culture-events-creative-rights','SOC15 WCF49 WCF50 WCF51 WCF52 WORLD24','SW35 SW30 SW37 SW02','ブランド・作品共通仕様','家庭・文化・行事・競技・作品の創作/保存/役割/利用権/設備/予約/実参加を整合','無断作品、会場容量超過、得点と実動作不一致拒否','ルール作成器・作品/イベント台帳')
add('SW42','社会文化','technology-diffusion-and-industry','WCF46 WORLD25','SW39 SW37 SW29 SW20','WORLD工業/技術史候補','研究→試作→教育→地域製造→流通、技術の存在と利用可能性を分離','世界中に同時普及/技能・設備無し生産拒否','技術成熟グラフと供給・学習の拡張')
add('SW43','基盤','simulation-extension-and-runtime-contract','WCF65 WCF67 WCF68 WCF69 WCF70','SW01 SW06 SW07 SW09','native-runtime/UI/lean-engineering候補（他担当）','新拡張/操作補助/LODでも世界事実、物理、品質を維持、別担当ゲーム実行とFPS/ユーザ確認','互換性壊れた拡張適用/画質改善で判定変更拒否','独立プラグイン契約、旧方式vs新方式同品質比較')
# add finer subjects whose broad world design headings not captured in ID table, as concrete work packages
add('SW44','土地自然','climate-source-and-supply-quality-gate','LAND09 LAND15 WCF18 WCF19','SW13 SW14 SW09 SW33','WORLD139 調達品質ゲート','凍結出典と水量/気候holdout/権利/供給容量を区別。未合格気候から容量採用しない','過湿で食料供給改善に見える候補を採用拒否','独立品質ゲート・保守頑健計画の統合')
add('SW45','社会経済','population-services-and-neighborhood-generation','WCF43 WCF56 WCF58','SW39 SW23 SW33 SW34 SW38','WORLD89–99行政・住居・教育・介護候補','住宅/世帯・職業/学校・医療/介護・店舗/文化施設・インフラ需要と実容量、地域間差を同人口で検証','人口や住戸/職員/設備が不足のまま稼働を合格扱い拒否','地域需要から有限施設・人材・交通の多資源配置')
add('SW46','基盤','information-disaster-recovery','WCF20 WCF58 WCF63','SW25 SW33 SW34 SW36 SW07','災害・地域供給候補','災害→供給遮断/避難/対応・復旧・報告の状態遷移、実職員と距離を再生','無人救助/物資複製/情報漏洩/復旧二重移動拒否','有限人材設備対応と復旧再生')
add('SW47','社会文化','brand-catalog-and-original-identity','WCF51 WCF52','SW37 SW41 SW20 SW28','224既存ブランド候補','メーカー/ブランド/作者/SKU/商品個体・権利・価格/評価/店の区別と原創性、未使用品へ同契約','現実ブランドの無断コピー/異なる品のSKU衝突拒否','オリジナル生成と来歴/商品台帳')
# detailed systemic decomposition: distinct functions require distinct acceptance evidence
add('SW48','土地自然','original-atlas-and-reference-derivation','WORLD04 WORLD26 WORLD27 WORLD28 WORLD29 WORLD30 WORLD46 WORLD47 WORLD48','SW10 SW11','R04候補/一次地理資料','7大陸・5大洋・3〜4主島と離島を元格子/縮尺/海路で検証、別の国・文化に原典対応','地球の海岸線逐語コピー/根拠無しの接続・国域消失拒否','参照幾何だけとLIVS独自生成の対照')
add('SW49','土地自然','tectonic-and-geomorphic-regionalization','WORLD31 WORLD32 WORLD36 WORLD37 WORLD38 WORLD39 WORLD40 WORLD41 WORLD42 WORLD43 WORLD44 WORLD45 WORLD49 WORLD50 WORLD51','SW11 SW12 SW13','各大陸地質設計','高山・海溝・地溝・高原・盆地・平野の地質因果と流域/切断を検証、最高8500/最深10500候補維持','局所修正で標高・地質と水系破壊拒否','地質ルールと自然な局所適応、断面比較')
add('SW50','土地自然','ocean-atmosphere-coupling','WORLD33 WORLD34 WORLD35 WORLD53 WORLD54 WORLD55 WORLD56 WORLD57 WORLD58','SW05 SW14 SW15','W138–139不合格気候候補','天体/海面/大気/地形の交換を数理保存し全独立気候地域・季節・水蒸気経路を成立','温度固定/水蒸気過飽和・熱量の隠れ補正で見た目だけ成立拒否','保存型新連成法と基準モデルを同外力比較')
add('SW51','土地自然','hydrologic-ecological-classification','WORLD52 WORLD59 WORLD60 WORLD61 WORLD62 WORLD63 WORLD64 WORLD65','SW13 SW16 SW17','W137水・生態/根域候補','逆勾配0、恒常湖/季節湖/湿地・氷床/露岩・土壌/植生・居住適地の因果と四季収支維持','湖水/氷床/根域を見た目でだけ補充、資源販売と生育不整合拒否','流域-根域-生態状態の同時変更比較')
add('SW52','社会文化','civilization-causal-history-builder','WORLD66 WORLD22','SW39 SW05 SW16 SW34','WORLD66–69歴史候補','17流域・交流と複数独立文明の歴史イベント、国域/都市/組織と世代関係の因果を再生成','過去イベントの無根拠複製、現在の国が古代にも存在拒否','歴史生成の逆向き整合と順向きシミュレーション')
add('SW53','社会経済','household-accounting-and-currency','HL-F78 HL-F101 HL-F106 HL-F107 HL-F108 HL-F109 HL-F110 HL-F111','SW03 SW35 SW37 SW38','WORLD75–77家計/通貨候補','個人/共同家計・残高・現金/口座/カード/架空両替・税/借入・所有を複式保存','残高不足でも支払い成立、両替端数/再送資産複製拒否','型付き通貨/権利と再送安全な会計')
add('SW54','暮らし','lifespan-development-and-care','HL-F48 HL-F49 HL-F50 HL-F51 HL-F67 HL-F68 HL-F69 HL-F70 HL-F72 HL-F73 HL-F74','SW08 SW29 SW31 SW07','ヒトリヴ人生設計','成長速度・栄養運動・年齢/疾病/障害・親/兄弟/介護・生物学的限界、死亡/記録/継承を検証','時間倍率で加齢一律・死亡で資産/記憶を無条件転写拒否','発達/生活履歴・生理/支援・社会役割の多時間尺度')
add('SW55','暮らし','appearance-care-and-customizer-state','HL-F22 HL-F52 HL-F53 HL-F54 HL-F55 HL-F56 HL-F57 HL-F58 HL-F59 HL-F60 HL-F61','SW27 SW20 SW19 SW41','美容・服設計（造形は別担当）','美容技能・髪/化粧/ネイル/服・手入れ/着用/設計図共有で生来状態と一時状態を区別','洗浄で生来特徴変更、存在しない衣装・道具・資材を生成拒否','編集結果と本人/店舗/時間/物品の因果契約')
add('SW56','暮らし','collaborative-intent-and-concurrency','HL-F45 HL-F46 HL-F47 HL-F62 HL-F63 HL-F64 HL-F65 HL-F66 HL-F93','SW02 SW08 SW03','実時間動作/省略設計','協力作業の役割/身体部位/注意資源、操作省略と割込みが実行結果/時刻/資源一致','同時に両手が必要な別行為/省略で事件無視・体験差の隠蔽拒否','複数主体・資源予約付き行為計画')
add('SW57','暮らし','personality-emotion-and-social-memory','HL-F71 HL-F80 HL-F81 HL-F82 HL-F84 HL-F85 HL-F86 HL-F87 HL-F88 HL-F94 HL-F95 HL-F96','SW30 SW04 SW40','人生・関係設計','内心/表出・複数感情・経験/個性/評判・非言語反応、相手観測でのみ理解と学習','感情値で全態度一律、他人の内心を全知、個人情報自動共有拒否','因果付き心理状態・認識信頼と選択')
add('SW58','暮らし','housing-family-and-career-decisions','HL-F75 HL-F76 HL-F77 HL-F79 HL-F83 HL-F89 HL-F90 HL-F102 HL-F103 HL-F104 HL-F105','SW29 SW30 SW53 SW45 SW34','世界職業・家族仕様','住居/同居/保育/教育/資格/応募/働き方/交渉と能力・資源・期限・体験の相互作用','学歴だけ実力MAX/入居容量超過・無許可雇用・選択の強制拒否','生活制約・個人目標と対人契約')
add('SW59','基盤','session-branch-and-admin-rights','HL-F91 HL-F92 HL-F97 HL-F98 HL-F99 HL-F100 HL-F112 HL-F113 HL-F114 HL-F115','SW07 SW08 SW43 SW35','ワールド設定/接続設計','ソロ分岐/複数開始/専用サーバー/オフライン/創作共有/世界設定合意/管理権限、元状態を保持','別世界資産混線・非管理者の巻戻し・同意無し設定改定拒否','世界ID・権限・時計と操作状態の隔離')
# exact decision traceability: every row with detailed ID gets covered or assigned to external/child lane
known=set(x['candidate_id'] for x in catalog)
for x in catalog:
 x['source_paths']=';'.join(dict.fromkeys(decisions[k]['path'] for k in x['source_ids'].split() if k in decisions))
 x['source_lines']=';'.join(f"{k}:{decisions[k]['line']}" for k in x['source_ids'].split() if k in decisions)
 x['quality_requirement']='全正例・負例・未使用対象・既存回帰・実ゲーム結果と独立レビュー合格。数値閾値を事前固定、未達/不明は未認定。'
 x['dependency_check']=';'.join(t for t in x['dependencies'].split() if t.startswith('SW') and t not in known)
 assert not x['dependency_check']
supplement={
 'WORLD67':'SW52','WORLD68':'SW05 SW52','WORLD69':'SW39 SW40','WORLD70':'SW39 SW48','WORLD71':'SW48','WORLD72':'SW39 SW45','WORLD73':'SW39 SW45','WORLD74':'SW42','WORLD75':'SW42 SW53','WORLD76':'SW53','WORLD77':'SW37 SW53','WORLD78':'SW47 SW37','WORLD79':'SW37 SW45','WORLD80':'SW35','WORLD81':'SW38 SW45','WORLD82':'SW38 SW53','WORLD83':'SW36 SW46','WORLD84':'SW35 SW38','WORLD85':'SW34','WORLD86':'SW25','WORLD87':'SW33 SW26','WORLD88':'SW51 SW23','WORLD89':'SW04 SW23','WORLD90':'SW42 SW33','WORLD91':'SW29 SW58','WORLD92':'SW54 SW39','WORLD93':'SW23 SW45','WORLD94':'SW29 SW45','WORLD95':'SW31 SW45','WORLD96':'SW28 SW45','WORLD97':'SW46 SW45','WORLD98':'SW40 SW25','WORLD99':'SW41 SW45'}
for x in catalog:
 extra=[k for k,v in supplement.items() if x['candidate_id'] in v.split() and k in decisions]
 if extra:x['source_ids']+=' '+' '.join(extra)
 x['source_paths']=';'.join(dict.fromkeys(decisions[k]['path'] for k in x['source_ids'].split() if k in decisions))
 x['source_lines']=';'.join(f"{k}:{decisions[k]['line']}" for k in x['source_ids'].split() if k in decisions)
coverage=[]
for key,d in decisions.items():
 if not re.match(r'^(LC|LAND|OBJ|LIFE|SOC|CONT|WCF|WORLD|HL-F)\d+',key):continue
 ids=[x['candidate_id'] for x in catalog if key in x['source_ids'].split()]
 coverage.append(dict(decision_id=key,source_path=d['path'],source_line=d['line'],candidate_ids=' '.join(ids),status='mapped' if ids else 'see supplementary mapping',decision=d['decision'],verification_direction=d['validation']))
def save(name,rows):
 with (P/name).open('w',newline='') as f:
  wr=csv.DictWriter(f,fieldnames=list(rows[0]));wr.writeheader();wr.writerows(rows)
save('catalog-world.csv',catalog);save('decision-coverage.csv',coverage)
(P/'source-manifest.json').write_text(json.dumps(sources,indent=2))
print(len(catalog),len(coverage),[x['decision_id'] for x in coverage if not x['candidate_ids']])
