import csv,gzip,json,pathlib,hashlib,itertools,sys
root=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else '/tmp/livs-w101-integration/country-source/docs/design')
ledger=pathlib.Path(sys.argv[2] if len(sys.argv)>2 else '/tmp/livs-w101-country/country-ledger.json.gz')
out=pathlib.Path(sys.argv[3] if len(sys.argv)>3 else '/tmp/livs-w102-root');out.mkdir(parents=True,exist_ok=True)
data=json.load(gzip.open(ledger));rows={r['country_id']:r for r in data['rows']}
ids=['N08','N06','N12','N15','N18','N21','N25','N28']; checks=[]
def check(label,ok):checks.append({'check':label,'pass':bool(ok)})
def source(key):
 d=data['sources'][key];p=root/pathlib.Path(d['path']).relative_to('docs/design')
 b=p.read_bytes(); check('source_blob_'+key,hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==d['blob_sha']);return json.loads(b)
brands=source('brands'); check('all 224 brand IDs intact',len(brands)==len({r['id'] for r in brands})==224)
# Research targets, not claimed W78 original inspiration. Existing fictional original definitions are immutable.
G=[
('Apple / Samsung / Sony','端末本体・OS連携・修理窓口'),
('Microsoft / Lenovo','業務機器とソフトウェアの連携'),
('Cisco / Huawei','ネットワーク機器・保守'),
('Toyota / Volkswagen','車両の用途・整備・部品系列'),
('Ford / Rivian','実用車・電動化の使い分け'),
('日立製作所 / Alstom','鉄道車両・運行会社との接続'),
('Nestlé / サントリー','飲食物の製造・品質・販路'),
('ADM / Cargill','穀物集荷・加工・供給'),
('Olam / 地域食品協同組合','地域原材料の加工・供給'),
('Nike / adidas','衣服・靴・運動用途・デザイン'),
('ユニクロ / 無印良品','日常衣料・サイズと素材'),
('H&M / しまむら','量産衣服と品揃え'),
('IKEA / ニトリ','組立家具・住空間・物流'),
('Panasonic / Bosch','家電の機能・消耗・修理'),
('LIXIL / Saint-Gobain','建材・住宅設備・施工'),
('テルモ / Siemens Healthineers','医療機器・供給・点検'),
('Ottobock / Invacare','身体補助具・サイズ・保守'),
('Thermo Fisher Scientific / Agilent','研究資材・機器の用途'),
('ABB / Schneider Electric','送配電・保護・蓄電設備の比較'),
('Siemens Energy / GE Vernova','発電設備・地域供給の比較'),
('Xylem / Veolia','浄水設備・保守・供給'),
('任天堂 / Adobe / Blender Foundation','ゲーム・制作環境と作品の流通'),
('Netflix / NHK','映像制作・配信・番組公開'),
('Yamaha / Roland','楽器・音響・修理'),
('Visa / HSBC','決済・銀行・通貨の区別'),
('Walmart / AEON','総合小売・仕入・品揃え'),
('Maersk / DHL','貨物移動・保管・配送'),
('Booking.com / Accor','宿泊・旅行手配・予約'),
('iFixit / Bosch Car Service','修理受付・互換部品・再利用'),
('Decathlon / ASICS','競技用品・身体サイズ・用途'),
('Pearson / 学研','教材・学習管理'),
('Shopify / Square','店舗管理・EC・予約')]
L=[
('伊藤園 / サントリー','地域飲料・容器・自販機・補充'),
('地域の定食屋 / 大戸屋','定食・厨房作業・店内外の注文'),
('成城石井 / 地域スーパー','小規模品揃え・仕入と棚'),
('JA / 地域農協','生産者集荷・加工・販路'),
('京急 / 地域バス会社','鉄道・バス・乗継と運行'),
('大東建託 / 地場不動産店','賃貸・物件管理・修理'),
('iFixit / 地域修理工房','受付・部品・修理工程'),
('有隣堂 / 地域文具店','書籍・文具・注文'),
('無印良品 / 地域衣料店','普段着・サイズ・在庫'),
('カリモク / 地域木工所','家具の寸法・素材・修理'),
('地域の一般診療所','予約・担当者・設備・診察'),
('NTT東日本 / 地域ISP','回線・契約・故障'),
('地域水道局 / 電力設備事業者','地域供給・保守・設備'),
('サイクルベースあさひ / 地場自転車店','自転車の販売・整備'),
('TOHOシネマズ / ミニシアター','上映・座席・チケット'),
('花王 / 地域日用品店','洗剤・日用品・補充'),
('ENEOS / 地域充電事業者','給油・充電・設備容量'),
('日本交通 / 地域タクシー','運行・予約・運賃'),
('地域パン屋 / パン製造所','材料・発酵・焼き上がり・販売'),
('地域共同住宅・学生寮運営','個室・共用部・管理権')]
D={
'B01':('Lenovo / 地域IT事業者','端末・保守・ソフト支援'),
'B02':('地域交通事業者 / 機械工房','用途・組立・整備・交通'),
'B03':('地域農協 / 食品加工協同組合','生産者・原材料・加工・包装'),
'B04':('地域縫製工場 / 地場衣料店','縫製・材料・服の個体差'),
'B05':('地域木工所 / IKEA','木材・寸法・家具・組立'),
'B06':('地域医療用品事業者 / テルモ','用品・補助具・保守'),
'B07':('地域電力事業者 / 水道事業者','供給・容量・配管・保守'),
'B08':('地域出版社 / 独立制作スタジオ','創作・作品・権利・頒布'),
'S01':('地域信用組合 / 銀行','預金・決済・契約'),
'S02':('地域スーパー / 独立小売店','品揃え・在庫・会計'),
'S03':('地域物流事業者 / DHL','輸送・倉庫・引渡し'),
'S04':('地域宿泊施設 / 地域飲食店','予約・提供・サービス'),
'S05':('地域修理工房 / iFixit','修理・互換部品・手入れ')}
reg=[]
for r in brands:
 id=r['id']
 ref,attr=G[int(id[1:])-1] if id.startswith('G') else L[int(id[1:])-1] if id.startswith('L') else D[r['chain_id']]
 reg.append(dict(org_id=id,brand_id=r['brand_id'],country_id=r['country_id'],brand_ja=r['brand_ja'],sector=r['sector'],original_W78_product=r.get('product_example'),known_real_model=None,model_status='new_research_candidate_not_original_source',reference_targets=ref,comparison_attributes=attr,distinct_LIVS='名称・ロゴ・商品形状・寸法・価格・歴史・組織・法制度はLIVS独自に設計。参考企業の現行仕様や商標使用は未確認。',official_source_status='not_yet_verified'))
