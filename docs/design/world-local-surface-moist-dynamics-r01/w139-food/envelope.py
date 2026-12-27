"""Independent household-only lower bounds and realized operating envelopes from daily policies."""
import csv,json,gzip,math
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
P=Path(__file__).resolve().parent
W=P.parent
def read(p):return list(csv.DictReader(gzip.open(p,'rt') if p.suffix=='.gz' else p.open()))
def put(name,r):
 with (P/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(r[0]));w.writeheader();w.writerows(r)
D=read(P/'daily.csv.gz');C=['P143','P144','P145','P146','P147'];names=list(dict.fromkeys(z['scenario'] for z in D));lookup={(z['scenario'],z['country_id'],int(z['day'])):z for z in D}
actual=[]
for s in names:
 aa=[z for z in D if z['scenario']==s];quality=aa[0]['climate_quality']
 for cid in C:
  r=[z for z in aa if z['country_id']==cid]
  v=lambda k:[float(x[k]) for x in r]
  actual.append(dict(scenario=s,country_id=cid,climate_quality=quality,eligible_for_robust_planning=quality=='PROVISIONAL_PLANNING_STRESS_ONLY',actual_climate_adopted=False,rights_verified=False,actual_capacity=None,peak_external_water_m3_day=max(v('external_water_m3')),peak_household_water_demand_m3_day=max(v('gross_household_water_demand_m3')),peak_water_stock_m3=max(v('water_end_m3')),peak_cereal_stock_t=max(v('grain_end_t')),total_cereal_unmet_t=sum(v('cereal_unmet_t')),total_household_net_water_unmet_m3=sum(v('life_net_water_unmet_m3')),total_crop_irrigation_request_m3=sum(v('crop_irrigation_request_m3')),total_crop_irrigation_delivered_m3=sum(v('irrigation_gross_m3')),peak_integer_vehicles=max(float(x['food_trucks'])+float(x['water_trucks']) for x in r),total_harvest_t=sum(v('cereal_harvest_t'))))
put('operating-envelope.csv',actual)
# 14-day outage from d71 to84 inclusive. Backward stock requirement for household only, no crop,
# assuming measured daily potential capture can be used in full at hypothetical rights share.
# Reserve evaporation loss .001/day; no external water. The bound is exact for unbounded storage and no treatment loss beyond gross demand.
reserve=[]
for s in ['PLAN_OUTAGE_OLD','PLAN_RESERVE14','PLAN_RESERVE16','PLAN_LEAD_OUTAGE']:
 for cid in C:
  z=[lookup[s,cid,d] for d in range(71,85)];G=float(z[0]['gross_household_water_demand_m3'])
  req=0.;rz=0.
  for row in z[::-1]:
   need=float(row['gross_household_water_demand_m3']);local=float(row['local_capture_m3'])
   req=max(0,(req+need-local)/.999);rz=(rz+need)/.999
  available=float(z[0]['water_start_m3'])
  reserve.append(dict(scenario=s,country_id=cid,household_gross_demand_m3_day=G,required_start_reserve_given_capture_m3=req,required_start_zero_capture_m3=rz,observed_start_reserve_m3=available,observed_shortfall_to_bound_m3=max(0,req-available),observed_outage_net_water_unmet_m3=sum(float(a['life_net_water_unmet_m3']) for a in z),observed_outage_irrigation_m3=sum(float(a['irrigation_gross_m3']) for a in z),bound_household_only=True,actual_capacity=None))
put('outage-reserve-bounds.csv',reserve)
# Shared donor lower bound minimizing maximum daily external supply over 112 days,
# with explicit per-country finite 2.5x daily pipe cap, stock capacity and 14-day outage.
# Zero initial stock; exact daily household flow, no agriculture/pulse/food. If impossible, mark infeasible.
plans=['PLAN_BASE','PLAN_DRY50','PLAN_DRY25','PLAN_ZERO_CAPTURE']
caps=[];supply=[]
for scenario in plans:
 for days in [7,14,16,21]:
  T=112;nc=len(C);N=nc*T*3+1;peak=N-1 # per country/day ext, stock, unused capture spill
  lo=np.zeros(N);hi=np.full(N,np.inf);Ae=[];be=[];Au=[];bu=[]
  for ci,cid in enumerate(C):
   g=float(lookup[scenario,cid,1]['gross_household_water_demand_m3'])
   for t in range(T):
    idx=(ci*T+t)*3;z=lookup[scenario,cid,t+1];local=float(z['local_capture_m3'])
    hi[idx]=0 if 71<=t+1<=84 else g*2.5
    hi[idx+1]=g*days;hi[idx+2]=np.inf
    a=np.zeros(N);a[idx:idx+3]=[1,-1,-1]
    if t:a[idx-3+1]=.999
    Ae.append(a);be.append(g-local)
  for t in range(T):
   a=np.zeros(N);a[peak]=-1
   for ci in range(nc):a[(ci*T+t)*3]=1
   Au.append(a);bu.append(0.)
  o=np.zeros(N);o[peak]=1
  q=linprog(o,A_eq=Ae,b_eq=be,A_ub=Au,b_ub=bu,bounds=list(zip(lo,hi)),method='highs')
  if q.success:
   res=max(abs(np.asarray(Ae)@q.x-be));assert res<1e-4
   # no invalid climate data and no hidden supply
   cap=float(q.x[peak]);assert all(sum(q.x[(ci*T+t)*3] for ci in range(nc))<=cap+1e-4 for t in range(T))
   for ci,cid in enumerate(C):
    for t in range(T):
     j=(ci*T+t)*3;supply.append(dict(scenario=scenario,reserve_days=days,country_id=cid,day=t+1,external_water_m3=q.x[j],stock_end_m3=q.x[j+1],unused_or_spill_m3=q.x[j+2],actual_capacity=None))
  else:cap=None;res=None
  caps.append(dict(scenario=scenario,reserve_days=days,conditional_feasible=bool(q.success),required_shared_peak_m3_day=cap,max_eq_residual_m3=res,pipe_capacity_factor=2.5,outage_start_day=71,outage_end_day=84,household_only=True,initial_stock_zero=True,actual_capacity=None,rights_verified=False))
put('household-supply-peak.csv',caps);put('household-supply-schedule.csv',supply)
# Robust lower bound uses max over four explicitly planning-only conditions, no invalid wet sources.
rob=[]
for d in [7,14,16,21]:
 a=[z for z in caps if z['reserve_days']==d];ok=all(z['conditional_feasible'] for z in a)
 rob.append(dict(reserve_days=d,all_planning_conditions_feasible=ok,required_shared_donor_peak_m3_day=max(z['required_shared_peak_m3_day'] for z in a) if ok else None,scope='household-only mathematical lower bound, independent crop/food transport not sized',actual_capacity=None))
put('robust-household-bound.csv',rob)
assert not any(z['scenario'].startswith('INVALID') and z['eligible_for_robust_planning'] for z in actual)
print('household bounds',rob)
