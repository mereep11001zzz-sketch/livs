import json, pathlib, gzip, csv, hashlib
from collections import Counter
OUT=pathlib.Path(__file__).parent
LEDGER=pathlib.Path('/tmp/livs-w101-country/country-ledger.json.gz')
D=json.load(gzip.open(LEDGER)); r={x['country_id']:x for x in D['rows']}
east=json.load(open('/tmp/livs-w102-east/country-profiles-east.json'))['country_profiles']
west=json.load(open('/tmp/livs-w102-west/profiles.json'))['profiles']
profiles={p['country_id']:p for p in east+west}
countries=['N15','N18','N21','N25','N28']
rows=[]
def R(cid,key,cat,obj,org,url,visual,design,need,kind='official_reference_page',related=None):
    rows.append({'country_id':cid,'target_key':key,'category':cat,'reference_name':obj,'publisher':org,'official_source_url':url,'source_status':'web_search_source_returned_and_matched_reference','visual_inspection_target':visual,'livs_original_adaptation':design,'physical_validation_needed':need,'reference_kind':kind,'related_target':related,'adopted':False,'assets_downloaded':False,'runtime_id':None})
# Independent named urban examples, one for each W102 hub; rural aggregates are deliberately not treated as villages.
R('N15','N15-U01','urban_street','Cairo: Al-Mu’izz Street','Egypt Ministry of Tourism and Antiquities','https://egymonuments.gov.eg/en/archaeological-sites/al-muizz-street/','古い路地の間口・陰影・歩行スケール・商業と歴史建築の共存。現代の混合用途は別途住宅街も比較','マルザーンの都市圏では歴史建築から現代集合住宅・水辺市場まで独自の歴史を作る。固有の門・宗教建築は借りない','寸法、歴史的用途と現代用途、歩行交通量、日射・通風、保存権')
R('N15','N15-U02','urban_street','Aswan: Nile urban context','Egypt Tourism Authority / Experience Egypt','https://www.experienceegypt.eg/en/city/9/aswan-abu-simbel','河岸の市街・道路と舟の接続・砂色地表との境目。観光写真は居住域の代表でない','デルアスの水利用と集荷を川の実流量・温湿度・需要に合わせて配置。アスワンの街区・記念物を写さない','河岸高低差・流量・水利用・船着場成立・居住区')
R('N15','N15-U03','urban_street','Alexandria coastal city','Egypt Tourism Authority','https://www.experienceegypt.eg/en/city/27/alexandria','沿岸の都市の水辺・通り・商住建物・港の背後地を観察','サンドゥラは沿岸候補、定期航路や港の位置未決。沿岸商業・整備工房を配置可能か調べる','潮位・風・海岸地形、港の水深・航行・背後地交通')
R('N15','R-N15','rural_landscape','Aswan Nubia and Nile settlements','Egypt Tourism Authority','https://www.experienceegypt.eg/en/city/9/aswan-abu-simbel','集落と河岸・乾燥地の境界、日射回避、生活路を確認。実文化の図様や聖地は利用しない','非都市集約を水源・灌漑・農地・通学・医療距離ごとに分ける','集落数、水利権・収量・土地権・熱環境')
R('N18','N18-U01','urban_street','Kinshasa urban transformation / public realm','World Bank project partner','https://www.worldbank.org/en/news/feature/2026/05/07/kinshasa-urban-transformation-and-jobs-program-democratic-republic-of-congo-drc-interview-with-hyunji-lee','河畔の都市区画、街路と雇用の接続。計画資料は現地全体像や実完成写真ではない','モンデラの現代商住・木工・創作・水辺を地形と供給網に接続。大型都市の多様性を保持','街区と市場、排水、物流、住宅形態の現地観察・現代写真')
R('N18','N18-U02','urban_street','DRC Banana Deep-Water Port development','DP World (operator / project primary source)','https://www.dpworld.com/en/news/dp-worlds-deep-water-port-project-in-the-democratic-republic-of-congo-moves-forward','港湾施設の開発方針と陸海の貨物受渡。完成済み港と誤認しない','センバリの候補港・住宅・卸売の分離。位置や設計・運営法人は別','水深、航行、貨物荷役面積、港への実道路、住宅安全')
R('N18','N18-U03','urban_street','Brazzaville Soukissa market / Ouenze market reconstruction plan','World Bank project document','https://documents1.worldbank.org/curated/en/880371591167163360/pdf/Notice-d-Impact-Environnemental-et-Social-Relative-aux-Travaux-de-Reconstruction-du-March%C3%A9-Domanial-de-Soukissa-%C3%A0-Ou%C3%A9nz%C3%A9-Brazzaville.pdf#page=56','市場計画・周辺街路・管理と地区生活のつながり。計画資料として使用','ムロンバの行政中心と市場・地域窓口・現代居住環境を独自に作る','計画状態、街路断面、排水、施設容量、行政へのアクセス')
R('N18','N18-U04','urban_street','Yangambi biosphere reserve / Kisangani region','UNESCO MAB','https://www.unesco.org/en/mab/yangambi?hub=66369','熱帯林・水域・研究や集落周辺の土地利用。市街地写真とは別','クヤンバの教育・調査・補給を森林と河川から接続する。研究地と街路詳細は未取得','森林保全・研究設備・道路・都市街区の別資料')
R('N18','N18-U05','urban_street','Congo River transport between Kinshasa and Brazzaville (trade facilitation study)','World Bank trade facilitation study','https://documents1.worldbank.org/curated/en/684111495448714514/pdf/WP-TradeFacilitationEnglishmainweb-PUBLIC.pdf#page=43','河川接続と物資受渡の境界・流通の手続き。街路詳細資料は未取得','ネンブレの河川と陸路接続・加工供給、複数経路・自治圏の権利を設計','水深・流量、陸路・橋/船、卸売市場、街路詳細')
R('N18','R-N18','rural_landscape','Congo Basin / Yangambi forest region','UNESCO MAB','https://www.unesco.org/en/mab/yangambi?hub=66369','森の縁・水域・集落と保全研究、気候と食・木材の違い','単一起源・森林集落の画一化を避け、都市近郊・自然・農地・共同管理を独立に生成','農地・資源権・再生速度・集落形態・交通供給・現代住宅')
R('N21','N21-U01','urban_street','Chicago Riverwalk and Loop','Choose Chicago (destination authority)','https://www.choosechicago.com/articles/free-and-cheap/chicago-riverwalk/','多層的な沿岸歩道・水面と街路の高低差、橋・施設・市街地','リバーヘイヴンの河川公共空間と商業、海港側の貨物流は別に設計。高低差・街路網はLIVS固有','河川幅、堤防、水位、接地と歩行ルート、洪水対策')
R('N21','N21-U02','urban_street','Seattle Waterfront / Pike and Pine streets','City of Seattle','https://citylink.seattle.gov/waterfront/projects/pike-pine','坂/道路/歩行者・港側の連結、港湾空間と日常市街の境界','ウェストミアの物流と研究・住宅の動線を独自勾配・交通に合わせる','港背後地・斜度・歩道・運行・土地用途')
R('N21','N21-U03','urban_street','Washington D.C. city neighbourhoods and public buildings','Visit The USA (destination authority)','https://www.visittheusa.com/destinations/washington-dc/','行政街区と住宅・公園・博物館・地域商業の距離関係','フェアリッジに独自の議会・公共窓口・広場、観光記念碑・議事堂の意匠と地理は借りない','行政施設定員、窓口営業時間、土地・権利・市内交通')
R('N21','N21-U04','urban_street','Port Houston / business and logistics centre','Greater Houston Partnership','https://www.houston.org/why-houston/international-business/','卸売・物流・産業と居住の機能分離・接続。街路写真の不足は別資料','グレンフォードの内陸集荷と食品加工に貨物動線を取り入れる。海港そのものは置かない','内陸施設容量、貨物車・騒音・道路と歩行')
R('N21','N21-U05','urban_street','Denver downtown and adjoining rural landscape','Visit The USA','https://www.visittheusa.com/destinations/colorado/denver/?no_geo_redirect=true','内陸都市の店舗・住区・交通、都市から自然への距離','ノースフィールドに農機工房、郊外住宅、市街地から農業への通勤と配送','街路断面、農地、道路輸送、整備設備')
R('N21','N21-U06','urban_street','Portland, Oregon neighbourhoods','Visit The USA','https://www.visittheusa.com/destinations/oregon/portland/','低中層商住と公園、地域飲食・市場、歩行と交通','ウィンドショアに沿岸の小規模商店と日常徒歩を置く条件だけ借りる','内陸/沿岸差、沿岸交通、商住の実寸')
R('N21','N21-U07','urban_street','Minneapolis cultural and natural urban environment','Visit The USA','https://www.visittheusa.com/destinations/minnesota/minneapolis/','大都市圏の公共空間・創作・水辺・移動、住環境の地域差','ハートグレインの大規模住区と公共交通、教育・創作を独自の街区構造で','都市交通容量、用途、住宅タイプ、気候')
R('N21','N21-U08','urban_street','Pittsburgh Regional Transit Inclines','Pittsburgh Regional Transit (operator)','https://www.rideprt.org/services/riding-the-inclines','中小区画・高低差と交通の結合を観察。対象は交通資料で街区全景未取得','イーストワードで実地形と越境権に合う機能のみ候補化。斜面交通が成立しないなら使わない','高低差、経路・越境権、街路、交通の代替')
R('N21','R-N21','rural_landscape','Great Plains Spring Creek Prairie restoration','Audubon (site project manager)','https://www.audubon.org/great-plains/news/spring-creek-prairie-restoration','草地と自然管理、都市・農地との生態的境界','平原を一律農村にせず、農地/牧草/保全/自然/集落の実分布を保持','土地利用、雨量、収量、植生、生態と権利')
R('N25','N25-U01','urban_street','Historic centre of Cusco','Peru Travel (PROMPERÚ)','https://www.peru.travel/attractions/historic-center-of-cusco','高地の歩行路・市場・住宅の歴史的構築、広場と坂の接続','アヤルコの旧市街と現代住宅・行政・教育を混在させる。宗教建築・遺跡を模写しない','実標高、街路幅、壁・排水、歩行条件、歴史制度')
R('N25','N25-U02','urban_street','Quito La Ronda route','Visit Quito (city tourism)','https://visitquito.ec/city-routes/?ruta=ronda','地域商店、住宅の間口、起伏、歩行者動線、時間帯ごとの用途','テリナの教育・市場・徒歩生活を独自の町並みへ','路面斜度、現代住宅形態・建物内用途、商業と交通')
R('N25','N25-U03','urban_street','Arequipa / Mirador de Yanahuara','Peru Travel','https://www.peru.travel/es/atractivos/mirador-de-yanahuara','地形に対応する都市の展望と建材、通りと敷地の高低差','セルナクの工房・地質調査・輸送に地形適応を取り入れる。白い固有アーチ等を複製しない','建材・斜度・工房・市場・気候条件')
R('N25','R-N25','rural_landscape','Peru Wasiymi rural housing / regional building materials','Peru Ministry of Housing','https://www.gob.pe/institucion/vivienda/noticias/1129115-ministerio-de-vivienda-utiliza-3-tipos-de-materiales-en-la-construccion-de-casitas-rurales-wasiymi-de-acuerdo-a-cada-region','地域別の材料・寒暖差・集落の住宅、建物と生活の接続','R-N25は複数の谷と集落。地形、水利・熱環境・実資源量に応じて造形と機能を変える','地形、建材、断熱、居住人口、学校/医療距離')
R('N28','N28-U01','urban_street','Melbourne laneways and local shops','Tourism Australia','https://www.australia.com/ja-jp/places/melbourne-and-surrounds/best-laneway-secrets.html','細街路、店先、公共空間と高層街の組合せ','メロウベイの商業と電力設備技術の都市に、人の集まる小街路を共存。看板や街路を写さない','道路幅、歩行、店舗用途、物流区画・日照')
R('N28','N28-U02','urban_street','Fremantle historic port town','Tourism Australia','https://www.australia.com/en/places/perth-and-surrounds/guide-to-fremantle.html','港と住宅・店舗の距離、旧市街、低層建物と沿岸産業','サンドウェイの物資調達・加工と生活を港湾候補から検証','港、貨物、住宅、公園、配水とアクセス')
R('N28','N28-U03','urban_street','Brisbane neighbourhoods','Tourism Australia','https://www.australia.com/en/places/brisbane-and-surrounds/suburb-guide.html','北東沿岸気候の都市住区・公園・水域へのアクセス','レッドメアで研究・地域教育・生活と水環境の接続を作る。都市実位置と河川/気候は別','水源、緯度・気候、住区密度、研究施設')
R('N28','N28-U04','urban_street','Hobart Salamanca Place / Salamanca Market','Tourism Australia','https://www.australia.com/en/places/hobart-and-surrounds/shopping-in-hobart.html','沿岸の地域市場・工芸・創作の拠点と歴史的商業街','シルヴァコーストの自然・地元商店・余暇を独自材料と創作史でつなぐ。島形状は借りない','海岸線、気候、観光供給、商業実建物')
R('N28','N28-U05','urban_street','Adelaide suburb guide','Tourism Australia','https://www.australia.com/en/places/adelaide-and-surrounds/suburb-guide.html','広域住宅・沿岸・市場・地域産業と生活圏の差','オークフロントで食品加工・市場・住宅、道路/設備と保管を独自設計','食料供給、物流、住区の気候、住宅実寸')
R('N28','N28-U06','urban_street','Canberra neighbourhoods (Civic / Acton)','Canberra destination authority','https://canberra.com.au/study/student-guide/getting-to-know-canberras-neighbourhoods','行政都市の複数生活圏・教育・住宅・公共空間','グレイウォルドの行政・教育と日常生活を経済拠点と分離。固有の都市配置や議会建築は借りない','行政役割・街区・アクセス・施設容量')
R('N28','N28-U07','urban_street','Newcastle coastal city','Tourism Australia','https://www.australia.com/en/places/sydney-and-surrounds/guide-to-newcastle.html','沿岸街区・産業背景・地域の住宅・余暇と生活','ルーンサイドの地域産業と供給を候補化、雨依存なしのW73文脈は実水量に置換しない','供給水源、港、住宅・産業設備と交通')
R('N28','R-N28','rural_landscape','Western Australia integrated water supply scheme','Water Corporation','https://www.watercorporation.com.au/Our-water/Perths-water-supply/Integrated-water-supply-scheme','広域配水・複数水源と乾燥地の生活接続、設備の地理的関係','乾燥内陸を単一鉱区にせず地域水収支、農村・保全・住居・供給網を分ける','供給容量、取水権、地形・電力、配管・保守')
# Building and daily life reference examples: common category coverage for each country.
# Rows offer source-page links and specified visual inspection targets; no images copied.
details={
'N15':[
('transport','Cairo Metro Line 1','National Authority for Tunnels','https://www.nat.gov.eg/LocationActivity.aspx?id=79','鉄道駅の役割、地上/地下・改札、交通モード接続','マルザーンの地下・地上路線を人口・地形・費用に合わせ設計。路線図を転写しない','輸送能力、駅の床/階段・ホーム・運賃・発車'),
('housing','Egypt Green Social Housing','World Bank project partner','https://www.worldbank.org/en/news/feature/2022/09/21/egypt-s-green-social-housing-supports-climate-efforts-and-improves-quality-of-life-for-citizens','乾燥地域の集合住宅の中庭・外壁・開口・住戸と都市設備の関係','地域建材・暑熱、給水・電力、家賃・入居権をLIVSで個別化','住戸実寸・材質・断熱、給排水、容量'),
('school','Egypt inclusive classroom / A School Where Every Child Belongs','UNICEF Egypt with Ministry of Education','https://www.unicef.org/egypt/stories/school-where-every-child-belongs','教室・机・動線、個別学習支援の空間、授業の利用','多言語教育、教員、児童、身体差・施設アクセスを実データに接続','室内寸法・定員・設備、学校権限・学習履歴'),
('clinic','Egypt child-friendly primary health care unit','UNICEF Tokyo','https://www.unicef.org/tokyo/stories/2016/Oct-21','受付・診察・地域医療の利用動線、待合と清潔水。写真から寸法は推定しない','地域診療、本人の言語情報と予約、薬・専門紹介はLIVS独自','スタッフ/診療室/設備/薬・診療権限、運用容量'),
('shop','Khan al-Khalili / Al-Mu’izz Street','Egypt Ministry of Tourism and Antiquities','https://egymonuments.gov.eg/en/archaeological-sites/al-muizz-street/','路地の店舗開口、陳列・通路と商業用途、日陰','地元市場と個店を別会社として生成し商品、材料、在庫・買物を結ぶ。店名・意匠は独自','実品揃え、店舗寸法、在庫・流通・通路'),
('workplace','HCWW water treatment / service management','Holding Company for Water and Wastewater','https://www.hcww.com.eg/about-the-holding-company-for-water-and-wastewater','浄水・配水管理の現場区画、職務と設備の役割、保守動線（詳細図不足）','別設備・部材・職種、保守費用、供給・損失と設備IDを結ぶ','水質、水量・水頭・部材実寸・安全許可、労働'),
('public_space','Tahrir Square','Cairo Governorate','https://cairo.gov.eg/en/culture/cairo-history/cairo-squares/tahrir-square/','都心広場と交通、歩行者と建物のアクセス、歴史的広場の機能','独自の水辺広場と都市イベント・行政動線、文化的象徴を作る。固有広場を模写しない','道路・横断・広場容量・気候・催事'),
('culture_life','Aswan / Alexandria / Cairo cultural urban diversity','Egypt Tourism Authority','https://www.experienceegypt.eg/en/city/1/d','異なる時代・地域の都市と商住、公共文化の比較','地域の異なる生活史・食・言語・宗教は個人に独立、実在建築や固有儀礼はコピーしない','食・衣料・家庭・行事について地域別資料と構造データ')],
'N18':[
('transport','Kinshasa urban transformation transport / public services','World Bank project partner','https://www.worldbank.org/en/news/feature/2026/05/07/kinshasa-urban-transformation-and-jobs-program-democratic-republic-of-congo-drc-interview-with-hyunji-lee','舗装・排水・道路と徒歩の接続を検討。計画と実施工は分離','独自の流域都市で道路、船、歩行の成立条件と容量。旧資料をそのまま現状としない','河川・道路・港の実測、運行容量・権限、車両資料'),
('housing','Urban housing and settlement conditions in DRC','UN-Habitat','https://unhabitat.org/sites/default/files/2023/07/drc_country_brief_fr.pdf#page=6','住宅・住宅不足・都市形成の文脈、現地画像が不足するなら追加調査','現代集合住宅・多様な戸建・低層住宅、水辺の排水と住居を多様化。貧困環境だけを国の代表としない','現代住宅外観/平面・素材・個別熱湿度・権利。国別の独立した住宅類型資料不足'),
('school','Lunyenga Primary School / Building schools together with communities','UNICEF DRC','https://www.unicef.org/drcongo/en/recits/building-schools-together-with-communities','教室、通学・地域と学校の維持管理。画像は授業・建物を別視点で確認','学区・学校容量・教員・衛生、水道、地域住居、学校の維持を結ぶ','教室寸法、通学路、学校備品、衛生・定員'),
('clinic','Health centres with water access','UNICEF DRC','https://www.unicef.org/drcongo/en/stories/making-water-available-healthcare-centres','診療と手洗い・給水・清潔区域の接続、地域アクセス','地域の医療設備、専門紹介、診療権限、供給停止時の対応を独自設計','診察/待合面積・医療水質・設備・職員・容量'),
('shop','Soukissa market reconstruction in Ouenze, Brazzaville','World Bank project document','https://documents1.worldbank.org/curated/en/880371591167163360/pdf/Notice-d-Impact-Environnemental-et-Social-Relative-aux-Travaux-de-Reconstruction-du-March%C3%A9-Domanial-de-Soukissa-%C3%A0-Ou%C3%A9nz%C3%A9-Brazzaville.pdf#page=56','屋内外市場の機能、商店区画・衛生・取引・荷役管理。計画資料','ムヴァリに市場、現代店舗、流通が共存。固有市場の図面・位置は不使用','現代店舗資料、衛生、貨物、商品収支・出店契約'),
('workplace','Congo Basin Forest Economies Program','World Bank project partner','https://www.worldbank.org/en/programs/congo-basin-forests/overview','森林から加工・技能・保全・地域の雇用。特定の家具工場画像は別途調査','地域の権利と伐採・再生を守る独自の木工・修理・循環工程、現代製造/デジタル職も設計','加工設備・木材物性・工具・職業、森林権限/資源履歴'),
('public_space','Kinshasa creative city / musical culture','UNESCO Creative Cities Network','https://www.unesco.org/en/creative-cities/kinshasa','地域の創作公共活動と交流の機能、音楽・芸術会場の役割。個別会場画像は未取得','展示・公演・練習・地域交流を独自作品と空間にする。既存旋律、舞踊・衣装を転載しない','会場外観/室内/容量、音響・権利・イベント成立条件'),
('culture_life','Brazzaville cultural/creative programs, 2021 report','UNESCO published municipal monitoring report','https://www.unesco.org/sites/default/files/medias/fichiers/2025/02/Brazzaville_Monitoring_Report_2021.pdf#page=4','都市文化の主体と制度・交流、地域活動の記録','個体ごとの言語・現代の趣味/生活、個別創作・文化交流を生成。国の文化を一括りにしない','現代居住、商店、学校、衣料・食・家庭、独立した地域資料')],
'N21':[
('transport','WMATA New Rider Guide / Washington D.C. Metro','Washington Metropolitan Area Transit Authority','https://www.wmata.com/ride/guides/new-riders.html?alerts-widget-next-train-all=C04','運賃支払、案内、駅と交通モードの利用者動線','共通操作・予約・乗降判定をフェアリッジで。LIVSの実路線に合わせる','改札・ホーム寸法、車両、ダイヤ、アクセシビリティ'),
('housing','New Hope Housing Avenue C fact sheet','City of Houston Housing Department','https://houstontx.gov/housing/multifamily/fact-sheets/New_Hope_Housing_Ave_C-052726.pdf#page=1','集合住宅と地上公共/居住スペース、周辺敷地。単独事例で住宅全体を代表しない','居住権、家賃、間取り・住戸数と生活物資を独自化','建築実寸、室内、住区の他類型、設備容量'),
('school','Alief Bissonnet Campus Houston City College','Houston City College','https://www.hccs.edu/about-us/campus-locations/alief-bissonnet-campus/','地域教育施設の入り口・用途・コースの利用動線','地元技能舎・教育枠・本人の資格/学習と連動。キャンパス形状は不使用','教室・実習設備・定員、教師・資格・経路'),
('clinic','Kaiser Skyline Medical Offices (Denver)','Kaiser Permanente','https://healthy.kaiserpermanente.org/colorado/facilities/skyline-medical-offices-100514','診療施設情報、アクセス、複数部門と受付の役割。詳細画像不足なら別','病院・診療所・専門紹介、本人の健康・保険・予約を独自設定','診療室数、設備、備品、独自料金と権利'),
('shop','Lancaster Central Market d4192-1','USDA Agricultural Research Service (photo page)','https://www.ars.usda.gov/oc/images/photos/sep19/d4192-1/','食品売場の陳列と買い手の動線、実物販売形態','地元市場を量り売り・商品・在庫の機能から構築、写真は転載しない','食品の実寸、陳列・保冷、価格・決済・補充'),
('workplace','Port Houston Bayport Container Terminal','Port Houston (operator)','https://porthouston.com/infrastructure/facilities-capabilities/bayport-container-terminal/crane-cameras/','貨物ターミナルの荷役・交通分離・設備の見え方、カメラの現状は確認しない','リバーヘイヴンの港の成立には水深・経路・設備・作業員が必要。具体配置・実港の写真は不使用','貨物寸法と数量・港の水深、荷役・時間・貨運権限'),
('public_space','Discovery Green, Brown Foundation Promenade','Discovery Green park operator','https://www.discoverygreen.com/location/brown-foundation-promenade/','都市公園の遊歩路・接続・休息・公共アートを観察','リヴの歩行・イベント・休息・植物管理に連動、既存彫刻はコピーしない','歩道・公園設備・植生・会場容量・天候'),
('culture_life','North American cuisine and community voices','Visit The USA destination authority','https://www.visittheusa.com/trip/where-to-try-native-american-cuisine-in-the-usa/','多様な地域生産と生活史・地域料理の役割','食・言語・先住地域と移住者の歴史を独立して扱う。固有の文化・作品を表面的に置換しない','食材・調理・家族・地域文化の資料、各個人の多様性')],
'N25':[
('transport','PeruRail Expedition / Tourist Train Services','PeruRail (operator)','https://www.perurail.com/train-services/','乗車・車内の座席、行程・山地観光と交通、利用目的の差','ケルナヤでは地元便と地域体験を分け実地形・装置・ダイヤ・契約で成立。車体・内装の転載なし','勾配、鉄道曲線・ホーム・車両・予約と権利'),
('housing','Wasiymi regional rural house material examples','Peru Ministry of Housing','https://www.gob.pe/institucion/vivienda/noticias/1129115-ministerio-de-vivienda-utiliza-3-tipos-de-materiales-en-la-construccion-de-casitas-rurales-wasiymi-de-acuerdo-a-cada-region','地域に応じた住宅材料・温熱環境・室内外の形状','谷と高地で構造・壁・断熱・日照・家庭の違いを個別に作る','平面/実寸・素材・施工・設備、都市住戸の追加参照'),
('school','Peru technical higher education course catalogue','Peru Ministry of Education','https://minedu.gob.pe/superiortecnologica/catalogo-nacional-oferta-formativa.php','教育コース・実習/技能の機能。具体校舎の画像・教室寸法は資料不足','テリナ技能舎の職業訓練と地域の加工・修理、設備職。制度名・校名は独自','現地校舎画像・学校設備・実習場・教員・容量'),
('clinic','Huaro health post in Cusco','Peru Ministry of Health','https://www.gob.pe/institucion/minsa/noticias/1249557-cusco-puesto-de-salud-del-distrito-de-huaro-beneficiara-a-mas-de-5000-pobladores','地域診療拠点の建物、周辺アクセスと医療供給の機能','谷間の医療拠点の診察・予防・給水・保健、住民の移動を独自化','温熱・診療設備・実人材・薬・病院まで実経路'),
('shop','Cusco San Pedro Market','Peru Travel (PROMPERÚ)','https://www.peru.travel/attractions/san-pedro-market','地域食材・工芸・対面販売、陳列/歩行と屋根・設備','アヤルコ市場に独自食材・地域製品を設計、屋台・店名・意匠は独自','収量・輸入・陳列寸法・衛生・取引/決済'),
('workplace','PeruRail Cargo rail and bimodal transportation','PeruRail (operator)','https://www.perurail.com/cargo/','荷物・輸送・物流・労働の分担、現地の線路・車両画像は比較だけ','セルナクの加工と集荷・輸送業務に、積荷状態・労働・時間を連動','地形・貨物・量・輸送容量、保守・安全・権利'),
('public_space','Historic centre of Cusco city tour','Peru Travel','https://www.peru.travel/experiences/city-tour-in-cusco-s-historic-center','広場・歩行路・商業・観光と日常が共存。遺跡や建物固有の造形は不使用','アヤルコの広場・地域催事・市場、現代交通をオリジナルに','広場寸法、段差、地元用途と観光容量、交通'),
('culture_life','Andean cuisine','Peru Travel (PROMPERÚ)','https://www.peru.travel/gastronomy/en/peruvian-cuisine/andean-cuisine.html','高地の食材、保存・調理、地域文化の比較','食材種と成長・輸送・単位、独自の献立と本人の好み。実料理の商標・文化固有表現は借りない','作物供給、温度・調理・食習慣、家庭別需要')],
'N28':[
('transport','Brisbane: getting around','Tourism Australia','https://www.australia.com/en/places/brisbane-and-surrounds/getting-around-brisbane.html','船・鉄道・バス・徒歩等の接続と利用者の行動','LIVS地域の実距離・給水・交通条件・車両・運行を作る。路線図を写さない','停留場、船着場・道路/車両寸法・運行'),
('housing','Richmond Big Housing Build community update','Homes Victoria government project','https://www.homes.vic.gov.au/sites/default/files/2025-10/Richmond%20-%20Community%20Update%20%E2%80%93%20October%202025.pdf#page=1','住宅開発と地域コミュニティ・外部空間、計画段階と完成を区別','沿岸住宅・乾燥内陸住宅を別設計、住宅利用権・共同住宅と自然条件を関連','平面/外観/素材・電力水道接続・住戸容量・実権利'),
('school','TAFE NSW Ingleburn Campus / Macarthur Building Industry Skills Centre','TAFE NSW (education provider)','https://www.tafensw.edu.au/locations/ingleburn','職業教育・建設技能訓練施設、実習場・教室の役割','設備整備・水利・電力技術職と地域教育を接続、建物・教材・課程名を独自に','工具・実習場寸法、受講条件、定員・講師'),
('clinic','Marree Community Health Service launch','Royal Flying Doctor Service (provider)','https://www.flyingdoctor.org.au/sant/news/marree-community-health-service-official-launch/','遠隔地医療と地域のアクセス・サービス機能','内陸地域の診療/移動医療候補を地域人口・距離・予約・設備に従って設計','車両/施設、診療備品、職員体制、移動経路'),
('shop','Salamanca Market / Hobart shopping','Tourism Australia','https://www.australia.com/en/places/hobart-and-surrounds/shopping-in-hobart.html','地域工芸・食品・店舗・屋外市場の連動、陳列と歩行','シルヴァコーストで独自の商品・市場を実店舗と商品個体に接続','商品・什器実寸、場所、取引・生産者・在庫'),
('workplace','Southern Seawater Desalination Plant','Water Corporation','https://www.watercorporation.com.au/Our-water/Desalination/Southern-Seawater-Desalination-Plant','供給施設の水源、役割と設備区画の比較。内部仕様の実測・設計は禁止ではなく未取得','オルメイラの水設備・電力・供給網を同じ世界水収支から独自生成。容量を実例から転写しない','水源、消費電力、設備容量/材質、保守担当、土地権'),
('public_space','Melbourne museums, galleries and theatres','Tourism Australia','https://www.australia.com/en-us/places/melbourne-and-surrounds/best-museums-art-galleries-and-theatres.html','都市芸術の会場・広場・日常的文化施設、入口と利用動線','公共文化施設の作品・展示・公演、街区との接続を独自化。作品・建築意匠は不使用','会場図、席/動線、イベント運営・著作権、実容量'),
('culture_life','Perth guide / neighbourhoods and regional cultural custodians','Tourism Australia','https://www.australia.com/en/places/perth-and-surrounds/guide-to-perth.html','沿岸生活の自然・都市・多様な文化史。実先住社会の権利を尊重','個人や地域の歴史を具体化し、土地・移住・創作・季節イベントに接続。固有文化のデザインや儀礼をコピーしない','地域言語・家庭・食・衣服、史的裏づけと独立した創作根拠')]
}
for cid,items in details.items():
 for cat,obj,org,url,visual,adapt,need in items:
    R(cid,f"{cid}-{cat}",cat,obj,org,url,visual,adapt,need)
