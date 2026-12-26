from pathlib import Path
import json,csv,math
P=Path(__file__).resolve().parent;D=P.parent
r=json.load(open(P/'country-economic-candidates.json'));s=json.load(open(P/'review.json'));l=json.load(open(P/'local-basket-comparison.json'))
c=list(csv.DictReader(open(D/'world-cities-r01/countries.tsv'),delimiter='\t'))
assert [(a['country_id'],a['country_ja'],a['population'],a['urban_population']) for a in r]==[(a['id'],a['country_ja'],int(a['population']),int(a['urban_population'])) for a in c]
assert len(r)==len(set(x['country_id'] for x in r))==172
assert sum(a['population'] for a in r)==500000000 and sum(a['urban_population'] for a in r)==350000000
for x in r:
 assert x['market_exchange_rate'] is None and not x['actual_price_or_wage_verified'] and not x['actual_public_service_verified']
 assert x['wage_80h_index']>0 and x['common_basket_price_index']>0
 assert math.isclose(x['gross_purchasing_power_ratio'],x['wage_80h_index']/x['common_basket_price_index'],abs_tol=4e-6)
n=next(x for x in r if x['country_id']=='N08');assert n['wage_80h_index']==n['common_basket_price_index']==n['gross_purchasing_power_ratio']==1
assert sum(b['count'] for b in s['bands'])==172 and s['ratio_max_min']>5
assert len(l)==3 and len({a['net'] for a in l})==1 and l[0]['basket_MNR']==78060 and all(a['net']-a['basket_MNR']==a['remaining'] for a in l)
f=json.load(open(P/'trade-fixture-results.json'));assert f['test_count']==7 and f['opening_totals']==f['final_totals'] and f['quote_version_conflict_verified']
v=dict(status='candidate data and fixture integrity only',country_count=172,population=500000000,urban_population=350000000,minashiro_baseline_preserved=True,three_local_sensitivity_examples=True,trade_fixtures=f['test_count'],quote_version_same_rounded_posting_rejected=True,pp_span=[s['pp_min'],s['pp_max']],ratio_max_min=s['ratio_max_min'],actual_fx_rates=False,actual_services_verified=False,game_implementation_verified=False)
(P/'validation.json').write_text(json.dumps(v,indent=2)+'\n')
print(v)
