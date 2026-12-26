import json,csv,hashlib,collections
from pathlib import Path
D=Path(__file__).resolve().parent
load=lambda p:json.loads((D.parent/p).read_text())
def put(name,data): (D/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
G=load('world-governance-r01/country-governance-candidates.json')
E={r['country_id']:r for r in load('world-economy-r01/country-economic-candidates.json')}
# Policy inputs, not observed spending, enrollment, coverage or legal entitlements.
sources=['general_tax','mandatory_pool','voluntary_pool','direct_household','community_external']
health={
'T':('税財源・公共契約中心',[70,10,5,10,5],'居住要件＋基本給付; 公立・契約民間'),
'S':('社会保険・公費補完',[25,50,10,10,5],'加入・公費補完対象; 公立・契約民間'),
'M':('公費・保険・民間混合',[35,25,15,20,5],'基礎給付と追加契約を区分'),
'C':('地域・世帯・公費補完',[30,10,10,30,20],'地域共同・公費対象・契約を区分')}
education={
'P':('公費基礎教育・選択校併存',[80,0,0,15,5],'基本教育の居住・年齢要件、上級課程は別枠'),
'M':('公私・助成契約併用',[55,0,0,40,5],'学校ごとに受入条件・助成・学費'),
'V':('地域・職業教育・公費基礎',[50,0,0,25,25],'地域校・企業実習・基礎教育; 職業課程別枠')}
pension={
'B':('基礎年金＋任意積立',[65,15,15,0,5],'年齢・居住で基礎給付、積立別枠'),
'I':('拠出年金＋最低保障',[25,60,10,0,5],'年齢・拠出履歴、最低保障は別申請'),
'M':('公費・職域・個人積立併用',[30,35,25,0,10],'各制度の履歴と条件を独立判定'),
'C':('地域・家族支援＋公費補完',[45,10,10,0,35],'公費対象と本人が同意した支援を区分')}
unemployment={
'I':('雇用保険＋再就職支援',[30,60,0,0,10],'離職理由・拠出履歴・求職状態・期間'),
'A':('所得審査型＋公共就業支援',[80,10,0,0,10],'所得・資産・居住・期間; 実際の支給資金'),
'M':('拠出・所得審査の二層',[45,45,0,0,10],'保険対象を先に判定; 不足分は別審査'),
'C':('地域・雇用主・公費支援',[40,15,15,0,30],'契約・共同体・公費それぞれの対象')}
domains={'health':health,'education':education,'pension':pension,'unemployment':unemployment}
def template(x):
 return {k:{'label_ja':v[0],'planning_finance_percent':dict(zip(sources,v[1])),'eligibility_direction_ja':v[2]} for k,v in x.items()}
put('service-policy-templates.json',{'status':'fictional design inputs, NOT observed funding or legal entitlements','funding_axes':sources,'domains':{k:template(v) for k,v in domains.items()},'separate_dimensions':['eligibility','funding source','pool membership','provider ownership','operator','capacity','access route','price','quality','actual delivery','appeal','effective version'],'extensions':['disability','child_family','maternity','injury_sickness','survivors','housing','long_term_care']})
def pick(cid,domain,opts):
 return sorted(opts)[int(hashlib.sha256(f'LIVS-W81-v1:{cid}:{domain}'.encode()).hexdigest()[:12],16)%len(opts)]
rows=[]
for g in G:
 cid=g['country_id'];e=E[cid]
 assignments={d:pick(cid,d,v) for d,v in domains.items()}
 if cid=='N08': assignments={'health':'S','education':'P','pension':'I','unemployment':'M'}
 row={k:g[k] for k in ['country_id','country_ja','population','urban_population','constitutional_form_id','territorial_form_id','government_seat_id']}
 row.update(currency_code=e['currency_code'],**{d+'_policy':v for d,v in assignments.items()},basis='Minashiro authored example' if cid=='N08' else 'Independent reproducible candidate; history and fiscal review pending',policy_version='W81-R01',actual_eligibility_verified=False,actual_capacity_verified=False,actual_funding_verified=False,legal_adoption=False)
 rows.append(row)
assert len(rows)==len({r['country_id'] for r in rows})==172
assert sum(r['population'] for r in rows)==500_000_000
assert sum(r['urban_population'] for r in rows)==350_000_000
assert all(sum(t[1])==100 for v in domains.values() for t in v.values())
assert all(r['currency_code']==E[r['country_id']]['currency_code'] for r in rows)
put('country-service-candidates.json',rows)
with (D/'country-service-candidates.tsv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=rows[0],delimiter='\t');w.writeheader();w.writerows(rows)
put('policy-distribution.json',{'countries':len(rows),'population':sum(r['population'] for r in rows),'urban_population':sum(r['urban_population'] for r in rows),'counts':{d:dict(collections.Counter(r[d+'_policy'] for r in rows)) for d in domains},'distinct_combinations':len({tuple(r[d+'_policy'] for d in domains) for r in rows}),'minashiro':next(r for r in rows if r['country_id']=='N08'),'verified_capacities':0,'legal_adoptions':0})
