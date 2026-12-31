"""Independent conditional logistics trial driven by harvested quantities from phenology.py.
No actual donor, road, diet, or global food capacity asserted."""
from pathlib import Path
import csv,json,math
import numpy as np
P=Path(__file__).resolve().parent
def read(p):return list(csv.DictReader(open(p)))
def put(f,rs):
 with (P/f).open('w',newline='') as w:
  q=csv.DictWriter(w,fieldnames=list(rs[0]));q.writeheader();q.writerows(rs)
ids=['P143','P144','P145','P146','P147']
D={(r['country'],int(r['day'])):r for r in read(P/'P1_3_repeat_dry-daily.csv')}
# quantities are W139 reference demand assumptions, not nutrition guidance.
types=['cereal','pulse','oil'];lead=[2,3,5];loss=[.0015,.002,.001];transloss=[.001,.002,.001]
dem=np.array([[float(D[c,1]['grain_demand_t'])*k/.4 for k in [.4,.06,.025]] for c in ids]);Y=6
results=[];years=[];audit=[]
for name,reserve,rate,route in [('A_equal_7',7,1.,100),('B_equal_21',21,1.,100),('C_110_21',21,1.1,100),('D_160_7',7,1.6,100),('E_160_21',21,1.6,100),('F_160_21_10trips',21,1.6,10)]:
 stock=np.zeros_like(dem);queues=[[[] for _ in types] for c in ids];yr=[];maxerr=0;maxtrips=0
 for day in range(1,337):
  closed=day>=71 and (day-71)%56<14;available_trips=np.full(5,0 if closed else route,dtype=int)
  q0=np.array([[sum(l[1] for l in q) for q in row] for row in queues]);s0=stock.copy();sl=s0*np.array(loss);stock-=sl
  tl=np.zeros_like(dem);arr=np.zeros_like(dem);orders=np.zeros_like(dem);crop=np.zeros_like(dem);trips=np.zeros(5)
  crop[:,0]=[float(D[c,day]['grain_harvest_t']) for c in ids]
  # transit loss each day, preserve due/undelivered lots, then receive with finite common country route slots.
  for i in range(5):
   for j in range(3):
    q=queues[i][j]
    for lot in q:old=lot[1];lot[1]*=1-transloss[j];tl[i,j]+=old-lot[1]
    cap=available_trips[i]*25
    for lot in q:
     if lot[0]<=day:
      take=min(lot[1],max(0,cap-arr[i,j]));arr[i,j]+=take;lot[1]-=take
    q[:]=[lot for lot in q if lot[1]>1e-12]
    k=math.ceil(max(0,arr[i,j]/25-1e-12));available_trips[i]-=k;trips[i]+=k
  assert np.all(available_trips>=0);maxtrips=max(maxtrips,int(trips.max()))
  usable=stock+arr+crop;consumed=np.minimum(usable,dem);unmet=dem-consumed
  usable-=consumed;stock=np.minimum(usable,dem*reserve);spill=usable-stock
  # dispatch bounded shared commodity exporters; a lot appears in transit only, cannot be eaten before arrival.
  qmid=np.array([[sum(l[1] for l in q) for q in row] for row in queues])
  req=np.maximum(0,dem*(reserve+np.array(lead))-stock-qmid)
  for j in range(3):
   cap=0 if closed else rate*dem[:,j].sum()
   orders[:,j]=req[:,j]*min(1,cap/max(req[:,j].sum(),1e-30))
   assert orders[:,j].sum()<=cap+1e-8
   for i in range(5):
    if orders[i,j]>0:queues[i][j].append([day+lead[j],float(orders[i,j])])
  q1=np.array([[sum(l[1] for l in q) for q in row] for row in queues])
  err=max(float(np.max(abs(s0-sl+arr+crop-consumed-spill-stock))),float(np.max(abs(q0-tl+orders-arr-q1))))
  assert err<1e-6 and stock.min()>=0 and q1.min()>=0;maxerr=max(maxerr,err)
  assert not closed or (np.all(arr==0) and np.all(orders==0))
  for j,k in enumerate(types):
   yr.append(dict(day=day,commodity=k,demand=float(dem[:,j].sum()),unmet=float(unmet[:,j].sum()),arrived=float(arr[:,j].sum()),dispatch=float(orders[:,j].sum()),loss=float(sl[:,j].sum()+tl[:,j].sum()),discard=float(spill[:,j].sum()),stock=float(stock[:,j].sum()),transit=float(q1[:,j].sum())))
  if day%56==0:
   for k in types:
    a=[r for r in yr if day-55<=r['day']<=day and r['commodity']==k]
    years.append(dict(case=name,year=day//56,commodity=k,unmet_t=sum(r['unmet'] for r in a),demand_t=sum(r['demand'] for r in a),arrived_t=sum(r['arrived'] for r in a),dispatch_t=sum(r['dispatch'] for r in a),loss_t=sum(r['loss'] for r in a),discard_t=sum(r['discard'] for r in a),stock_end_t=a[-1]['stock'],transit_end_t=a[-1]['transit']))
 for k in types:
  a=[r for r in yr if r['day']>56 and r['commodity']==k];initial=[r for r in yr if r['day']<=56 and r['commodity']==k]
  results.append(dict(case=name,reserve_days=reserve,external_source_factor=rate,route_trips_per_country=route,commodity=k,first56_unmet_t=sum(r['unmet'] for r in initial),after_warmup_unmet_t=sum(r['unmet'] for r in a),after_warmup_demand_t=sum(r['demand'] for r in a),peak_trips=maxtrips,terminal_stock_t=a[-1]['stock'],terminal_transit_t=a[-1]['transit'],actual_capacity=''))
 audit.append(dict(case=name,days=336,max_mass_residual_t=maxerr,route_capacity_enforced=True,physical_receipt_required=True,no_reset=True))
# W133-inspired matched reserve trial in normalized demand-days; intentionally synthetic, not country supply.
# 3 days zero supply, 7 dry days .75 then remaining 46 normal days; sum 4.75? choose 3 days .5 and 7 days .75 ->3.25.
# actual W133 caveat control from parent: 3 day pipe stop but dry source continues 0.5, 7 day dry 0.75. 
refill=[]
for mode in ['balanced_only','refill_25pct_13days']:
 s=7.
 for y in range(1,4):
  unmet=0.;start=s
  for d in range(1,57):
   inflow=.5 if d<=3 else .75 if d<=10 else 1.25 if mode.startswith('refill') and d<=23 else 1.
   avail=s+inflow;eat=min(1.,avail);unmet+=1-eat;s=min(7.,avail-eat)
  refill.append(dict(case=mode,year=y,start_reserve_demand_days=start,end_reserve_demand_days=s,unmet_demand_days=unmet,actual_capacity=''))
assert [r['end_reserve_demand_days'] for r in refill[:3]]==[3.75,.5,0.] and refill[2]['unmet_demand_days']==2.75
assert all(r['end_reserve_demand_days']==7 and r['unmet_demand_days']==0 for r in refill[3:])
put('food-logistics-summary.csv',results);put('food-logistics-years.csv',years);put('food-logistics-audit.csv',audit);put('refill-control.csv',refill)
print('mass and route controls',audit)
for a in results:print(a)