check('reference register covers every W78 ID exactly', {r['org_id'] for r in reg}=={r['id'] for r in brands})
review=[]
for id in ids:
 r=rows[id];p=r['people'];g=r['geography'];i=r['institutions'];e=r['economy']
 review.append(dict(country_id=id,name=r['name']['display_ja'],continent=g['continental_survey']['region'][:2],area_km2=g['land_km2'],population=p['population_candidate'],urban=p['urban_candidate'],rural=p['rural_candidate'],hubs=p['urban_hub_ids'],gov_seat=i['government_seat_candidate'],economic_hub=i['primary_economic_hub_candidate'],constitution=i['constitutional_form_candidate'],territorial=i['territorial_form_candidate'],currency=i['currency_candidate']['code'],brand_ids=e['brand_ids'],source_candidate_only=True))
 check(id+' population conservation',p['population_candidate']==p['urban_candidate']+p['rural_candidate'])
 check(id+' no country adoption',not r['geography']['formal_border'] and not i['capital_adopted'] and p['actual_person_ids'] is None)
check('six continental groups',set(r['continent'] for r in review)=={f'C{i}' for i in range(1,7)})
pairs={tuple(sorted(k)):dict(road=[],sea=[],rail=[],air=[]) for k in itertools.combinations(ids,2)}
for typ in ('road','sea','rail','air'):
 for r in source(typ):
  a,b=r['from_hub'].split('-U')[0],r['to_hub'].split('-U')[0]
  k=tuple(sorted([a,b]))
  if k in pairs:pairs[k][typ].append(r['id'])
pair_rows=[{'parties':k,'direct_endpoint_candidates':v,'actual_service':None,'permission':None} for k,v in pairs.items()]
check('28 unordered pairs',len(pair_rows)==28)
check('N06 N08 actual stored direct candidate route refs',pairs[('N06','N08')]=={'road':[],'sea':['SEA-0016'],'rail':[],'air':['AIR-0017']})
for name,obj in [('representative-index.json',review),('cross-border-candidate-matrix.json',pair_rows),('brand-reference-register.json',reg),('root-validation.json',{'checks':checks,'pass':sum(x['pass'] for x in checks),'total':len(checks)})]:
 (out/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
if not all(c['pass'] for c in checks):raise SystemExit('validation failed')
print(len(review),sum(r['population'] for r in review),len(reg),len(checks))