# Each of 11 W78 organisation/brand seeds receives a precise product or service page.
branditems={
'N15':[
('G21','Grundfos CR vertical multistage pump range','Grundfos official training product page','https://www.grundfos.com/us/learn/ecademy/all-courses/cr-pumps-for-industry/introducing-the-cr-pump-range','ポンプ部品群・接続、役割と保守。デンマーク発の機能教材でエジプト製とはしない。','Adelm Flowは独自の青系外装・連結モジュール・配管ポート・識別票、実圧/流量・交換部品を設計。実例の機構外寸・外観・商標・性能値を流用しない','装置の実寸、流量/圧力/電力・材質・交換条件、製造・安全'),
('D-N15','HCWW Customer Services hotline','HCWW official service','https://www.hcww.com.eg/customer-services','市民の相談・給水事業者のサービス、修理案件と連絡','マルザーン水管理は、水設備修理・供給に独自の受付番号、担当・保守権限・予約・機材・部品を結ぶ。実番号125やUI不使用','受付、担当、出張経路、修理工程、費用、供給停止と復帰時の記録')],
'N18':[
('D-N18','IKEA IVAR shelf unit, pine','IKEA official product page','https://www.ikea.com/us/en/p/ivar-shelf-unit-pine-00522330/','木製棚の部品・棚段変更、接合、材質・利用。スウェーデン系機能参照でコンゴ固有文化ではない','モンデラ木材工房の家具はLIVS産木材・独自の接合と脚/仕切り、自然木色と独自ブランド識別、修理部品/所有・再生規則。商品外形や組立説明は複製しない','木材物性、実体寸法、支持荷重、組立の工具、採取権・家具原価・供給')],
'N21':[
('G02','Surface Laptop for Business 7th Edition','Microsoft Store official product page','https://www.microsoft.com/en-us/d/surface-laptop-for-business-copilot-pc/8tkcbz02bdvk','情報機器の筐体・入出力・ソフト役割・仕事との連動。ノート機の例でNexvell Deskの型を確定しない','Nexvell DeskのLIVS端末は独自外寸、部品互換、独自OS/業務支援、UI・電力・ネット/保守。ロゴ・機種名・画面・形状の模写なし','部品・実寸・質量、ソフト権限、電力/通信、家計・購入・故障'),
('G05','Ford Maverick XL hybrid truck','Ford official model details','https://www.ford.com/trucks/maverick/2026/models/xl/cmp-compare-1/','実用車の乗員と荷物、車体の支持・動力方式。参照は小型トラックで実輸送用例の一つ','Aureliq Harrowの家庭用実用車は独自の乗車位置・外装、荷室・重量配分、駆動とエネルギー、整備条件。Ford形状・グリル・モデル値を使わない','車体と部品実寸、車輪、重量・慣性・操作・安全・ライセンス'),
('G26','Walmart Pickup and Delivery','Walmart official service','https://www.walmart.com/help/article/pickup-and-delivery/d0d02a5f54e54592930f110aaf6a2f50','店頭・受取・配送・発注の違い、商品在庫の更新、売場とスタッフ役割','Oakridge Marketの独自レイアウト、商品カテゴリ・供給網・在庫・決済、本人の購入方法切替。実アプリ画面、店名・ロゴなし','店舗形状、商品/棚・補充、決済、受渡・配送能力、顧客の予定'),
('G30','Nike Everyday Playground 8P Basketball (Size 7)','NIKE official product page','https://www.nike.com/t/everyday-playground-8p-basketball-size-7-Z7zgNK','球の表面、材質・グリップと競技用具の仕様。実製品の正式規格そのものは採用しない','BERIC Courtの独自競技球と用品。LIVS公式競技規則で質量・直径・反発・摩擦・色柄を設計、Nikeの意匠/名称使用なし','独自競技ルール、ボール実寸、接触・反発・摩耗、生成器と会社在庫'),
('D-N21','John Deere AUC17129 Home Maintenance Kit','John Deere official product page','https://shop.deere.com/us/product/AUC17129%3A-Home-Maintenance-Kit/p/AUC17129','保守部品のまとめ方・型番互換性と交換用品。工具・個別の農機部品の外観は別研究','Riverhaven Worksの独自交換部品セットは適合表、原材料、工具、修理技能と作業時間、所有・在庫を接続。実品番や形状不使用','部品/機械寸法公差、互換性、使用条件、整備工程、安全')],
'N25':[
('D-N25','Casa Andina Standard Cusco Catedral','Casa Andina official accommodation page','https://www.casa-andina.com/en/destinations/cusco/hotels/casa-andina-standard-cusco-catedral','客室、共用施設・予約と利用者の旅程、宿泊・飲食のサービス','Ayarco Travel Services（アヤルコ旅商）は独自宿泊タイプ/家具・部屋数、料金、設備、本人予約・チェックイン、地域交通・飲食まで連動。実ホテルの間取り・内装・名前は借りない','部屋・家具寸法、スタッフ、食事、清掃・鍵、設備容量、予約・料金')],
'N28':[
('G20','Aggreko 90 kVA Battery Storage','Aggreko AU official product page','https://www.aggreko.com/en-au/products/energy-storage/90-kva-battery','電源設備の筐体、電池・他電源の機能分担、保守と制御の接続。実数値は参照だけ','Ormeira Fluxの独自Flux Stationは供給と設備構造・部品・安全に応じた容量、独自識別/インターフェース。Aggreko製品の外観・仕様値を転載しない','安全、電力・容量・劣化・保守、接続・施工、材料'),
('D-N28','Aggreko AU Power Plant Solutions','Aggreko AU official service','https://www.aggreko.com/en-au/solutions/power-plants','供給者の地域電力サービス、設備の配置・管理・保守の役割','Mellow Bay Energy Worksは実在の原料・人材・供給圏・部品・修理時間・復旧契約を設計。会社の実サービス名・現場レイアウト・容量を借りない','設備保守、スタッフ、電力収支、施工と権限、停電時の代替')]
}
for cid,items in branditems.items():
 for key,obj,org,url,visual,adapt,need in items:
    brand=next(b for b in r[cid]['economy']['organization_ids'] if b==key)
    R(cid,key,'brand_product_service',obj,org,url,visual,adapt,need,'manufacturer_or_service_official_page',related=('BR-'+brand))
