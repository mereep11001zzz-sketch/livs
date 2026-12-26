import json,csv,hashlib,collections
from pathlib import Path
D=Path(__file__).resolve().parent
load=lambda p:json.loads((D.parent/p).read_text())
def put(p,x): (D/p).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
G=load('world-governance-r01/country-governance-candidates.json')
S={r['country_id']:r for r in load('world-public-services-r01/country-service-candidates.json')}
E={r['country_id']:r for r in load('world-economy-r01/country-economic-candidates.json')}
# Desired planning mix, not realized receipts. Payroll insurance remains separate.
axes=['personal_income','corporate_profit','goods_services','property','resource_rents','other_duties']
profiles={
 'D':('所得・資産中心',[35,15,20,20,0,10],[0,800,1600],[1800,900,50]),
 'C':('消費・事業中心',[20,20,45,10,0,5],[0,500,1200],[2200,1400,30]),
 'M':('複合税源',[30,20,30,15,0,5],[0,800,1600],[2000,1000,40]),
 'L':('土地・地方税源を重視',[20,15,25,35,0,5],[0,600,1400],[1800,800,80]),
 'T':('貿易・小規模事業中心',[20,20,30,10,0,20],[0,400,1000],[1500,800,30]),
 'R':('資源収益＋複合税源',[15,15,25,10,30,5],[0,500,1300],[2200,800,40])}
# resource revenue needs prospect context and actual production; no tax capacity inferred
# R is only a stress profile, conditional on exploitable resources and signed resource rights.
local={
 'A':('地方独自税源＋調整交付',[45,35,20]),
 'B':('共通税の歳入分配＋調整交付',[20,55,25]),
 'C':('中央税源＋目的別交付',[10,30,60]),
 'D':('小規模自治・共同サービス',[30,30,40])}
def pick(cid,what,options): return sorted(options)[int(hashlib.sha256(f'LIVS-W82-R01:{cid}:{what}'.encode()).hexdigest()[:12],16)%len(options)]
put('fiscal-templates.json',{'status':'fictional planning comparison only','tax_axes':axes,'tax_profiles':{k:{'label_ja':v[0],'planning_receipt_mix_percent':dict(zip(axes,v[1])),'test_personal_income_marginal_basis_points':v[2],'test_corporate_profit_consumption_property_rate_bp':v[3],'thresholds_and_property_assessment':None,'resource_production_verified':False} for k,v in profiles.items()},'local_profiles':{k:{'label_ja':v[0],'test_local_receipt_mix_percent':dict(zip(['own_source','shared_tax','transfer'],v[1]))} for k,v in local.items()},'other_domains':['social_insurance_funds','non_tax_fee','grant','dividend','asset_sale','borrowing_principal','interest','capital_investment','debt_principal_repayment'],'local_mix_note':'Scenario input, not computed revenue. Grants and shared tax are internal transfers in consolidated accounts.'})
rows=[]
for g in G:
 cid=g['country_id'];s=S[cid];e=E[cid]
 code='M' if cid=='N08' else pick(cid,'tax',profiles)
 # local form independently variable, but only combinations appropriate to the prior government design.
 allowed={'F':['A','B'],'D':['A','B','C'],'U':['B','C'],'S':['B','D']}[g['territorial_form_id']]
 lc='B' if cid=='N08' else pick(cid,'local',allowed)
 row={k:g[k] for k in ('country_id','country_ja','population','urban_population','territorial_form_id','constitutional_form_id','government_seat_id')}
 row.update(currency_code=e['currency_code'],tax_profile=code,local_profile=lc,health_policy=s['health_policy'],education_policy=s['education_policy'],pension_policy=s['pension_policy'],unemployment_policy=s['unemployment_policy'],policy_version='W82-R01',resource_income_condition='requires verified extraction or other real royalty contract' if code=='R' else 'none included in planning mix',currency_thresholds=None,actual_tax_basis_verified=False,actual_fiscal_capacity_verified=False,legal_adoption=False)
 rows.append(row)
assert len(rows)==len({r['country_id'] for r in rows})==172
assert sum(r['population'] for r in rows)==500_000_000 and sum(r['urban_population'] for r in rows)==350_000_000
assert all(sum(v[1])==100 for v in profiles.values()) and all(sum(v[1])==100 for v in local.values())
assert all(r['currency_code']==S[r['country_id']]['currency_code'] and all(r[d+'_policy']==S[r['country_id']][d+'_policy'] for d in ['health','education','pension','unemployment']) for r in rows)
put('country-fiscal-candidates.json',rows)
cols=list(rows[0])
with (D/'country-fiscal-candidates.tsv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=cols,delimiter='\t');w.writeheader();w.writerows(rows)
put('fiscal-distribution.json',{'countries':len(rows),'population':500_000_000,'urban_population':350_000_000,'tax_counts':dict(collections.Counter(r['tax_profile'] for r in rows)),'local_counts':dict(collections.Counter(r['local_profile'] for r in rows)),'combination_count':len({(r['tax_profile'],r['local_profile']) for r in rows}),'minashiro':next(r for r in rows if r['country_id']=='N08'),'verified_revenues':0,'legal_adoptions':0})
