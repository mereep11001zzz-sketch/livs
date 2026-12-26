"""Design-only varied economy candidates. Not real-world data, FX, GDP, national ranking, or simulated production."""
from pathlib import Path
import json,csv,hashlib
import numpy as np
P=Path(__file__).resolve().parent; D=P.parent
def read(p):return json.loads(p.read_text())
def tab(p):return list(csv.DictReader(open(p),delimiter='\t'))
countries=tab(D/'world-cities-r01/countries.tsv')
pop={r['id']:r for r in tab(D/'world-population-r01/country-populations.tsv')}
ind={r['id']:r for r in read(D/'world-technology-r01/country-industry-candidates.json')}
currency={r['country_id']:r for r in read(D/'world-currencies-r01/currency-registry.json')['country_assignments']}
b=next(r['baseline'] for r in read(D/'world-living-costs-r01/household-review.json') if r['id']=='H02')
BASE=b['expenditure'];WAGE=1600
assert BASE==78060 and b['gross']==128000 and len(countries)==172
# Authored scenario priors for the existing 30 industry prototypes. These are not measurements;
# they deliberately include multiple economic stages on every broad region.
priors=[.68,.40,.63,.47,.60,.86,.78,.80,.51,.87,.83,.88,.62,.51,.54,.63,.76,.41,.69,.81,.89,.49,.86,.49,.44,.73,.67,.81,.61,.79]
# Unknown wider country histories produce explicitly temporary seeded draws. No real-world GDP,
# nationality-specific abilities, or real country income imported.
def rng_for(id):
 return np.random.default_rng(int.from_bytes(hashlib.sha256(('LIVS-W77:'+id).encode()).digest()[:8],'little'))
def bounded(x,lo=.04,hi=.98):return float(np.clip(x,lo,hi))
def assumptions(c):
 id=c['id'];p=pop[id];rs=rng_for(id)
 base=priors[int(id[1:])-1] if id[0]=='N' else float(rs.beta(1.45,1.65))
 # Constraints and opportunities, not measured productivity or public service coverage.
 land=float(p['land_km2']); cells=max(1,int(p['usable_cells']));coast=int(p['coastal_context_cells'])/cells;water=int(p['water_context_cells'])/cells;rain=int(p['rainfed_cells'])/cells
 connectivity=bounded(.67*base+.22*rs.beta(2,2)+.11*min(1.,coast*3))
 capital=bounded(base+.18*(rs.random()-.5))
 experience=bounded(.73*base+.27*rs.beta(2,2))
 stability=bounded(.55*base+.45*rs.beta(2.2,2.2))
 utilities=bounded(.60*base+.24*rs.beta(2,2)+.16*min(1,water*2))
 public=bounded(.42*base+.58*rs.beta(1.9,1.9))
 land_cost=bounded(.48*base+.24*float(c['urban_percent'])/100+.28*rs.random())
 # potential natural suitability, not actual harvest or port
 return dict(capital=capital,training=experience,network=connectivity,continuity=stability,utilities=utilities,public_service_prior=public,land_pressure=land_cost,rainfed_share=bounded(rain,0,1),coast_share=bounded(coast,0,1),water_share=bounded(water,0,1),prior=base)
inputs={r['id']:assumptions(r) for r in countries}
anchor=inputs['N08']
# A single calibrated reference household, category-level multipliers using potential scenario variables.
def score(x):return .35*x['capital']+.25*x['training']+.20*x['network']+.20*x['continuity']
def prices(x,w):
 logistics=np.clip(1+.45*(anchor['network']-x['network']),.75,1.40)
 food=np.clip((w**.35)*logistics*(1+.17*(anchor['rainfed_share']-x['rainfed_share'])),.31,1.75)
 housing=np.clip(w**.58*(1+.65*(x['land_pressure']-anchor['land_pressure'])),.24,2.2)
 local=np.clip(w**.60,.25,2.0)
 goods=np.clip((.62+.38*w**.42)*logistics,.55,2.0)
 utility=np.clip((.55+.45*w**.40)*(1+.30*(anchor['utilities']-x['utilities'])),.45,1.8)
 travel=np.clip((.50+.50*w**.48)*logistics,.48,2.)
 return {'住宅':housing,'食事':food,'食品':food,'飲料':food,'交通':travel,'設備':utility,'通信':goods,'日用品':goods,'健康':local,'余暇':local,'教育・余暇':goods,'衣料':goods}
def profile(x,spread):
 w=float(np.clip(np.exp((score(x)-score(anchor))*spread),.075,2.65))
 f=prices(x,w)
 basket=sum(float(n)*f[k] for k,n in b['categories'].items())/BASE
 pp=w/basket
 return float(w),float(basket),float(pp),{k:round(float(n),5) for k,n in f.items()}