# W70 actual country footprint model vs additional functional references.
atlas_file=pathlib.Path('/tmp/livs-w101-integration/country-source/docs/design/world-borders-r01/atlas-review.json')
atlas_raw=atlas_file.read_bytes()
atlas=json.loads(atlas_raw)
atlas_blob=hashlib.sha1(b'blob '+str(len(atlas_raw)).encode()+b'\0'+atlas_raw).hexdigest()
atlas_rows={a['id']:a for a in atlas['territories']}
ground_names={'N15':('LBY','リビア / Libya'),'N18':('COD','コンゴ民主共和国 / Democratic Republic of the Congo'),'N21':('USA','米国 / United States of America'),'N25':('PER','ペルー / Peru'),'N28':('AUS','オーストラリア / Australia')}
ground_models={}
for cid,(code,name) in ground_names.items():
 a=atlas_rows[cid]
 ground_models[cid]={'source_commit':'72b30f8fbf833685b3a2dd630f00b53fa539b0ac','source_path':'docs/design/world-borders-r01/atlas-review.json','blob_sha':atlas_blob,'source_key':'territories[id='+cid+']','ground_reference_code':code,'ground_reference_name':name,'reference_footprints':a['reference_footprints'],'cell_count':a['cell_count'],'semantic':'W70 candidate real-country geographic footprint; no cultural/sovereignty claim'}
