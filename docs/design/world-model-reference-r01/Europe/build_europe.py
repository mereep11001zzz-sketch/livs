#!/usr/bin/env python3
import json,gzip,csv,hashlib,sys,subprocess,pathlib
from draft_inputs import D,BRAND_REFS,INSTITUTION_REFS,BRAND_DIRECTIONS
P=pathlib.Path(__file__).parent
SRC=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else '/tmp/livs-w101-integration/country-source')
LED=pathlib.Path(sys.argv[2] if len(sys.argv)>2 else '/tmp/livs-w101-country/country-ledger.json.gz')
DOC=SRC/'docs/design'
COMMIT='a66101ec4055a737f440addcd0ae17aaad8fd29a'
LED_BLOB='16460b750709e3ff9d8f12e8819c4d607f425fcb'
def git_blob(p):
 b=p.read_bytes();return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def load_json(p):return json.loads(p.read_text())
def tsv(p):
 with p.open() as f:return list(csv.DictReader(f,delimiter='\t'))
l=json.load(gzip.open(LED,'rt')); rows={r['country_id']:r for r in l['rows']}
motifs={x['id']:x for x in tsv(DOC/'world-nations-r01/nation-prototypes.tsv')}
cities=tsv(DOC/'world-cities-r01/urban-centers.tsv')
events=load_json(DOC/'world-history-r01/history-review.json')['events']
brands=load_json(DOC/'world-brands-r01/organization-candidates.json')
checks=[]
def check(label,cond):
 checks.append({'name':label,'pass':bool(cond)})
 if not cond:raise AssertionError(label)
check('fixed-ledger-blob',git_blob(LED)==LED_BLOB)
for source in ('prototype','cities','history','brands','language','government','services','fiscal','justice','atlas','pop','road','sea','air','rail','calendar'):
 v=l['sources'][source];check('fixed '+source,git_blob(SRC/v['path'])==v['blob_sha'])
def refs(r,*keys):
 return [dict(l['sources'][k],row_key=r['refs'][k]['source_key']) for k in keys]
def sec(known,proposal,unknown,sources):
 return {'known':known,'proposal':proposal,'unknown':unknown,'sources':sources,'status':'draft_not_adopted'}
