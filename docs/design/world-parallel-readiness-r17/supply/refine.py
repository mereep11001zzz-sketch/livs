from midpoint import *
rows=[];base=J(D/'FINITE-DYNAMICS.json');mid=J(D/'MIDPOINT-DYNAMICS.json')
for name,scenario in [('three_basin_saddles','open_proven_overflow'),('drain_split','merge_then_split')]:
 case,ini,add,opened=next(x for x in specs(name) if x[0]==scenario)
 for tie in ('min','max'):
  ref=next(x for x in base if x['case']==name and x['scenario']==case and x['tie_policy']==tie and x['reference'])
  for dt in (.125,.0625):
   x=simulate(name,case,ini,add,opened,tie,dt);x['max_checkpoint_L1_relative']=float(abs(np.array(x['states_m3'])-np.array(ref['states_m3'])).sum(axis=1).max()/max(1.,ini.sum()+add));rows.append(x)
   print(name,case,tie,dt,x['max_checkpoint_L1_relative'],flush=True)
dump('MIDPOINT-REFINEMENT.json',rows)
# Same exact pair ODE test: compare new midpoint to previously verified BE, continuous adaptive reference reused.
r=[]
for old in J(D/'INDEPENDENT-PAIR-ODE.json'):
 s=old['crest_m'];v0=old['initial_m3'];dt=old['dt_s'];c1=(np.array([0.]),np.array([0.]),1.5);c2=(np.array([0.]),np.array([0.]),2.);f=np.array([[s,.05]]);v=np.array([v0,0.]);maxrev=0.
 for _ in range(round(10/dt)):
  q=mid_transfer(v[0],v[1],c1,c2,f,dt);v[0]-=q;v[1]+=q;maxrev=max(maxrev,v[1]/2.-v[0]/1.5)
 err=float(abs(v-np.array(old['reference_final_m3'])).sum());assert maxrev<1e-10 and v.min()>=0 and abs(v.sum()-v0)<1e-12
 r.append(dict(crest_m=s,initial_m3=v0,dt_s=dt,reference_final_m3=old['reference_final_m3'],midpoint_final_m3=v.tolist(),midpoint_L1_error_m3=err,backward_L1_error_m3=old['L1_error_m3'],max_reverse_overshoot_m=maxrev,mass_error_m3=abs(float(v.sum()-v0)),actual_qualified=False))
dump('MIDPOINT-PAIR-ODE.json',r)