# Libya is ground model of N15, Egypt remains supplementary functional/cultural research.
libya_items=[
('N15-LBY-U01','Tripoli Sayeda Mariam Square','UNESCO World Heritage tentative list','https://whc.unesco.org/en/tentativelists/7020/','歴史的広場周辺の建物用途・地域の複数文化と都市空間。暫定リストで正式登録の主張なし','マルザーンの行政・市場、水辺街、現代住宅の別用途を独自配置。建物意匠は不使用','街区現況・建物用途と寸法、土地・地域史','N15-U01'),
('N15-LBY-U02','Old Town of Ghadamès','UNESCO World Heritage Centre','https://whc.unesco.org/en/list/362','乾燥環境に対する都市・住宅・通路の建築適応、伝統的な用途。現代の全住民生活と同一視しない','デルアスの乾燥内陸街路・供給・教育・住宅に暑熱対策。伝統的意匠・当事者の文化固有規則を移植しない','現代の住宅・設備、温熱、通風、水と日照の照合','N15-U02'),
('N15-LBY-U03','Benghazi City Profile 2019','UN-Habitat city profile','https://unhabitat.org/sites/default/files/documents/2019-04/city_profile_of_benghazi.pdf#page=47','行政・産業・商業・住宅の歴史的都市配置。古い調査で現在の状況は未確認','サンドゥラの沿岸街区・物流・商住配置に比較。実市街を1:1で置かない','現在の都市と地域生活、道路・港、建築の多視点資料','N15-U03'),
('N15-LBY-SHOP','Tripoli Clothes Market - Souk El Albisah','UN-Habitat project operator','https://unhabitat.org/media/stories/un-habitat-brings-back-the-life-to-the-clothes-market-souk-el-albisah-in-tripoli','市場の通りと周辺地区、店先・商業再開の過去の実例','独自市場の間口・陳列・物流・所有権と生活支援。商品/屋台名・図面は不使用','現況・商店用途・市場規模、商品・在庫と交通','N15-shop'),
('N15-LBY-SCHOOL','Wadi Otbah school learning environment','UNICEF MENA','https://www.unicef.org/mena/stories/childrens-learning-environment-improved-wadi-otbah-libya','教室と学習環境、地域施設の運用と修繕','都市/地方の教育条件を区別し校舎・備品・学習・教師を実体化（後続）','学校実寸、現代の教育制度・教師・定員、アクセス','N15-school'),
('N15-LBY-CLINIC','Benghazi health facilities, library and Corniche mission visit','UNSMIL','https://unsmil.unmissions.org/en/albyanat-alshfyt/56063','医療施設・公共図書館・沿岸公共空間の機能と距離。2021年の記事は現況と異なる可能性','サンドゥラと地域都市で医療・文化・物流・余暇とのつながりを独自設計','具体施設の現況写真・平面、設備、道路と受入容量','N15-clinic'),
('N15-LBY-QA','Libya water sources and water-related infrastructure study','World Bank report','https://documents1.worldbank.org/curated/en/099353101242428521/pdf/IDU153d4e1711e33e145321b8881cf996ea3acf7.pdf#page=150','乾燥地の水源と設備の機能・リスク。実国の水指標はLIVSに転写しない','N15の水収支、自然地形、維持管理を照合。W69河川文脈は国境形状と独立し、水源の実態を再検証','地下水・地域降水・海水処理の成立条件、水の収支、設置・権利','N15-workplace'),
('N15-LBY-CULTURE','UN downtown Tripoli public photography exhibition','UNSMIL project organiser','https://unsmil.unmissions.org/en/news/un-libya-marks-80-years-un-public-photography-exhibition-downtown-tripoli','公共空間での創作・写真展示と現代都市文化','マルザーンの独自の展示/図書館・市場とイベントを作り、写真作品・場所・案内標識をコピーしない','実会場・定員、著作権、地域の日常文化','N15-culture_life')]
for key,obj,org,url,visual,adapt,need,rel in libya_items:
 R('N15',key,'ground_model_reference',obj,org,url,visual,adapt,need,related=rel)