OUT=[]
for id,d in D.items():
 r=rows[id]; m=motifs[id]; ins=r['institutions']; ppl=r['people']; eco=r['economy']; geog=r['geography']; hc=r['history_culture']
 b=[x for x in brands if x['country_id']==id]; ev=[x for x in events if x['region_id'] in hc['prototype']['history_context_ids']]
 c=[x for x in cities if x['country_id']==id]
 check(id+' motif name exact',m['name_ja']==r['name']['display_ja'])
 check(id+' country population sum',ppl['population_candidate']==ppl['urban_candidate']+ppl['rural_candidate'])
 check(id+' age population sum',sum(ppl['age_cohorts_candidate'].values())==ppl['population_candidate'])
 check(id+' hub set exact',set(x['hub_id'] for x in c)==set(ppl['urban_hub_ids']))
 check(id+' hub catchment sum',sum(int(x['catchment_urban_total']) for x in c)==ppl['urban_candidate'])
 check(id+' proposal hub set exact',set(x[0] for x in d['regions'])==set(ppl['urban_hub_ids']+[f'R-{id}']))
 check(id+' government seat and hub ID',ins['government_seat_candidate'] in ppl['urban_hub_ids'] and ins['primary_economic_hub_candidate'] in ppl['urban_hub_ids'])
 cdict={x['hub_id']:x for x in c}
 locs=[]
 for raw,name,role,detail in d['regions']:
  old=cdict.get(raw)
  if old and old['name_ja']: check(raw+' retained W73 name',name==old['name_ja'])
  if raw==ins['government_seat_candidate']:check(raw+' retained W80 proposed seat',name==ins['government_seat_display_ja'])
  locs.append({'raw_id':raw,'display_ja':name,'label_status':'retained_W73' if old and old['name_ja'] else 'retained_W80' if raw==ins['government_seat_candidate'] else 'new_W103_proposal','role_proposal':role,'design_proposal':detail,'raw_W73':old,'formal_name':None,'actual_facility_ids':None})
 check(id+' brand ids and models exact',set(x['id'] for x in b)==set(eco['organization_ids']) and set(x['brand_id'] for x in b)==set(eco['brand_ids']) and all(x['id'] in BRAND_REFS and x['id'] in BRAND_DIRECTIONS for x in b))
 check(id+' no brand adoption',all(not x['registered'] and not x['actual_facility_verified'] and not x['market_available'] and not x['brand_design_approved'] for x in b))
 check(id+' no formal adoption',not r['name']['formal_adoption'] and not ins['capital_adopted'])
 check(id+' event source link',set(e['region_id'] for e in ev)==set(hc['prototype']['history_context_ids']))
 check(id+' context semantics',hc['nearest_history_semantics']=='geographic_or_survey_context_only_not_ancestry')
 check(id+' health clinic independently retained',r['service_envelopes']['health']['W79_clinic_combined']-r['service_envelopes']['health']['W95_clinic_components']==r['service_envelopes']['health']['clinic_rounding_delta_W79_minus_W95'])
 check(id+' no existing runtime IDs',all(ppl[k] is None for k in ['actual_person_ids','actual_household_ids','actual_employed_people']) and eco['actual_company_ids'] is None and r['service_envelopes']['actual_facility_ids'] is None)
 rec={'country_id':id,'source_commit':COMMIT,'status':'draft_not_adopted','formal_adoption':False,'runtime_ids':None,
 'identity':sec(r['name'],{'working_name':d['identity'][0],'formal_name_candidate':d['identity'][1],'flag_concept':d['identity'][2]},['official name','flag shape, proportions, adoption','citizenship rules'],refs(r,'prototype')),
 'geography':sec(geog,{'motif_from_W69':m['motif'],'geography_only_reference':True},['district boundaries, local elevation, water availability','history of natural changes, formal international borders','detailed geo QA in separate WORLD103 geography track'],refs(r,'atlas','prototype','landuse','food')),
 'history':sec({'prototype_context':hc['prototype'],'nearest_context_survey':hc['nearest_history_survey'],'event_candidates':ev},d['history_draft'],['local event chronology and dates','calculated causal and material conditions','national calendar adoption, founding date, migration and border history'],refs(r,'history','calendar','prototype')),
 'culture':sec({'leisure_demand_14d':hc['leisure_demand_14d'],'language_id':hc['prototype']['language_id'],'language_family_id':hc['prototype']['language_family_id'],'contact_language_ids':hc['prototype']['contact_language_ids']},d['culture'],['religions, rites, official/local languages, group distribution, clothing, food and heritage adoption','all specific arts, copyrighted music/works are not reproduced'],refs(r,'prototype','language','culture')),
 'institutions':sec(ins,d['governance'],['formal laws, tax thresholds, actual budgets, elections, institutions and eligibility','legal enforcement evidence and permissions, staff and entities'],refs(r,'government','services','fiscal','justice','landrights','international','currency')),
 'economy_brands':sec({'economy':eco,'organization_candidates':[{**x,'reference_only':BRAND_REFS[x['id']]} for x in b]},{'focus':d['brands'],'new_brand_direction_candidates':[{'org_id':x['id'],'identity':BRAND_DIRECTIONS[x['id']][0],'visual_direction':BRAND_DIRECTIONS[x['id']][1],'target_case':BRAND_DIRECTIONS[x['id']][2],'offer_design':BRAND_DIRECTIONS[x['id']][3],'actual_logo':None,'actual_price':None,'formal_adoption':False} for x in b]},['actual firm/product model/design/logo, registered company, facilities, prices, trades, inventories, tariffs, production/yield','new local stores after detailed people/land/capacity generation'],refs(r,'economy','brands','industry','employment','technology','food','landuse')),
 'settlements':sec({'people':ppl,'urban_centers':c},locs,['formal administrative region names and bounds','actual housing, building placement and actual population','actual household, settlement, rural individual identities and facilities'],refs(r,'cities','hubs','zones','households','pop','age')),
 'networks_services':sec({'service_envelopes':r['service_envelopes'],'transport':r['transport']},['Use exact W101 envelopes and candidate route IDs. Compare actual facility requirements and capacity, avoid summing duplicated same-semantic service numbers.','Cross-check W85 verified route-cell design, authorize real roads/ports at gameplay time only.'],['route geometry/port/road/rail/air realization and service schedules','actually delivered service capacity, verified networks, facility inventory, land rights, staffing'],refs(r,'road','sea','rail','air','utility','housing','education','health','safety','digital','commerce','demand')),
 'daily_life':sec({'demography':ppl,'economy_demand_14d':eco['demand_14d']},d['daily_life'],['personal names, character parameters, relationships, actual income, residence, individual IDs, acceptance evidence'],refs(r,'age','households','housing','employment','demand')),
 'cross_border':sec({'geographic_forum':geog['geographic_forum'],'international_interest_candidate':ins['international_interest_candidate'],'ratified_organization_ids':ins['ratified_organization_ids']},d['cross_border'],['actual treaty ratification, migration, tariff, trade, transit, exchange rates'],refs(r,'international','international_orgs','currency','sea','road')),
 'evaluation':{'test_name':d['test'][0],'expected_design_gate':d['test'][1],'status':'not_implemented_not_tested'},
 'real_world_reference':{'prior_motif':m['motif'],'new_research_only':True,'geography_and_city':[{'place':x[0],'reference_characteristics':x[1],'LIVS_use_proposal':x[2],'source_url':x[3]} for x in d['real_refs']],'institutions_and_education':[{'model':x[0],'source_url':x[1],'LIVS_use_proposal':x[2]} for x in INSTITUTION_REFS[id]],'enterprise_references':[{ 'org_id':x['id'],'reference':BRAND_REFS[x['id']][0],'source_url':BRAND_REFS[x['id']][1],'LIVS_use_proposal':BRAND_REFS[x['id']][2]} for x in b]}
 }
 check(id+' new refs include each brand',len(rec['real_world_reference']['enterprise_references'])==len(b))
 OUT.append(rec)
