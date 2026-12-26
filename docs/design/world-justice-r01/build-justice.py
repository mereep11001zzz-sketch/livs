from pathlib import Path
import json,csv,hashlib,collections
D=Path(__file__).resolve().parent
load=lambda p:json.loads((D.parent/p).read_text())
def put(n,x):(D/n).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
G=load('world-governance-r01/country-governance-candidates.json')
F={r['country_id']:r for r in load('world-fiscal-r01/country-fiscal-candidates.json')}
# No real countries, incident rates, rankings, criminal operations, or actual rights inferred.
police={
 'N':('全国共通の治安組織','国の機関が地域の窓口を担当、地域自治組織は支援'),
 'R':('地域治安＋国家連携','地域組織が地域内を担当、広域は国家機関と連携'),
 'F':('連邦・構成地域の分担','連邦と構成地域の権限を別に記録し、管轄競合は手続で解決'),
 'C':('小規模共同・地域連携','地域の窓口と複数地域の共同サービス、司法は独立')}
court={
 'L':('成文法・階層的司法','地域裁判所→上級審・独立審査'),
 'P':('判例・成文法併用','法と先例の適用根拠を記録、上訴・独立審査'),
 'H':('複数地域法・共通上級審','地域法との権限関係、独立審査・管轄の調整'),
 'M':('成文法・地域調停併用','民事で任意の調停、司法判断と上訴は独立')}
base_roles=['emergency_intake','public_safety','independent_prosecution','independent_court','legal_aid','victim_support','corrections_reintegration','civil_mediation','oversight']
put('justice-templates.json',{'status':'fictional governance candidates only','public_safety':{k:{'ja':v[0],'responsibilities':v[1]} for k,v in police.items()},'court':{k:{'ja':v[0],'responsibilities':v[1]} for k,v in court.items()},'required_roles':base_roles,'shared_record_types':['world_event_private','report','observation','evidence_reference','case','jurisdiction','authorization','hearing','decision','appeal','support_request','fulfillment','audit_event'],'constraints':['fact_vs_belief','presumption_of_innocence','independent_hearing','comprehensible_notice','access_to_counsel_and_interpreter','privacy_and_rights','voluntary_mediation','support_not_conditioned_on_conviction','correctable_record','law_version']})
def pick(cid,axis,options):return sorted(options)[int(hashlib.sha256(f'LIVS-W83:{cid}:{axis}'.encode()).hexdigest()[:12],16)%len(options)]
rows=[]
for g in G:
 cid=g['country_id'];f=F[cid]
 allowed_pol={'F':['F','R'],'D':['N','R'],'U':['N','R'],'S':['C','N','R']}[g['territorial_form_id']]
 allowed_law={'F':['L','P','H','M'],'D':['L','P','H','M'],'U':['L','P','M'],'S':['L','P','H','M']}[g['territorial_form_id']]
 p='R' if cid=='N08' else pick(cid,'public_safety',allowed_pol)
 c='L' if cid=='N08' else pick(cid,'court',allowed_law)
 r={k:g[k] for k in ['country_id','country_ja','population','urban_population','territorial_form_id','constitutional_form_id','government_seat_id']}
 r.update(currency_code=f['currency_code'],fiscal_profile=f['tax_profile'],local_finance=f['local_profile'],public_safety_profile=p,court_profile=c,role_contract_ids=base_roles,policy_version='W83-R01',basis='Minashiro authored / fictional scenario' if cid=='N08' else 'reproducible candidate pending local law and history',facility_ids=[],actual_rules_adopted=False,actual_personnel_verified=False,actual_capacity_verified=False,crime_rate=None)
 rows.append(r)
assert len(rows)==len({r['country_id'] for r in rows})==172
assert sum(r['population'] for r in rows)==500000000 and sum(r['urban_population'] for r in rows)==350000000
assert all(r['currency_code']==F[r['country_id']]['currency_code'] for r in rows)
put('country-justice-candidates.json',rows)
with (D/'country-justice-candidates.tsv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=rows[0],delimiter='\t');w.writeheader();w.writerows([{**r,'role_contract_ids':','.join(r['role_contract_ids']),'facility_ids':''} for r in rows])
put('justice-distribution.json',{'countries':len(rows),'population':500000000,'public_safety_counts':dict(collections.Counter(r['public_safety_profile'] for r in rows)),'court_counts':dict(collections.Counter(r['court_profile'] for r in rows)),'combination_count':len({(r['public_safety_profile'],r['court_profile']) for r in rows}),'minashiro':next(r for r in rows if r['country_id']=='N08'),'actual_facilities_verified':0,'actual_laws_verified':0})