rows=[]
for c in countries:
 id=c['id'];x=inputs[id];w,price,pp,f=profile(x,4.3);lo=profile(x,3.0);hi=profile(x,5.4)
 rows.append(dict(country_id=id,country_ja=c['country_ja'],currency_id=currency[id]['primary_currency_id'],currency_code=currency[id]['display_code'],population=int(c['population']),urban_population=int(c['urban_population']),industry_direction=ind[id]['initial_industry_direction'],prior_source='authored scenario prior (30 existing industrial directions)' if id[0]=='N' else 'seeded uncertainty (142 countries, country history not specified)',assumptions={k:round(v,6) for k,v in x.items()},wage_80h_index=round(w,6),common_basket_price_index=round(price,6),gross_purchasing_power_ratio=round(pp,6),hours_for_reference_basket=round(BASE*price/(WAGE*w),3),category_price_indices=f,low_dispersion_pp=round(lo[2],6),high_dispersion_pp=round(hi[2],6),public_service_prior_not_coverage=round(x['public_service_prior'],6),market_exchange_rate=None,actual_price_or_wage_verified=False,actual_public_service_verified=False))
m=next(x for x in rows if x['country_id']=='N08')
assert m['wage_80h_index']==m['common_basket_price_index']==m['gross_purchasing_power_ratio']==1.
assert len(rows)==len(set(x['country_id'] for x in rows))==172 and sum(r['population'] for r in rows)==500000000 and sum(r['urban_population'] for r in rows)==350000000
# Same job, same hours, same nominal currency, same basket and housing size. Isolate location prices.
# Use explicit hypotheses (not observed city prices or measured proximity).
local_rows=[]
for id,label,factors in [
 ('N08-U01','千凪（比較基準）',{}),
 ('N08-U02','第二拠点候補（感度例）',{'住宅':.78,'食事':.94,'飲料':.98,'交通':1.15,'設備':1.04}),
 ('N08-R01','農村候補（感度例）',{'住宅':.60,'食事':.90,'飲料':1.05,'交通':1.45,'設備':1.12,'通信':1.10,'日用品':1.10,'衣料':1.10,'健康':1.20,'教育・余暇':1.15})]:
 expenses={k:int(round(val*factors.get(k,1))) for k,val in b['categories'].items()}
 # same worker's baseline pay and deductions. No change to demand quantities.
 local_rows.append(dict(location_id=id,label=label,world_days=14,currency='MNR',gross=b['gross'],net=b['net_income'],basket_MNR=sum(expenses.values()),remaining=b['net_income']-sum(expenses.values()),price_multipliers=factors,expenses_by_category=expenses,actual_location_prices=False,actual_housing_or_route_verified=False))
assert local_rows[0]['basket_MNR']==BASE
# Shared currency control: same ELC invoice, separate freight and stores; FX only in a separate international quote fixture.
trade=[dict(case='same_currency',seller='N10',buyer='P032',currency='ELC',goods_minor=1000,freight_minor=150,distribution_minor=100,landed_minor=1250,fx_required=False,actual_trade=False),
 dict(case='cross_currency',seller='N10',buyer='N08',invoice_currency='ELC',buyer_currency='MNR',goods_minor=1000,freight_minor=150,distribution_minor=100,invoice_total_minor=1250,example_quote_target_minor_per_source_minor='5/4',principal_source_minor=1000,fee_source_minor=30,total_buyer_source_minor=1030,fx_required=True,actual_trade=False)]
# All reference quantity and timing preserved; separate independent dimensions and price-vs-FX.
v=np.array([x['gross_purchasing_power_ratio'] for x in rows]);bands=[0,.30,.55,.8,1.05,10]
counts=np.histogram(v,bands)[0]
review=dict(status='fictional prior/sensitivity design, no actual economy or exchange rates',country_count=len(rows),population=500000000,urban_population=350000000,reference_id='N08',reference_basket=BASE,reference_gross_hourly=WAGE,period_days=14,pp_min=float(v.min()),pp_max=float(v.max()),pp_median=float(np.median(v)),ratio_max_min=float(v.max()/v.min()),bands=[dict(lower=a,upper=b,count=int(n)) for a,b,n in zip(bands[:-1],bands[1:],counts)],low_dispersion_span=[min(x['low_dispersion_pp'] for x in rows),max(x['low_dispersion_pp'] for x in rows)],high_dispersion_span=[min(x['high_dispersion_pp'] for x in rows),max(x['high_dispersion_pp'] for x in rows)],actual_countries_imported=False,fx_rates_calibrated=False,gdp_estimated=False,service_coverage_verified=False)
(P/'country-economic-candidates.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
(P/'local-basket-comparison.json').write_text(json.dumps(local_rows,ensure_ascii=False,indent=2)+'\n')
(P/'trade-comparison.json').write_text(json.dumps(trade,ensure_ascii=False,indent=2)+'\n')
(P/'review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2)+'\n')
with (P/'country-economic-candidates.tsv').open('w') as file:
 fields=['country_id','country_ja','currency_code','population','urban_population','wage_80h_index','common_basket_price_index','gross_purchasing_power_ratio','hours_for_reference_basket','low_dispersion_pp','high_dispersion_pp','public_service_prior_not_coverage']
 w=csv.DictWriter(file,fieldnames=fields,delimiter='\t',extrasaction='ignore');w.writeheader();w.writerows(rows)
print(review)
print('local',local_rows)
print('range',[{k:r[k] for k in ('country_ja','wage_80h_index','common_basket_price_index','gross_purchasing_power_ratio')} for r in sorted(rows,key=lambda r:r['gross_purchasing_power_ratio'])[:3]+sorted(rows,key=lambda r:r['gross_purchasing_power_ratio'])[-3:]])