out={'version':'WORLD103-Europe-r01','source_commit':COMMIT,'ledger_git_blob':LED_BLOB,'known_definition':'verified against fixed prior design candidate originals, not factual runtime world state','proposal_definition':'new unadopted candidate only','country_profiles':OUT}
(P/'country-profiles-Europe.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
lines=['# WORLD103 追加代表4国・西中欧／島嶼／南欧／東欧比較（提案）','','原本固定: `'+COMMIT+'`。すべて候補。台帳の「既知」は設計原本との一致であり、国家の正式採用・世界実装・現実の国の制度を示さない。各実在参考は今回追加の比較素材。地理・制度・ブランドの固有表現をコピーしない。選択は暮らしの幅を検証する目的。','',
'|国候補|大陸|人口候補|面積km²|都市人口候補|都市ハブ数|政治/領域|経済中心／政府所在候補|通貨候補|','|---|---|---:|---:|---:|---:|---|---|---|']
for rec in OUT:
 r=rows[rec['country_id']];p=r['people'];i=r['institutions'];g=r['geography']
 lines += [f"|{r['name']['display_ja']}|{g['continental_survey']['region']}|{p['population_candidate']:,}|{g['land_km2']:,.3f}|{p['urban_candidate']:,}|{len(p['urban_hub_ids'])}|{i['constitutional_form_candidate']}/{i['territorial_form_candidate']}|{i['primary_city_display_ja']}／{i['government_seat_display_ja']}|{i['currency_candidate']['name']}|"]
for rec in OUT:
 id=rec['country_id'];r=rows[id];d=D[id];p=r['people'];i=r['institutions'];e=r['economy'];s=r['service_envelopes']
 lines += ['',f"## {id} {r['name']['display_ja']}",'',f"**W69の原型:** {motifs[id]['motif']}。{e['industry_direction']}。",f"**国号・国旗案:** {d['identity'][1]}。{d['identity'][2]}",
 f"**人口・生活圏:** {p['population_candidate']:,}人（都市{p['urban_candidate']:,}／非都市{p['rural_candidate']:,}）。世帯{p['household_count_candidate']:,}候補。非私的集住{p['non_private_group_setting_people_candidate']:,}人は別区分。家庭・個体の実在生成はなし。",'',
 '### 区域・都市・生活の具体化（提案）','|ID|名称案|W73 都市圏人口候補|役割案・設計|','|---|---|---:|---|']
 for loc in rec['settlements']['proposal']:
  old=loc['raw_W73']
  count=f"{int(old['catchment_urban_total']):,}" if old else f"{p['rural_candidate']:,}"
  lines += [f"|{loc['raw_id']}|{loc['display_ja']} ({loc['label_status']})|{count}|{loc['role_proposal']}。{loc['design_proposal']}|"]
 lines += ['','### 歴史・文化（既存の歴史仮説と新案を分離）',f"直接/文脈: {r['history_culture']['prototype']['relation']}。近傍調査は祖先ではない。"]
 for evv in rec['history']['known']['event_candidates']:lines += [f"- {evv['event_id']}：相対世界年 {evv['time_relative_world_year']} {evv['description']}（旧候補）"]
 lines += ['',d['history_draft']]+[f"- {x}" for x in d['culture']]
 lines += ['','### 制度・産業・ブランド',d['governance'],f"台帳候補: 公的サービス{json.dumps(i['service_policy_candidate'],ensure_ascii=False)}、財政{json.dumps(i['fiscal_candidate'],ensure_ascii=False)}、治安司法{json.dumps(i['justice_candidate'],ensure_ascii=False)}、土地権{ i['land_rights_candidate']}、通貨{i['currency_candidate']['code']}。賃金相対指数{e['wage_80h_index']}、共通物価相対指数{e['common_basket_price_index']}は為替ではない。",*['- '+a for a in d['brands']],'','|既存組織/ブランドID|候補名・用途|製品例|今回の実在機能参考|','|---|---|---|---|']
 for b in rec['economy_brands']['known']['organization_candidates']:
  model,url,detail=b['reference_only']
  lines += [f"|{b['id']} / {b['brand_id']}|{b['org_ja']} / {b['sector']}|{b['product_example']}|[{model}]({url})。{detail}|"]
 lines += ['', '#### ブランド独自性の新案（未採用・ロゴ原本なし）','|ブランドID|目標・見た目の方向|対象・用途|','|---|---|---|']
 for x in rec['economy_brands']['proposal']['new_brand_direction_candidates']:
  lines += [f"|{x['org_id']}|{x['identity']}。{x['visual_direction']}|{x['target_case']}。{x['offer_design']}。|"]
 lines += ['','実在ブランドを機能の参考とするが、ロゴ・外観・固有商品名・仕様・価格は取り込まない。価格は実際の原価・流通・市場・税・賃金条件が成立してから決定。', '### サービス・体験・越境',
 f"雇用可能者候補 {e['jobs']['available_people_candidate']:,}、計画枠 {e['jobs']['planned_slots_candidate']:,}、照合上限 {e['jobs']['group_match_ceiling']:,}。住宅利用可能候補 {s['housing']['usable_units_candidate']:,}、照合上限 {s['housing']['matched_ceiling']:,}。都市拠点間道路候補 {len(r['transport']['modes']['road']['endpoint_refs'])}、海路{len(r['transport']['modes']['sea']['endpoint_refs'])}、鉄道参照{len(r['transport']['modes']['rail']['endpoint_refs'])}、航空{len(r['transport']['modes']['air']['endpoint_refs'])}。実道路・便・学校・店舗の数ではない。",
 f"14日需要候補：食料買物換算{e['demand_14d']['grocery']:,}、外食換算{e['demand_14d']['diner']:,}、交通{e['demand_14d']['transit']:,}、W79診療{e['demand_14d']['clinic']:,}／W95診療{ s['health']['W95_clinic_components']:,}、修理{e['demand_14d']['repair']:,}、衣料{e['demand_14d']['clothes']:,}、余暇{e['demand_14d']['leisure']:,}。水は{s['utility']['water_L_14d']:,}L、電力{s['utility']['electricity_Wh_14d']:,}Wh、同時接続包絡{s['utility']['possible_simultaneous_connections']:,}。需要量であり施設容量ではない。異なる単位・重複シナリオは合算しない。",
 *['- '+a for a in d['daily_life']],d['cross_border'],'',f"**実機合格条件案:** {d['test'][0]}：{d['test'][1]}（未実施）。",'',
 '### 現実の参照（今回追加、原本由来のW69モチーフとは別）','|場所・資料|何を見るか|LIVSへの応用（提案）|','|---|---|---|']
 for m in d['real_refs']:lines += [f"|[{m[0]}]({m[3]})|{m[1]}|{m[2]}|"]
 for m in INSTITUTION_REFS[id]:lines += [f"|[{m[0]}]({m[1]})|制度・公共サービス・教育の参考|{m[2]}|"]
 lines += ['', '**未決:** 正式国号、旗、宗教・言語の詳細、国境、採用された各地域名、実際の家・会社・物体・交通と法、初期個体、都市の実面積/位置調整、実容量・市場・賃金・為替・在庫、各国の個別史。']
lines += ['','## 4国の違いを同じ契約で確認する','人口/需要/家計/物体/時刻/権利/履歴の契約は共通。差は地域地理・文化・財政・資源・サービス網・個人の経験を入力に持たせる。各テストの合格は実際の動作/再接続保存後に独立評価し、候補資料の整備のみをテスト合格と称しない。',f"固定元の照合検査 {len(checks)}件・失敗0（設計元・参照 ID の一致）。"]
(P/'README.md').write_text('\n'.join(lines)+'\n')
(P/'validation.json').write_text(json.dumps({'scope':'fixed design source checks only','total':len(checks),'failed':sum(not c['pass'] for c in checks),'checks':checks,'actual_system_tests':0},indent=2)+'\n')
print('PASS',len(checks),sum(not c['pass'] for c in checks))
