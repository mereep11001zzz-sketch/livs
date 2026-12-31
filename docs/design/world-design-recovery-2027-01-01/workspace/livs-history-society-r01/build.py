from pathlib import Path
import csv,json,gzip,glob,hashlib,collections
P=Path(__file__).resolve().parent;S=P/'source';Q=Path('livs-country-specific-r01')
def read(p,sep='\t'):
 with open(p,encoding='utf-8-sig') as f:return list(csv.DictReader(f,delimiter=sep))
def put(p,r,sep='\t'):
 with open(P/p,'w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(r[0]),delimiter=sep);w.writeheader();w.writerows(r)
def j(n):return json.loads((S/(n+'.json')).read_text())
w=json.load(gzip.open(S/'w101ledger.json.gz','rt'));old={r['country_id']:r for r in w['rows']};assert len(old)==172
assert hashlib.sha256(gzip.decompress((S/'w101ledger.json.gz').read_bytes())).hexdigest()==j('w101manifest')['ledger_sha256']
assert hashlib.sha256((S/'w101ledger.json.gz').read_bytes()).hexdigest()==j('w101manifest')['ledger_gzip_sha256']
cur={r['country_id']:r for f in sorted(Q.glob('country-setting-*.tsv')) for r in read(f)}
pop0={r['country_id']:r for f in sorted(Q.glob('population-sensitivity-*.tsv')) for r in read(f) if r['scenario']=='P0_W130_retained'}
assert len(cur)==177 and len(pop0)==177 and set(cur)-set(old)=={f'P{x}' for x in range(143,148)}
assert sum(int(r['total']) for r in pop0.values())==500000000 and sum(int(r['urban']) for r in pop0.values())==350000000
assert sum(int(r['P1_total']) for r in cur.values())==500000000 and sum(int(r['P1_urban']) for r in cur.values())==350000000
gov=j('govern_templates');svc=j('service_templates');fis=j('fiscal_templates');jus=j('justice_templates')
assert len(gov['forms'])==6 and len(gov['territorial'])==4
draft={r['country_id']:r for r in read(P/'authored-drafts.tsv')};assert len(draft)==37
industry={r['country_id']:r for r in j('industry')};culture={r['id']:r for r in j('culture')};land={r['country_id']:r for r in j('landrights')}
independent={n:{r['country_id']:r for r in read(S/(n+'.tsv'))} for n in ['govern','services','fiscal','justice','economy','international']}
for r in old.values():
 cid=r['country_id'];i=r['institutions'];h=r['history_culture'];assert cid in cur
 assert cur[cid]['name_candidate']==r['name']['display_ja']
 for k,d in independent.items():assert d[cid]['country_ja']==cur[cid]['name_candidate']
 g=independent['govern'][cid];s=independent['services'][cid];f=independent['fiscal'][cid];q=independent['justice'][cid];e=independent['economy'][cid];n=independent['international'][cid]
 assert g['constitutional_form_id']==i['constitutional_form_candidate'] and g['territorial_form_id']==i['territorial_form_candidate'] and g['government_seat_id']==i['government_seat_candidate']
 assert all(s[k+'_policy']==i['service_policy_candidate'][k] for k in ['health','education','pension','unemployment'])
 assert f['tax_profile']==i['fiscal_candidate']['tax'] and f['local_profile']==i['fiscal_candidate']['local']
 assert q['public_safety_profile']==i['justice_candidate']['public_safety'] and q['court_profile']==i['justice_candidate']['court']
 assert e['currency_code']==i['currency_candidate']['code']==n['currency_code']
 assert all(n[f'IO{k:02d}']==i['international_interest_candidate'][f'IO{k:02d}'] for k in range(1,8))
 assert land[cid]['profile_id']==i['land_rights_candidate']
 assert i['ratified_organization_ids']==[] and not i['capital_adopted'] and not h['formal_history_events']
# Additional candidates for the five states; deliberately independent of Earth-reference government types.
new={
'P143':dict(form='PR',territory='D',chambers=1,health='S',education='M',pension='I',unemployment='M',tax='M',local='B',safety='R',court='M',land='M',currency=('SVL','サーヴェル・ミラ'),language='サーヴェ語',industry='水管理・沿岸物流・山地工芸'),
'P144':dict(form='CO',territory='F',chambers=2,health='M',education='M',pension='M',unemployment='I',tax='T',local='A',safety='F',court='H',land='M',currency=('LDV','ラデーヴァ・セリ'),language='ラデ語',industry='港湾共同事務・物流・サービス'),
'P145':dict(form='CM',territory='S',chambers=1,health='T',education='P',pension='B',unemployment='A',tax='T',local='D',safety='C',court='M',land='S',currency=('TML','タルミール・ナク'),language='タルミ語',industry='水源・貯留設備・港湾サービス'),
'P146':dict(form='PE',territory='S',chambers=1,health='T',education='P',pension='B',unemployment='M',tax='M',local='D',safety='C',court='L',land='M',currency=('KDM','カディーム・エル'),language='カディ語',industry='共同設備・沿岸生活サービス・技術教育'),
'P147':dict(form='CO',territory='S',chambers=1,health='C',education='V',pension='C',unemployment='C',tax='L',local='D',safety='C',court='M',land='C',currency=('TMS','テルマリス・トル'),language='テルマ語',industry='地域共同事務・工芸・住居/生活サービス、輸入契約調査')
}
old_codes={x['institutions']['currency_candidate']['code'] for x in old.values()}
assert all(x['currency'][0] not in old_codes for x in new.values()) and len({x['currency'][0] for x in new.values()})==5
landlabels={r['profile_id']:r['profile_ja'] for r in land.values()}
def choose_hook(r,econ):
 # Local survey/creation seed, not a claim of actual historical origin; no Earth national stereotypes.
 h=float(r['Hstrict_median_height_m']);c=int(r['coastal_cells']);a=float(r['design_land_km2']);city=r['old_major_city_name'] or r['old_government_seat_name'] or r['name_candidate']
 # two distinct anchors selected by data, keep trace of the rule.
 if h>500 and c>0:default=('山地と沿岸の交換','高地工芸、移動・港の文化資料')
 elif h>500:default=('高地の移動と地域自治','高地の建築・市場・道具')
 elif c>0 and a<1500:default=('小規模沿岸生活・共同利用','沿岸市場、生活資料・防災記録')
 elif c>0:default=('沿岸交通と地域市場','港の交流、食・工芸・地元資料')
 else:default=('内陸生活圏と水/交通の調査','地域市場・生活道・水管理記録')
 if '農業' in econ: secondary='加工品・地域の食材の比較市場'
 elif '水管理' in econ: secondary='水の共同利用の記録と工芸'
 elif '工芸' in econ: secondary='工房と道具の公開展示'
 elif '製造' in econ or '工業' in econ: secondary='地域工場と修理技能の公開'
 elif '商業' in econ or '物流' in econ: secondary='物流と小商店の交流'
 else:secondary='住民の口承、学習と交流'
 return default[0],f'{city}の地域交流市（仮）',default[1]+'・'+secondary
detail=[];table=[];history=[];audit=[]
forms=collections.Counter();territories=collections.Counter()
for cid,r in sorted(cur.items(), key=lambda t:(t[0][0],int(t[0][1:]))):
 z=old.get(cid);d=draft.get(cid)
 if z:
  h=z['history_culture'];i=z['institutions'];e=z['economy'];v=h['prototype'];n=None
  form=i['constitutional_form_candidate'];territory=i['territorial_form_candidate'];chambers=int(independent['govern'][cid]['legislature_chambers']);svcids=i['service_policy_candidate'];tax=i['fiscal_candidate']['tax'];local=i['fiscal_candidate']['local'];ps=i['justice_candidate']['public_safety'];court=i['justice_candidate']['court'];lr=i['land_rights_candidate'];currency=i['currency_candidate'];lang=v['standard_candidate'] if v else '';language_id=v['language_id'] if v else '';family=v['language_family_id'] if v else '';contact=v['contact_language_ids'] if v else [];legacy_history=v['history_context_ids'] if v else [];relation=v['relation'] if v else 'none';nearest=h['nearest_history_survey'];policy_status='W101_legacy_candidate_preserved';nearest_sem='context_not_ancestry';econ=industry[cid]['existing_industry_direction']
  politics=v['political_direction'] if v else '';cult=v['cultural_direction'] if v else '';geogforum=independent['international'][cid]['geographic_forum'];international=i['international_interest_candidate'];seatid=i['government_seat_candidate'];seat=i['government_seat_display_ja'];oldpop=z['people']['population_candidate'];landcap=land[cid]['territory_km2'];wage=e['wage_80h_index'];price=e['common_basket_price_index']
 else:
  n=new[cid];form=n['form'];territory=n['territory'];chambers=n['chambers'];svcids={k:n[k] for k in ['health','education','pension','unemployment']};tax=n['tax'];local=n['local'];ps=n['safety'];court=n['court'];lr=n['land'];currency={'id':'CUR-'+cid,'code':n['currency'][0],'name':n['currency'][1],'shared':False};lang=n['language'];language_id='LC-'+cid;family='';contact=[];legacy_history=[];relation='none';nearest='';policy_status='new_authored_candidate_not_adopted';nearest_sem='no_geographic_history_link_confirmed';econ=n['industry'];politics='';cult='';geogforum='';international={};seatid='';seat=r['old_government_seat_name'];oldpop=None;landcap=None;wage=price=None
 assert form in gov['forms'] and territory in gov['territorial'] and tax in fis['tax_profiles'] and local in fis['local_profiles'] and ps in jus['public_safety'] and court in jus['court']
 assert all(svcids[k] in svc['domains'][k] for k in svcids)
 forms[form]+=1;territories[territory]+=1
 anchor,event,place=choose_hook(r,econ)
 if d:
  anchor=d['predecessor_draft'];event=d['culture_event_draft'];place=d['community_place_draft'];draft_scope='individually_authored_country_draft'
  tags=[]
  for k,field,interval in [(1,'predecessor_draft',[-7200,-1301]),(2,'transition_draft',[-1300,-111]),(3,'modern_draft',[-110,-1])]:
   eid=f'{cid}-HD{k:02d}';history.append(dict(event_id=eid,country_id=cid,relative_year_range=interval,event=d[field],candidate_parent_ids=tags[-1:] if tags else [],legacy_context_refs=legacy_history if k==1 else [],legacy_context_relation=relation,verified=False,formal=False,year_exact=None,month=None,day=None));tags.append(eid)
 else:
  draft_scope='geography_industry_survey_seed_individual_history_unwritten';tags=[]
 zrow=dict(country_id=cid,name=r['name_candidate'],grid_index=int(r['grid_index']),population_P0=int(pop0[cid]['total']),urban_P0=int(pop0[cid]['urban']),population_P1_diagnostic=int(r['P1_total']),urban_P1_diagnostic=int(r['P1_urban']),population_W101_old=oldpop,governance_form_id=form,governance_form=gov['forms'][form]['ja'],territorial_form_id=territory,territorial_form=gov['territorial'][territory]['ja'],legislature_chambers_candidate=chambers,government_seat_name_candidate=seat,government_seat_old_id=seatid,seat_location_actual=False,government_head_candidate=gov['forms'][form]['head'],executive_candidate=gov['forms'][form]['executive'],participation_candidate=gov['forms'][form]['participation'],services=svcids,service_labels={k:svc['domains'][k][v]['label_ja'] for k,v in svcids.items()},fiscal={'tax':tax,'local':local,'tax_label':fis['tax_profiles'][tax]['label_ja'],'local_label':fis['local_profiles'][local]['label_ja'],'resource_income_verified':False},justice={'safety':ps,'court':court,'safety_label':jus['public_safety'][ps]['ja'],'court_label':jus['court'][court]['ja']},land_profile=lr,land_label=landlabels[lr],currency=currency,international_candidate=international,calendar='RE2301; local calendar not finalized',geographic_forum_candidate=geogforum,ratified_orgs=[],history_legacy_context=legacy_history,history_context_relation=relation,nearest_history_survey=nearest,nearest_semantics=nearest_sem,language_name_candidate=lang,language_id_candidate=language_id,language_family_candidate=family,language_contact_candidate=contact,language_distribution_actual=None,religion_actual=None,old_political_direction=politics,old_cultural_direction=cult,industry_survey=econ,history_fictional_proposal_ids=tags,culture_draft_idea=event,culture_venue_or_idea=place,history_survey_anchor=anchor,history_culture_scope=draft_scope,policy_status=policy_status,formal_history=False,actual_institution_ids=None,formal_country=False,actual_supply_capacity=None)
 detail.append(zrow)
 table.append(dict(country_id=cid,name=r['name_candidate'],grid_index=r['grid_index'],P0_population=zrow['population_P0'],P1_diagnostic=zrow['population_P1_diagnostic'],planet_geography_reference=r['earth_geography_reference'],continent=r['continent_old'],government=gov['forms'][form]['ja'],territory=gov['territorial'][territory]['ja'],seat_name_candidate=seat,seat_old_id=seatid,currency=currency['name'],currency_code=currency['code'],health=svc['domains']['health'][svcids['health']]['label_ja'],education=svc['domains']['education'][svcids['education']]['label_ja'],pension=svc['domains']['pension'][svcids['pension']]['label_ja'],unemployment=svc['domains']['unemployment'][svcids['unemployment']]['label_ja'],tax=fis['tax_profiles'][tax]['label_ja'],local=fis['local_profiles'][local]['label_ja'],justice=jus['court'][court]['ja'],land=landlabels[lr],language_candidate=lang,language_family=family,history_context=','.join(legacy_history),context_relation=relation,nearest_survey_only=nearest,industry=econ,history_survey_anchor=anchor,cultural_candidate=event,place_or_review=place,scope=draft_scope,policy_status=policy_status,actual_history='',actual_capacity=''))
 assert r['name_candidate']==zrow['name']
 audit.append(dict(country_id=cid,source_name_matches=True,old_institutions_preserved=bool(z),new_policy_candidate=not bool(z),formal=False,legacy_ancestry_inferred_from_nearest=False,actual_capacity_verified=False))
# fixed chronology mapped to the now adopted ring era. Old year precision and IDs preserved.
oldh=j('events');events=oldh['events']+oldh['exchange_events'];idx={e['event_id']:e for e in events};assert len(idx)==82 and len(oldh['regions'])==17
def ring(y):
 a=2301+y
 return 'RE'+str(a) if a>=1 else 'PRE'+str(1-a)
chron=[]
for e in events:
 y=e['time_relative_world_year']
 assert all(q in idx and idx[q]['time_relative_world_year']<=y for q in e['parents'])
 assert -8000<=y<=0
 chron.append(dict(event_id=e['event_id'],relative_year=y,ring_year=ring(y),year_start_world_day_relative=y*56,year_end_exclusive_world_day_relative=(y+1)*56,month='',day='',parents=','.join(e['parents']),scope=e.get('region_id',','.join(e.get('regions',[]))),description=e['description'],source='W67',formal=False,condition_verified=False))
assert next(x for x in chron if x['event_id']=='CV01-E2')['ring_year']=='PRE4900'
assert next(x for x in chron if x['event_id']=='EX06')['ring_year']=='RE1'
# Proposed calendar-adoption event remains distinct from old exchange.
chron.append(dict(event_id='CAL-DRAFT-2221',relative_year=-80,ring_year='RE2221',year_start_world_day_relative=-80*56,year_end_exclusive_world_day_relative=-79*56,month='',day='',parents='EX06 (context only, no adoption)',scope='world candidate',description='国際交易・交通・通信・行政で環暦の換算規則を共同標準化する候補。各国の採用/地方暦は別',source='W68',formal=False,condition_verified=False))
assert len(history)==111
for i in range(0,len(table),30):put(f'country-society-{i//30+1:02}.tsv',table[i:i+30])
for i in range(0,len(detail),12):
 (P/f'country-dossier-{i//12+1:02}.jsonl').write_text('\n'.join(json.dumps(x,ensure_ascii=False,separators=(',',':')) for x in detail[i:i+12])+'\n')
put('world-history-ring-years.tsv',chron)
for i in range(0,len(history),30):
 (P/f'individual-history-drafts-{i//30+1:02}.jsonl').write_text('\n'.join(json.dumps(x,ensure_ascii=False,separators=(',',':')) for x in history[i:i+30])+'\n')
put('country-source-audit.tsv',audit)
summary=dict(countries=177,w101_172_pinned=True,old_country_names_exact=172,new5_candidate_profiles=5,old_policy_codes_preserved=172,world_historical_regions=17,old_chronology_ids_preserved=82,world_calendar_proposal_only=1,individually_authored_country_drafts=37,individual_draft_event_count=111,survey_only_other_countries=140,old_language_prototypes=30,new_language_name_candidates=5,language_other_unknown=142,governance_candidates=dict(forms),territorial_candidates=dict(territories),ratified_organizations=0,actual_institutions_verified=0,P0_population=sum(int(x['total']) for x in pop0.values()),P1_diagnostic_population=sum(int(x['P1_total']) for x in cur.values()),actual_country_legal_adoption=False)
(P/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
print(json.dumps(summary,ensure_ascii=False,indent=2))