for x in rows:
 x['geographic_reference_status']='supplementary_functional_or_cultural_reference_not_ground_model_identity' if x['country_id']=='N15' and x['category']!='ground_model_reference' else 'secondary_design_reference_ground_country_not_one_to_one_city_match'
 if x['country_id']=='N15' and x['category']=='ground_model_reference':
  x['geographic_reference_status']='ground_country_design_reference_not_exact_city_identity'
 x['ground_model_country']=ground_models[x['country_id']]['ground_reference_name']

# Coverage: compare all hubs and org IDs to frozen W101, link country profile IDs, no runtime IDs.
checks=[]
def C(ok,key):
 checks.append({'name':key,'pass':bool(ok)})
 if not ok:raise AssertionError(key)
for cid in countries:
 z=[x for x in rows if x['country_id']==cid]
 hubs=[x['target_key'] for x in z if x['category']=='urban_street']
 b=[x['target_key'] for x in z if x['category']=='brand_product_service']
 C(set(hubs)==set(r[cid]['people']['urban_hub_ids']) and len(hubs)==len(set(hubs)),cid+' hub target exact coverage')
 C([x['target_key'] for x in z if x['category']=='rural_landscape']==['R-'+cid],cid+' rural aggregate exact')
 C(set(b)==set(r[cid]['economy']['organization_ids']) and len(b)==len(set(b)),cid+' W78 org coverage')
 C({x['related_target'] for x in z if x['category']=='brand_product_service'}==set(r[cid]['economy']['brand_ids']),cid+' W78 brand exact')
 C({'urban_street','rural_landscape','transport','housing','school','clinic','shop','workplace','public_space','culture_life','brand_product_service'} <= set(x['category'] for x in z),cid+' complete category set')
 C(atlas_rows[cid]['reference_footprints']==[{'code':ground_names[cid][0],'cells':atlas_rows[cid]['cell_count']}],cid+' raw W70 country footprint exact')
 C(cid in profiles,cid+' W102 profile present')
 C(all(x['official_source_url'].startswith('https://') and x['visual_inspection_target'] and x['livs_original_adaptation'] and x['physical_validation_needed'] for x in z),cid+' source and use scope fields')
 C(all(x['adopted'] is False and x['assets_downloaded'] is False and x['runtime_id'] is None for x in z),cid+' no adoption/download/runtime')
