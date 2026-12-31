from pathlib import Path
import csv,json,collections as C,hashlib,datetime
P=Path(__file__).resolve().parent; B=P.parent
sources={}
def read(p):
 p=B/p;b=p.read_bytes();sources[str(p.relative_to(B))]=hashlib.sha256(b).hexdigest();return b.decode('utf-8-sig')
def t(p): return list(csv.DictReader(read(p).splitlines(),delimiter='\t'))
def j(p):return json.loads(read(p))
def index(rows,key='country_id'):
 d={x[key]:x for x in rows};assert len(d)==len(rows);return d
def write(p,rows):
 with (P/p).open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
D=index([json.loads(s) for p in sorted((B/'livs-history-society-r01').glob('country-dossier-*.jsonl')) for s in read(str(p.relative_to(B))).splitlines()])
I=index(t('livs-history-society-r05/all-177-index.tsv')); L=index(t('livs-founding-history-r02/countries-177-lineage.tsv')); R=index(t('livs-region-seat-site-r01/177-region-ledger.tsv')); SE=index(t('livs-region-seat-site-r01/5-government-final-design-candidates.tsv')); UN=index(t('livs-region-seat-site-r01/8-unresolved-conditions.tsv'))
A='livs-international-design-r01/'
C0=index(t(A+'177-currency-ledger.tsv')); IO=t(A+'177-7-IO-profiles.tsv'); RF=index(t(A+'177-RF-invitation-profiles.tsv')); CH=index(t(A+'13-charters.tsv'),'organization_id'); CU=index(t(A+'6-shared-currency-charters.tsv'),'currency_id'); CS=index(t(A+'40-currency-member-schedules.tsv')); TR=index(t(A+'15-treaty-design-candidates.tsv'),'treaty_id'); TS=t(A+'105-treaty-lifecycle-candidates.tsv'); BI=t(A+'bilateral-integrated-pairs.tsv'); HI=t('livs-history-transmission-r01/259-transmission-chains.tsv')
legacy={n:index(t('livs-history-society-r01/source/'+n+'.tsv')) for n in ['govern','fiscal','services','justice','international']}
rules=json.loads((P/'rules.json').read_text())
assert len(D)==177 and all(set(y)==set(D) for y in [I,L,R,C0,RF]);assert len(UN)==8 and len(SE)==5 and len(CS)==40 and len(IO)==1239 and len(TS)==105 and len(BI)==370 and len(HI)==259
assert sum(x['population_P0'] for x in D.values())==500000000 and sum(x['urban_P0'] for x in D.values())==350000000
def get(x,key):
 for k in key.split('.'):x=x[k]
 return x
