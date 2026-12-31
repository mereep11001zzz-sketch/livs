"""Design arithmetic and W139 five-country finite supply sensitivity; no physical capacity claims."""
from pathlib import Path
import csv,gzip,json,glob,hashlib
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import lil_matrix
P=Path(__file__).resolve().parent
C=Path('livs-country-specific-r01')
W=Path('recovered/w139/docs/design/world-local-surface-moist-dynamics-r01/w139-food')
def read(p,sep=','):
 with (gzip.open(p,'rt') if str(p).endswith('.gz') else open(p,encoding='utf-8-sig')) as f:return list(csv.DictReader(f,delimiter=sep))
def put(p,r):
 with (P/p).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(r[0]));w.writeheader();w.writerows(r)
country={r['country_id']:r for p in sorted(C.glob('country-setting-*.tsv')) for r in read(p,'\t')}
pop={ (r['scenario'],r['country_id']):tuple(map(int,[r['total'],r['urban'],r['rural']])) for p in sorted(C.glob('population-sensitivity-*.tsv')) for r in read(p,'\t')}
keys=list(dict.fromkeys(x[0] for x in pop));print(keys)
assert len(country)==177
daily=read(W/'daily.csv.gz')
plans=['PLAN_BASE','PLAN_DRY50','PLAN_DRY25','PLAN_ZERO_CAPTURE']
ids=['P143','P144','P145','P146','P147']
lookup={(r['scenario'],r['country_id'],int(r['day'])):r for r in daily}
assert all(lookup[p,c,1]['climate_quality']=='PROVISIONAL_PLANNING_STRESS_ONLY' for p in plans for c in ids)
# All 177 countries: exact demand only, 4*14, W130 coefficients; cereal is W139 assumption, not nutrition.
rows=[]
for cid in country:
 for k in keys[:2]:
  n,u,r=pop[k,cid];water=u*120+r*80;power=u*3500+r*2000
  rows.append(dict(country_id=cid,scenario=k,pop=n,urban=u,rural=r,net_household_water_m3_56d=water*56/1000,gross_at_25pct_loss_m3_56d=water*56/750,power_MWh_56d=power*56/1e6,mean_power_MW=power/24/1e6,meal_eq_56d=n*3*56,cereal_t_56d_proxy=n*.4*56/1000,ride_eq_56d=(u*10+r*3)*4,actual_supply=''))
for i in range(0,len(rows),80):put(f'demand-{i//80+1:02}.csv',rows[i:i+80])
for k in keys[:2]:
 a=[r for r in rows if r['scenario']==k];assert sum(r['pop'] for r in a)==500000000 and sum(r['urban'] for r in a)==350000000
# 112 days, outage days 71..84 inclusive, actual W139 capture retained, old and new nominal population models.
# objective minimum common source peak; 0 starting stock, no stock refill on year turn, nonnegative.
T=112;nc=5;N=nc*T*3+1;peak=N-1
res=[];detail=[];stockrows=[]
for mode in ['W139_original',*keys[:2]]:
 for plan in plans:
  for days in [7,14,15,16,21]:
   Ae=lil_matrix((T*nc,N));be=np.zeros(T*nc);Au=lil_matrix((T,N));bu=np.zeros(T)
   lo=np.zeros(N);hi=np.full(N,np.inf);dem=[]
   for ci,c in enumerate(ids):
    g=float(lookup[plan,c,1]['gross_household_water_demand_m3'])
    if mode!='W139_original':
     n,u,r=pop[mode,c];g=(u*120+r*80)/750 # m3, 25% distribution loss
    dem.append(g)
    for t in range(T):
     ix=(ci*T+t)*3;j=ci*T+t;local=float(lookup[plan,c,t+1]['local_capture_m3'])
     hi[ix]=0 if 71<=t+1<=84 else g*2.5
     hi[ix+1]=g*days;Ae[j,ix]=1;Ae[j,ix+1]=-1;Ae[j,ix+2]=-1
     if t:Ae[j,ix-2]=.999
     be[j]=g-local;Au[t,ix]=1
   Au[:,peak]=-1;o=np.zeros(N);o[peak]=1
   q=linprog(o,A_eq=Ae.tocsr(),b_eq=be,A_ub=Au.tocsr(),b_ub=bu,bounds=list(zip(lo,hi)),method='highs')
   cap=None;error=None
   if q.success:
    cap=float(q.x[peak]);error=float(np.max(abs(Ae@q.x-be)));assert error<1e-4
    assert np.max(Au@q.x)<1e-4
    assert all(abs(q.x[(ci*T+t)*3])<1e-7 for ci in range(nc) for t in range(70,84))
    for ci,c in enumerate(ids):
     stockrows.append(dict(mode=mode,plan=plan,reserve_days=days,country_id=c,demand_m3_day=dem[ci],capacity_m3=dem[ci]*days,day56_stock=q.x[(ci*T+55)*3+1],day70_stock=q.x[(ci*T+69)*3+1],day84_stock=q.x[(ci*T+83)*3+1],day112_stock=q.x[(ci*T+111)*3+1]))
   res.append(dict(mode=mode,plan=plan,reserve_days=days,feasible=bool(q.success),shared_peak_m3_day=cap,combined_demand_m3_day=sum(dem),stock_capacity_m3=sum(dem)*days,max_balance_residual_m3=error,actual_capacity=''))
 # Cereal minimum imports from same fixed W139 harvest; no new harvest assumptions or grain losses.
 for plan in plans:
  for ci,c in enumerate(ids):
   rr=[lookup[plan,c,d] for d in range(1,337)]
   old_d=sum(float(x['cereal_demand_t']) for x in rr)
   new_d=old_d if mode=='W139_original' else pop[mode,c][0]*.4*336/1000
   harvest=sum(float(x['cereal_harvest_t']) for x in rr)
   detail.append(dict(mode=mode,plan=plan,country_id=c,days=336,cereal_demand_t=new_d,old_fixed_harvest_t=harvest,minimum_import_t=max(0,new_d-harvest),actual_farm_capacity='',actual_food_supply=''))
orig={(r['scenario'],int(r['reserve_days'])):r for r in read(W/'household-supply-peak.csv')}
for r in res:
 if r['mode']=='W139_original' and r['reserve_days']!=15:
  old=orig[(r['plan'],r['reserve_days'])];assert r['feasible']==(old['conditional_feasible']=='True')
  if r['feasible']:assert abs(r['shared_peak_m3_day']-float(old['required_shared_peak_m3_day']))<1e-4
put('water-lp.csv',res);put('water-stock-boundaries.csv',stockrows);put('cereal-min-import.csv',detail)
summary={}
for mode in ['W139_original',*keys[:2]]:
 a=[r for r in res if r['mode']==mode and r['reserve_days']==16];b=[r for r in detail if r['mode']==mode and r['plan']=='PLAN_BASE']
 summary[mode]={'16d_robust_feasible':all(r['feasible'] for r in a),'16d_peak_m3_day':max(r['shared_peak_m3_day'] or 0 for r in a),'16d_storage_capacity_m3':max(r['stock_capacity_m3'] for r in a),'daily_gross_household_m3':a[0]['combined_demand_m3_day'],'336d_cereal_demand_t':sum(r['cereal_demand_t'] for r in b),'336d_fixed_harvest_t':sum(r['old_fixed_harvest_t'] for r in b),'336d_minimum_import_t':sum(r['minimum_import_t'] for r in b)}
(P/'supply-summary.json').write_text(json.dumps(summary,indent=2))
print(json.dumps(summary,indent=2))
