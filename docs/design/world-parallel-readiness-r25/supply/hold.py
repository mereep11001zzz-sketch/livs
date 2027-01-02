from controls import *
if __name__=='__main__':
 rows=[];aud=[];conv=[]
 for name in ('normal','outage','demand_change','all_cut','dry','late','r23_handoff','irregular_outage','irregular_demand','interrupted_storage'):
  m=model(name)
  for off in (True,False):
   q=[]
   for step in (100,50,25):
    a,t=run(m,step,offline=off,hold=True);q.append(a);aud.append(dict(case=name,offline=off,planner_tick=step,served_m3=a['served_m3'],mass_relative=a['max_mass_relative'],max_capacity_violation_m3=a['max_capacity_violation_m3'],max_demand_violation_m3=a['max_demand_violation_m3'],max_reserve_violation_m3=a['max_reserve_violation_m3'],max_storage_violation_m3=a['max_storage_violation_m3'],segments=len(a['segments']),actual_qualified=False));
    if name in ('outage','irregular_outage','interrupted_storage'):rows.append(a)
   for a,b in zip(q[:-1],q[1:]):
    x=np.array([np.r_[*sample(m,a,t)] for t in range(0,END+1,100)]);y=np.array([np.r_[*sample(m,b,t)] for t in range(0,END+1,100)]);N=m['N'];err=float(abs(x[:,N:2*N]-y[:,N:2*N]).sum(axis=1).max());full=float(abs(x-y).sum(axis=1).max()/max(1.,a['supplied_m3']));conv.append(dict(case=name,offline=off,coarse_plan_tick=a['planner_tick'],fine_plan_tick=b['planner_tick'],checkpoint_service_L1_m3=err,checkpoint_full_relative_L1=full,final_total_service_diff_m3=abs(a['served_m3']-b['served_m3']),service_pass=err<=G['matched_service_checkpoint_abs_m3_max'],full_pass=err<=G['matched_service_checkpoint_abs_m3_max'] and full<=G['matched_checkpoint_L1_relative_max'],actual_qualified=False));
   dump('HOLD-SELECTED-DYNAMICS.json',rows);table('HOLD-AUDIT.tsv',aud);table('HOLD-CONVERGENCE.tsv',conv);print(name,off,[a['served_m3'] for a in q],flush=True)