C(atlas_blob=='df24dd2259ce5fafea38cd0cf113e2a28cf21372','fixed atlas SHA')
C(len({(x['country_id'],x['target_key']) for x in rows})==len(rows),'unique target keys')
counts=Counter(x['category'] for x in rows)
C(counts['urban_street']==26 and counts['rural_landscape']==5 and counts['brand_product_service']==11,'total hub/rural/brand counts')
status={'source_commit':'a66101ec4055a737f440addcd0ae17aaad8fd29a','ledger_sha256':hashlib.sha256(LEDGER.read_bytes()).hexdigest(),'status':'W103_reference_register_candidate_only','country_ids':countries,'ground_models':ground_models,'counts':dict(counts),'records':rows,'checks':len(checks),'pass':sum(x['pass'] for x in checks),'fail':sum(not x['pass'] for x in checks),'check_results':checks,'source_url_status':'web search result matched reference page; no downloaded/cropped copyright images; full-page visual and dimensional audit deferred','physical_model_and_runtime_tests':0}
(OUT/'references.json').write_text(json.dumps(status,ensure_ascii=False,indent=2)+'\n')
md=['# WORLD103｜N15 N18 N21 N25 N28 現実リファレンス収集','',
    'W102設計案から5国の既存26都市拠点、5非都市集約、11組織/ブランドすべてと、国ごとの交通・住宅・学校・診療所・店・仕事場・公共空間・文化/生活の参考ページを選定。公式運営者、公的研究/政府、教育・医療提供者、メーカーの一次ページを検索し、名称・内容との対応を記録した。写真を実寸計測した資料ではない。図版・写真をダウンロード/転載していない。出典の写真有無・全ページの視覚確認は次工程。人々・建物の単一類型化を避け、対象不足は次工程で補う。国、都市、ブランドの正式採用と実体生成は行わない。','',
    '## 件数','',f"- {len(rows)} 対応行；都市26 / 非都市集約5 / 施設・文化40 / ブランド製品・サービス11（企業ID/ブランドID全件一致） / N15の実国形状モチーフ調整8",
    f"- 構造検査：{sum(x['pass'] for x in checks)}/{len(checks)} 合格。実装・実機・モデル・視覚比較合格を意味しない。", '']
