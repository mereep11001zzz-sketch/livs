"""Rational-clock and finite-resource design fixtures, not engine tests."""
from fractions import Fraction as F
from pathlib import Path
import csv,json,glob,hashlib
P=Path(__file__).resolve().parent;DAY=86400*10**6
checks=[]
def check(name,cond):
 assert cond,name;checks.append({'id':name,'passed':True})
def step(state,end,rate,event,acted_us=0):
 # authoritative interval is world microseconds, rate snapshot; exact remainder retained
 if event in state['events']:return state
 if end<state['last'] or rate<=0 or acted_us<0:raise ValueError
 delta=end-state['last'];return dict(last=end,bio=state['bio']+F(delta)*rate,action=state['action']+acted_us,events=state['events']+[event])
def init():return dict(last=0,bio=F(0),action=0,events=[])
r=F(365,56)
s=step(init(),56*DAY,r,'whole',56*60*10**6);check('human_56_world_days_365_reference_bio_days',s['bio']==365*DAY)
t=init()
for i in range(1,57):t=step(t,i*DAY,r,str(i),60*10**6)
check('same_exact_rational_split',t['bio']==s['bio'] and t['action']==s['action'])
check('world_action_time_independent',s['action']==56*60*10**6)
check('rate_not_applied_to_physical_seconds',step(init(),56*DAY,F(1),'a',56*60*10**6)['action']==s['action'])
check('idempotent_replay',step(t,56*DAY,r,'56')==t)
# serialized numerator/denominator, exact global day; not actual server persistence.
b={'last':t['last'],'num':t['bio'].numerator,'den':t['bio'].denominator,'action':t['action'],'events':t['events']}
q=json.loads(json.dumps(b));q=dict(last=q['last'],bio=F(q['num'],q['den']),action=q['action'],events=q['events'])
check('serialized_state_exact',q==t)
check('stop_world_no_growth',step(q,q['last'],r,'stop')['bio']==q['bio'])
check('rate_version_no_retroactive_growth',step(step(init(),28*DAY,F(1),'a'),56*DAY,r,'b')['bio']==F(28*DAY)+F(28*DAY)*r)
for bad in [F(0),F(-1)]:
 try:step(init(),DAY,bad,'a')
 except ValueError:check('invalid_rate_'+str(bad),True)
 else:raise AssertionError
# No age or velocity grants mass without actual available matter, simplified kg ledger.
def growth(request,food,other,available_water):
 # illustrative conserved mass reservation; not a metabolic formula
 amount=min(request,food+other+available_water)
 return amount,max(0,request-amount)
check('acceleration_no_free_biomass',growth(5,1,1,1)==(3,2))
check('no_input_no_growth_mass',growth(5,0,0,0)==(0,5))
rows=[]
for x in [F(1),F(2),F(3),F(4),r]:
 for a in [F(1),F(18),F(80)]:
  wd=a*365/x
  rows.append(dict(bio_rate=str(x),reference_bio_years=int(a),world_days=float(wd),world_years=float(wd/56),real_days_at_12x=float(wd/12),candidate_only=True))
def put(f,rs):
 with (P/f).open('w',newline='') as w:q=csv.DictWriter(w,fieldnames=list(rs[0]));q.writeheader();q.writerows(rs)
put('human-clock-sensitivity.csv',rows)
# 177 countries, three commodity proxies only; all amounts exact rational tonnes from W139.
D=[r for f in sorted(Path('livs-country-specific-r01').glob('population-sensitivity-*.tsv')) for r in csv.DictReader(open(f),delimiter='\t') if r['scenario']=='P1_screen6']
assert len(D)==177 and sum(int(r['total']) for r in D)==500000000
demand=[]
for a in D:
 n=int(a['total']);demand.append(dict(country=a['country_id'],population=n,grain_t_56d=float(F(n)*F(4,10)*56/1000),pulse_t_56d=float(F(n)*F(6,100)*56/1000),oil_t_56d=float(F(n)*F(25,1000)*56/1000),vegetable_fruit='',livestock='',fish='',other_food='',actual_supply=''))
for i in range(0,len(demand),60):put(f'food-demand-{i//60+1:02}.csv',demand[i:i+60])
check('global_177_pop',len(demand)==177 and sum(r['population'] for r in demand)==500000000)
check('world_food_proxies_total',all(abs(sum(r[k] for r in demand)-v)<1e-6 for k,v in [('grain_t_56d',11200000),('pulse_t_56d',1680000),('oil_t_56d',700000)]))
(P/'clock-tests.json').write_text(json.dumps(checks,indent=2))
print('clock and demand controls',len(checks))
