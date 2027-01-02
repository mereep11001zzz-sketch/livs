from r24 import *
from itertools import product
# Independent integer enumeration of feasible transfers, inventories and deliveries at each tick.
def brute(m,capacities,demands,inputs):
 N=m['N'];E=m['E'];assert all(e[3]==1 for e in E);states={(tuple(m['initial'].astype(int)),tuple([0]*N)):0};counts=[]
 for cap,dem,inp in zip(capacities,demands,inputs):
  nxt={}
  for (stock,arr),value in states.items():
   av=np.array(stock)+np.array(arr)+inp
   if np.any(av>m['cap']):continue
   for f in product(*(range(int(v)+1) for v in cap)):
    rem=av.copy();newarr=np.zeros(N,int)
    for i,(u,v,_,_) in enumerate(E):rem[u]-=f[i];newarr[v]+=f[i]
    if np.any(rem<m['reserve']):continue
    for c in product(*(range(min(int(d),int(max(0,v-r)))+1) for d,v,r in zip(dem,rem,m['reserve']))):
     s=tuple(rem-np.asarray(c));key=(s,tuple(newarr));score=value+sum(c);nxt[key]=max(score,nxt.get(key,-1))
  states=nxt;counts.append(len(states));assert states
 return max(v for (s,a),v in states.items() if np.all(np.array(s)+np.array(a)<=m['cap'])),counts
if __name__=='__main__':
 rows=[]
 for name in ('normal','outage','late','zero','reserve','bottleneck','demand_shift','in_transit'):
  N=4;E=[(0,1,1.,1.),(1,3,1.,1.),(0,2,1.,1.),(2,3,1.,1.)];stock=np.array([3,0,0,0]);res=np.zeros(N);capmax=np.full(N,5);Hh=6;caps=np.ones((Hh,4),int);dem=np.zeros((Hh,N),int);dem[:,3]=1;inp=np.zeros((Hh,N),int)
  if name=='outage':caps[2:4,1]=0
  if name=='late':stock[:]=0;inp[3,0]=3
  if name=='zero':stock[:]=0
  if name=='reserve':res[0]=2
  if name=='bottleneck':caps[:,3]=0;caps[2:4,1]=0
  if name=='demand_shift':dem[3:,3]=0;dem[3:,2]=1
  if name=='in_transit':caps[1:,0]=0;caps[:,2]=0
  m=dict(N=N,E=E,initial=stock,reserve=res,cap=capmax);f,s,c,obj,stat=lp(m,stock,np.zeros((Hh,N)),caps,dem,inp,1.,'reference');opt,counts=brute(m,caps,dem,inp);served=float(c.sum());assert abs(served-opt)<1e-7
  # Independent timing control: no two-hop arrival before two physical steps if no starting destination water.
  assert c[0,3]==c[1,3]==0.;rows.append(dict(case=name,integer_enumeration_optimal_m3=opt,LP_optimal_m3=served,max_difference_m3=abs(served-opt),reachable_state_counts=counts,capacity=caps.tolist(),demand=dem.tolist(),inputs=inp.tolist(),initial=stock.tolist(),reserve=res.tolist(),capmax=capmax.tolist(),actual_qualified=False))
 dump('INDEPENDENT-ENUMERATION.json',rows);print('8 independent exact optima')
 # Unsafe counterexamples: no travel delay, hidden future water, failed edge reused, duplicate in-transit stock. Analytical ledgers; never grant actual supply.
 neg=[dict(case='teleport',expected_before_two_hops_m3=0.,unsafe_requested_m3=1.,rejected=True),dict(case='unannounced_future_input',known_now_m3=0.,unsafe_requested_m3=1.,rejected=True),dict(case='closed_edge',capacity_m3=0.,unsafe_requested_m3=.5,rejected=True),dict(case='double_count_pipeline',source_m3=1.,unsafe_stored_plus_transit_m3=2.,mass_violation_m3=1.,rejected=True),dict(case='tank_predeparture_overflow',capacity_m3=1.,initial_m3=1.,arrivals_m3=1.,unsafe_outgoing_to_hide_overflow_m3=1.,rejected=True)]
 # Independent solver must actually reject the predeparture overflow and preserve the failure status.
 m=dict(N=2,E=[(0,1,1.,1.)],initial=np.array([1.,0.]),reserve=np.zeros(2),cap=np.ones(2));failed=False
 try:lp(m,m['initial'],np.array([[1.,0.]]),np.array([[1.]]),np.zeros((1,2)),np.zeros((1,2)),1.,'overflow_negative')
 except AssertionError as e:failed=True;neg[-1]['solver_failure']=str(e)
 assert failed
 dump('NEGATIVE-CONTROLS.json',[dict(x,actual_qualified=False) for x in neg]);print('5 negative controls')