def s(x):return str(x)
def fals(x):return x in (False,'False','false')
def sha(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
approval={'PR':'内閣交渉・議会承認・批准権限者','PE':'大統領交渉・議会承認・批准権限者','SP':'大統領・内閣の担当権限分担・議会承認・批准権限者','CO':'評議会決議・選任代表・批准権限者','CM':'議会信任内閣・議会承認・憲章上の批准権限者','CA':'選任行政・代表評議機関・批准権限者'}
fields={'govern':{'country_ja':'name','constitutional_form_id':'governance_form_id','territorial_form_id':'territorial_form_id','legislature_chambers':'legislature_chambers_candidate','government_seat_id':'government_seat_old_id','population':'population_W101_old'},'fiscal':{'country_ja':'name','constitutional_form_id':'governance_form_id','territorial_form_id':'territorial_form_id','government_seat_id':'government_seat_old_id','currency_code':'currency.code','tax_profile':'fiscal.tax','local_profile':'fiscal.local','health_policy':'services.health','education_policy':'services.education','pension_policy':'services.pension','unemployment_policy':'services.unemployment','population':'population_W101_old'},'services':{'country_ja':'name','constitutional_form_id':'governance_form_id','territorial_form_id':'territorial_form_id','government_seat_id':'government_seat_old_id','currency_code':'currency.code','health_policy':'services.health','education_policy':'services.education','pension_policy':'services.pension','unemployment_policy':'services.unemployment','population':'population_W101_old'},'justice':{'country_ja':'name','constitutional_form_id':'governance_form_id','territorial_form_id':'territorial_form_id','government_seat_id':'government_seat_old_id','currency_code':'currency.code','fiscal_profile':'fiscal.tax','local_finance':'fiscal.local','public_safety_profile':'justice.safety','court_profile':'justice.court','population':'population_W101_old'},'international':{'country_ja':'name','currency_code':'currency.code','geographic_forum':'geographic_forum_candidate','population':'population_W101_old'}}
compare=[]
for nm,tbl in legacy.items():
 assert len(tbl)==172 and set(D)-set(tbl)==set(SE)
 for co,row in tbl.items():
  for k,v in fields[nm].items():
   compare.append(dict(country_id=co,source=nm,field=k,source_value=row[k],dossier_value=s(get(D[co],v)),match=row[k]==s(get(D[co],v))))
for co,x in D.items():
 for key,v in [('name','name'),('government','governance_form'),('territory','territorial_form'),('seat_name','government_seat_name_candidate'),('seat_id','government_seat_old_id'),('currency_code','currency.code'),('population_P0','population_P0')]:
  compare.append(dict(country_id=co,source='current_index',field=key,source_value=I[co][key],dossier_value=s(get(x,v)),match=I[co][key]==s(get(x,v))))
 for k,v in [('current_regime','governance_form'),('current_territorial_form','territorial_form'),('name','name')]:
  compare.append(dict(country_id=co,source='lineage',field=k,source_value=L[co][k],dossier_value=s(get(x,v)),match=L[co][k]==s(get(x,v))))
write('source-field-audit.tsv',compare)
# Verify charter and treaty payload hashes; same hash does not imply adoption.
for filename,by,key in [('13-charter-texts.json',CH,'organization_id'),('6-shared-currency-charter-texts.json',CU,'currency_id'),('15-treaty-texts.json',TR,'treaty_id')]:
 docs=j(A+filename)
 for x in docs:
  h=x.pop('text_sha256');assert h==sha(x)==by[x[key]]['text_sha256'],(filename,x[key])
# Currency correction, exact membership not string-prefix.
currency=[];issues=[];profile=[];long=[];byio=C.defaultdict(list);byhi=C.defaultdict(list);bybi=C.Counter();bytr=C.Counter()
def issue(co,kind,old,new,reason):
 issues.append(dict(country_id=co,name=D[co]['name'],kind=kind,old=old,new=new,reason=reason))
for x in IO: byio[x['country_id']].append(x)
for x in HI:
 byhi[x['country_id']].append(x);assert x['predecessor_id']==L[x['country_id']]['predecessor_entity_candidate'];assert int(x['modern_regime_year'])==int(L[x['country_id']]['proposed_regime_transition_year'])
for x in BI:bybi.update([x['country_a'],x['country_b']]);assert all(fals(x[k]) for k in ['signed','ratified','effective','crossing_rights'])
for x in TR.values():bytr.update([x['country_a'],x['country_b']]);assert all(fals(x[k]) for k in ['actual_signed','actual_ratified','actual_effective'])
def version(c):return int(L[c]['proposed_regime_transition_year'])
def route(c):return approval[D[c]['governance_form_id']]
assert len({(x['country_id'],x['organization_id']) for x in IO})==1239
schedule=[]
for x in IO:
 co=x['country_id'];h=CH[x['organization_id']]
 assert x['domestic_approval_route']==route(co) and int(x['earliest_discussion_year'])>version(co) and int(x['earliest_accession_year'])>=int(h['earliest_effective_year'])
 assert fals(x['actual_member']) and fals(x['actual_vote'])
 if co in legacy['international']:assert x['participation_status_candidate']==legacy['international'][co][x['organization_id']]
 schedule.append(dict(country_id=co,entity_id=x['organization_id'],kind='IO',phase_count=0,body_hash=h['text_sha256'],earliest_year=x['earliest_accession_year'],required_authority=route(co),status='invitation_only',actual_effective=False))
for co,x in RF.items():
 h=CH[x['proposed_forum_invitation']]
 assert x['domestic_approval_route']==route(co) and int(x['earliest_discussion_year'])>version(co) and fals(x['actual_member'])
 if co in legacy['international']:assert x['prior_forum_invitation']==legacy['international'][co]['geographic_forum']==x['proposed_forum_invitation']
 schedule.append(dict(country_id=co,entity_id=x['proposed_forum_invitation'],kind='RF',phase_count=0,body_hash=h['text_sha256'],earliest_year=max(int(h['earliest_effective_year']),version(co)+1),required_authority=route(co),status='invitation_only',actual_effective=False))
for co,x in CS.items():
 h=CU[x['currency_id']];assert co in h['countries'].split(';') and x['currency_id']==C0[co]['currency_id']
 assert x['approval_route']==route(co) and x['subject_to_same_text_sha256']==h['text_sha256']
 y=[int(x[k]) for k in ['current_version_candidate_year','consultation_candidate_year','domestic_approval_candidate_year','ratification_candidate_year','clearing_trial_candidate_year','issue_effect_candidate_year']]
 assert y[0]==version(co) and all(a<b for a,b in zip(y,y[1:])),(co,y)
 schedule.append(dict(country_id=co,entity_id=x['currency_id'],kind='currency',phase_count=5,body_hash=h['text_sha256'],earliest_year=y[-1],required_authority=route(co),status='schedule_only',actual_effective=False))
for tid,x in TR.items():
 parties={x['country_a'],x['country_b']};rows=[q for q in TS if q['treaty_id']==tid]
 assert len(rows)==7 and {q['country_id'] for q in rows}==parties|{'joint'}
 for q in rows:
  assert q['required_version']==x['text_sha256'] and fals(q['actual_record'])
  day=(int(q['year'])-2301)*365+sum([31,28,31,30,31,30,31,31,30,31,30,31][:int(q['month'])-1])+int(q['day'])-1
  assert day==int(q['world_day']) # dates used before March in leap years or no offset issue? fixed below
  if q['country_id']!='joint':
   assert q['required_domestic_authority']==route(q['country_id']) and int(q['year'])>version(q['country_id'])
 for co in sorted(parties):
  q=sorted([q for q in rows if q['country_id']==co],key=lambda q:int(q['world_day']))
  assert len(q)==3 and int(q[-1]['world_day'])<int(x['effect_world_day'])
  schedule.append(dict(country_id=co,entity_id=tid,kind='treaty',phase_count=3,body_hash=x['text_sha256'],earliest_year=x['effect_candidate'].split('-')[0],required_authority=route(co),status='schedule_only',actual_effective=False))
write('1486-international-approval-conditions.tsv',schedule)
# Country-wide rules, grounded by original code and current facts.
DOMAIN=[
 ('01_constitution','governance','governance_form_id','governance_form','law version; authority; quorum; effective date','選挙・法改正・議会・政策'),
 ('02_jurisdiction','territory','territorial_form_id','territorial_form','territorial scope; allocation of powers; local consent','国・地方予算・地域施策'),
 ('03_tax','tax','fiscal.tax','fiscal.tax_label','statute; taxable fact; rate; basis; tax residency','事業・給与・売買・税金'),
 ('04_local_finance','local','fiscal.local','fiscal.local_label','appropriation; allocation; receipts; no double counting','地方施策・公共施設'),
 ('05_health','health','services.health','service_labels.health','eligibility; provider; funds; appointment; recovery skill','医師の技量による回復速度。治療・リハビリ強制なし'),
 ('06_education','education','services.education','service_labels.education','age and eligibility; school seat; funding; term','学業・入学・訓練。自律進行・委任'),
 ('07_pension','pension','services.pension','service_labels.pension','age; eligibility; contribution records; earmarked funds','退職後生活・受給'),
 ('08_employment_support','unemployment','services.unemployment','service_labels.unemployment','eligibility; job/contribution/income evidence; budget','失職後の復帰・職業支援'),
 ('09_public_safety','safety','justice.safety','justice.safety_label','jurisdiction; authority; evidence; staff capacity','ゲーム内治安・指名手配・救援・権限'),
 ('10_court','court','justice.court','justice.court_label','case; applicable law version; jurisdiction; evidence; independent judge','裁判・取消・補償・復帰'),
 ('11_land','land','land_profile','land_label','parcel; owners; use right; authority; permission; capacity','住宅・土地・建築・農業')]
for co in sorted(D):
 x=D[co]; cc=C0[co]; shared=cc['currency_id'] in CU
 assert shared==(co in CS)==x['currency']['shared'];assert cc['currency_id']==x['currency']['id'] and cc['code']==x['currency']['code']
 if cc['shared']!=str(shared):issue(co,'currency_shared_flag',cc['shared'],str(shared),'CUR- は独立通貨。共同通貨は6機構の完全一致IDかつ加盟候補台帳で照合')
 currency.append({**cc,'shared':str(shared),'old_code_preserved':str(co in legacy['international']),'prior_shared':cc['shared'],'formal':False})
 if co not in legacy['govern']:
  issue(co,'new_country_no_legacy','missing','individual draft','旧W101には存在しない。新規原本の法・座標・財源は候補')
  if cc['old_code_preserved']=='True':issue(co,'currency_provenance_flag','True','False','旧通貨登録のない5国。既存設計候補のコードを保持するがW101由来ではない')
 if co in legacy['govern'] and x['population_P0']!=x['population_W101_old']:issue(co,'population_version',x['population_W101_old'],x['population_P0'],'旧W101の制度コードを残すが、人口はP0に差し替え。旧人口あたり予算の転用禁止')
 if 'C'+RF[co]['proposed_forum_invitation'][-1]!=R[co]['proposed_label'][:2]:issue(co,'region_forum_distinction',R[co]['proposed_label'],RF[co]['proposed_forum_invitation'],'地理と地域交流招待は別。招待を地理・加盟へ変換しない')
 if co in UN:issue(co,'site_unresolved','coarse geography','blocked','生活拠点T6未成立。人口目標は居住・供給能力の実証ではない')
 assert len(byio[co])==7 and byhi[co]
 profile.append(dict(country_id=co,name=x['name'],region=R[co]['proposed_label'],constitution=x['governance_form_id'],territory=x['territorial_form_id'],chambers=x['legislature_chambers_candidate'],population_P0=x['population_P0'],urban_P0=x['urban_P0'],old_population=x['population_W101_old'],government_seat_candidate=x['government_seat_name_candidate'],seat_id_or_reference='W108-cell:'+SE[co]['proposed_cell'] if co in SE else x['government_seat_old_id'],seat_actual=False,version_year=version(co),tax=x['fiscal']['tax'],local=x['fiscal']['local'],**x['services'],**{k:x['justice'][k] for k in ['safety','court']},land=x['land_profile'],currency_id=cc['currency_id'],currency_code=cc['code'],shared=shared,RF_invitation=RF[co]['proposed_forum_invitation'],IO_participation_candidates=sum(q['participation_status_candidate']=='participation_candidate' for q in byio[co]),IO_observer_candidates=sum(q['participation_status_candidate']=='observer_candidate' for q in byio[co]),bilateral_candidate_count=bybi[co],specific_treaty_count=bytr[co],history_chain_count=len(byhi[co]),site_status='T6 unresolved' if co in UN else 'T6 candidate',actual_legal_adoption=False,actual_delivery_capacity=False))
 for dom,group,key,label,req,play in DOMAIN:
  k=get(x,key);rule=rules[group][k];long.append(dict(country_id=co,name=x['name'],domain=dom,profile_code=k,profile_label=get(x,label),candidate_rule=rule,required_evidence=req,player_experience=play,source_status=x['policy_status'],law_adopted=False,execution_verified=False))
 extra=[
 ('12_currency',cc['currency_id'],cc['currency_name'],'共同通貨の承認・清算・発行権限を別確認' if shared else '独立通貨の発行主体・通貨元帳を確認','version; issuer; legal tender; funds; FX where needed','買物・給与・送金、税制・査証は別'),
 ('13_io','7 IO','国際機関候補7件','招待・参加・オブザーバの候補。機関本文と国内承認、会員・投票権、拠出額を個別判定','charter; admission; budget; explicit consent','外交・国際支援・研究'),
 ('14_rf',RF[co]['proposed_forum_invitation'],'地域交流会招待','地理とは別の招待。参加を選択し、投票権・費用負担は別記','charter; admission; scope; budget','地域協力・交流'),
 ('15_treaty',str(bytr[co]),'個別条約候補件数','国際交渉・署名・国内承認・批准・発効・実施を別イベント','both parties; authority; same text hash; valid date; funding; capacity','条約によるサービスの変化'),
 ('16_border',str(bybi[co]),'二国間協議候補件数','接触面・外交候補と越境許可、査証・通関・交通経路は別','legal permission; visa/permit; route; provider capacity','旅行・移住・物流'),
 ('17_public_delivery','ORG','行政・施設・インフラ','予算・人員・施設の実供給を地域別に確保。未確認の給水・施設は使用可としない','appropriation; resources; provider; route; actual delivery','日常の利用と故障・混雑・復旧'),
 ('18_history',L[co]['current_state_id'],'現行政体候補','旧政体・伝承と現行法の版を分け、過去の行為は当時の管轄・法律版で評価','time validity; evidence; predecessor relation; no retroactive overwrite','歴史資料・家系・国家の変化')]
 for dom,k,label,rule,req,play in extra:
  long.append(dict(country_id=co,name=x['name'],domain=dom,profile_code=k,profile_label=label,candidate_rule=rule,required_evidence=req,player_experience=play,source_status='integrated design candidate',law_adopted=False,execution_verified=False))
write('177-country-institution-ledger.tsv',profile);write('3186-country-domain-conditions.tsv',long);write('177-currency-ledger-corrected.tsv',currency);write('country-specific-findings.tsv',issues)
# Typed role, version-effective and finite accounting scenarios: each country uses its own profile.
role_req={'PR':('cabinet','assembly'),'PE':('president','assembly'),'SP':('assigned_executive','assembly'),'CO':('council_delegate','council_resolution'),'CM':('confidence_cabinet','assembly'),'CA':('appointed_executive','representative_body')}
def commit_service(c,req,state):
 # All values synthetic: accepted requests are idempotent and debit a finite service pool.
 x=D[c];g=x['governance_form_id'];v=version(c);required=role_req[g]
 if req['id'] in state['receipts']:return 'already_committed'
 if req['country']!=c:return 'wrong_country'
 if req['version']!=v:return 'wrong_version'
 if req['day']<state['effective_day']:return 'before_effect'
 if tuple(req['roles'])!=required:return 'wrong_roles'
 if req['chamber_approvals']!=x['legislature_chambers_candidate']:return 'missing_chamber'
 if x['territorial_form_id'] in ('F','D','S') and req['local_service'] and not req['local_consent']:return 'missing_local_authority'
 if req['currency']!=C0[c]['currency_id']:return 'wrong_currency'
 if not req['eligible']:return 'ineligible'
 if req['amount']<=0 or state['funds']<req['amount']:return 'insufficient_funds'
 if state['slots']<1:return 'no_slot'
 state['funds']-=req['amount'];state['slots']-=1;state['receipts'].add(req['id']);return 'committed'
typed=[]
def newstate(c):return {'funds':1000,'slots':2,'receipts':set(),'effective_day':(version(c)-2301)*365+20}
for c in sorted(D):
 x=D[c];req={'id':'R1','country':c,'version':version(c),'day':(version(c)-2301)*365+20,'roles':role_req[x['governance_form_id']],'chamber_approvals':x['legislature_chambers_candidate'],'local_service':True,'local_consent':True,'currency':C0[c]['currency_id'],'eligible':True,'amount':400}
 scenarios=[('matched',{},'committed'),('wrong_country',{'country':'invalid'},'wrong_country'),('wrong_version',{'version':version(c)-1},'wrong_version'),('early_date',{'day':req['day']-1},'before_effect'),('wrong_actor_roles',{'roles':('private_person','private_person')},'wrong_roles'),('missing_chamber',{'chamber_approvals':0},'missing_chamber'),('wrong_currency',{'currency':'invalid'},'wrong_currency'),('ineligible',{'eligible':False},'ineligible'),('insufficient_funds',{'amount':1001},'insufficient_funds')]
 if x['territorial_form_id'] in ('F','D','S'):scenarios.append(('missing_local_consent',{'local_consent':False},'missing_local_authority'))
 for name,changes,expected in scenarios:
  state=newstate(c);result=commit_service(c,{**req,**changes},state);balanced=(state['funds']==(600 if expected=='committed' else 1000) and state['slots']==(1 if expected=='committed' else 2))
  typed.append(dict(country_id=c,scenario=name,expected=expected,actual=result,funds_remaining=state['funds'],slots_remaining=state['slots'],passed=balanced and result==expected))
 state=newstate(c)
 for name,q,expected,balance,slots in [('first',req,'committed',600,1),('retry',req,'already_committed',600,1),('second',dict(req,id='R2'),'committed',200,0),('third',dict(req,id='R3',amount=100),'no_slot',200,0)]:
  result=commit_service(c,q,state);typed.append(dict(country_id=c,scenario=name,expected=expected,actual=result,funds_remaining=state['funds'],slots_remaining=state['slots'],passed=result==expected and state['funds']==balance and state['slots']==slots))
write('typed-authority-and-service-fixtures.tsv',typed)
# Explicit boundary: even shared currency and treaty candidates provide no independent border right.
rights=[]
for c in sorted(D):
 for pair in [('currency_only',True,False,False,False,False),('treaty_only',False,True,False,False,False),('visa_no_route',False,False,True,False,True),('full',False,False,True,True,True)]:
  name,shared,ratified,permit,route_ok,capacity=pair
  got=permit and route_ok and capacity
  rights.append(dict(country_id=c,scenario=name,shared_currency=shared,ratified_treaty=ratified,entry_permission=permit,verified_route=route_ok,capacity=capacity,passage_allowed=got,expected=name=='full',passed=got==(name=='full')))
write('cross-border-rights-fixtures.tsv',rights)
# Actual check records, distinct from synthetic rules.
assert len(long)==177*18
assert sum(r['shared'] for r in profile)==40
assert len({r['currency_id'] for r in profile})==143
assert len(schedule)==1239+177+40+30
assert not any(r['law_adopted'] for r in long)
# Guard contract: booleans are supplied evidence in a synthetic test, NOT factual country records.
def decision(c,domain,e):
 # Validate no future-effective or wrong law, actor/jurisdiction, consent, finite resource/budget.
 if not e.get('law'):return 'no_effective_law'
 if not e.get('version'):return 'wrong_version'
 if not e.get('authority'):return 'unauthorized'
 if not e.get('jurisdiction'):return 'outside_jurisdiction'
 if domain in ('treaty','currency','io','rf') and not e.get('consent'):return 'no_ratification_or_admission'
 if domain in ('treaty','currency') and not e.get('same_hash'):return 'text_mismatch'
 if not e.get('time'):return 'before_effective_date'
 if domain in ('health','education','pension','unemployment','border','land') and not e.get('eligible'):return 'ineligible'
 if domain in ('safety','court') and not e.get('evidence'):return 'evidence_insufficient'
 if domain=='currency' and not e.get('issuer'):return 'issuer_unverified'
 if domain in ('border','delivery') and not e.get('route'):return 'no_verified_route'
 if domain in ('health','education','pension','unemployment','delivery','treaty','io','rf','currency','local') and not e.get('funds'):return 'budget_unavailable'
 if domain in ('health','education','delivery','border','safety','court','treaty','currency') and not e.get('capacity'):return 'capacity_unavailable'
 return 'eligible_to_execute'
base={k:True for k in 'law version authority jurisdiction consent same_hash time eligible evidence issuer route funds capacity'.split()}
tests=[]
for co in sorted(D):
 for dom in ['governance','territory','tax','local','health','education','pension','unemployment','safety','court','land','currency','io','rf','treaty','border','delivery','history']:
  # actual record: missing law → no execution, positive fixtures have EVERY gate true.
  cases=[('positive',{},'eligible_to_execute'),('actual_unadopted',{'law':False},'no_effective_law'),('wrong_version',{'version':False},'wrong_version'),('wrong_actor',{'authority':False},'unauthorized'),('outside_scope',{'jurisdiction':False},'outside_jurisdiction'),('before_date',{'time':False},'before_effective_date')]
  if dom in ('treaty','currency','io','rf'):cases += [('no_admission_or_ratification',{'consent':False},'no_ratification_or_admission')]
  if dom in ('treaty','currency'):cases += [('mismatched_text',{'same_hash':False},'text_mismatch')]
  if dom in ('health','education','pension','unemployment','border','land'):cases += [('ineligible',{'eligible':False},'ineligible')]
  if dom in ('safety','court'):cases += [('insufficient_evidence',{'evidence':False},'evidence_insufficient')]
  if dom=='currency':cases += [('unknown_issuer',{'issuer':False},'issuer_unverified')]
  if dom in ('border','delivery'):cases += [('route_unavailable',{'route':False},'no_verified_route')]
  if dom in ('health','education','pension','unemployment','delivery','treaty','io','rf','currency','local'):cases += [('no_funding',{'funds':False},'budget_unavailable')]
  if dom in ('health','education','delivery','border','safety','court','treaty','currency'):cases += [('no_capacity',{'capacity':False},'capacity_unavailable')]
  for name,changes,expected in cases:
   result=decision(co,dom,{**base,**changes});tests.append(dict(country_id=co,domain=dom,scenario=name,expected=expected,actual=result,passed=result==expected))
write('synthetic-guard-checks.tsv',tests)
summary=dict(countries=len(D),population=sum(x['population_P0'] for x in D.values()),urban=sum(x['urban_P0'] for x in D.values()),domains=len(long),field_checks=len(compare),field_matches=sum(x['match'] for x in compare),field_mismatches=sum(not x['match'] for x in compare),findings=dict(C.Counter(x['kind'] for x in issues)),governance=dict(C.Counter(x['constitution'] for x in profile)),territory=dict(C.Counter(x['territory'] for x in profile)),country_currency_count=len({x['currency_id'] for x in profile}),shared_countries=sum(x['shared'] for x in profile),independent_countries=sum(not x['shared'] for x in profile),IO=len(IO),RF=len(RF),currency_schedules=len(CS),treaty_party_schedules=30,treaty_phase_records=len(TS),all_approval_conditions=len(schedule),bilateral=len(BI),history=len(HI),synthetic_cases=len(tests),synthetic_pass=sum(x['passed'] for x in tests),typed_cases=len(typed),typed_pass=sum(x['passed'] for x in typed),border_cases=len(rights),border_pass=sum(x['passed'] for x in rights),actual_laws_adopted=0,actual_effective_treaties=0,actual_currency_adoption=0,actual_io_members=0,actual_budget_capacity_verified=0,production_authorization=False)
(P/'audit.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n');(P/'source-hashes.json').write_text(json.dumps(sources,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(summary,ensure_ascii=False,indent=2))