md.extend(['## W70地形参照の実国（先に固定する比較）','','|ID|形状参照コード・国|国域セル|','|--|--|--:|']+[f"|{c}|{g['ground_reference_code']} {g['ground_reference_name']}|{g['cell_count']:,}|" for c,g in ground_models.items()]+['','W70の国域形状を直接照合した原本は atlas-review.json（blob df24dd2259ce5fafea38cd0cf113e2a28cf21372）。N15の地理はリビア、エジプトは水利や文化の追加参照。N18の地理はコンゴ民主共和国、コンゴ共和国は追加都市/文化。N25地理はペルー、エクアドルは追加アンデス参照。その他のブランド/都市例も機能の参考であり、国境形状から国別制度や作品は自動採用しない。',''])
for cid in countries:
 md.extend([f"## {cid} {r[cid]['name']['display_ja']}",'','|対応キー|分類|具体的な実在参照|着目して見るもの|独自設計の方向|追加検証・不足|','|--|--|--|--|--|--|'])
 for x in [q for q in rows if q['country_id']==cid]:
  md.append(f"|{x['target_key']}|{x['category']}|[{x['reference_name']}]({x['official_source_url']}) / {x['publisher']}|{x['visual_inspection_target']}|{x['livs_original_adaptation']}|{x['physical_validation_needed']}|")
 md.append('')
md+=['## 次工程の図版・資料運用','',
 '1. 参照ID単位で、対象の現代・古い地域、都市・地方、内外、多視点・時間帯・気候・寸法・構造・材質・用途ごとの資料を照合。写真一枚で寸法を確定しない。画像の利用許諾・版・撮影条件・一次出典を確認してから必要なオリジナル設計図を作る。',
 '2. 不足が目立つN18の都市街路/現代住宅/学校・店舗・会場の具体写真、N25の学校建物、N15の住宅間取りと設備・働く場所、N21/N28の住宅/職場/店舗の地域差は追加収集。提供者のサービス例は、対象国全体・性能の証明とはならない。',
 '3. 実世界ブランドは機能参照。固有のロゴ、商標、形状、画面・写真、寸法/性能値・固有の文化的表現、地図を転載しない。LIVSは独自の造形・素材・機構・所有・権利・取引・機能・履歴を構築。',
 '4. 既存W102候補は上書きせず追加参照として付与。実装・正式採用・実地形/設備/性能・ユーザー実機承認は別ゲート。']
(OUT/'README.md').write_text('\n'.join(md)+'\n')
(OUT/'validation.json').write_text(json.dumps({k:v for k,v in status.items() if k!='records'},ensure_ascii=False,indent=2)+'\n')
print(len(rows),len(checks),dict(counts))
