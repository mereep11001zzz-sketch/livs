from controls import *
if __name__=='__main__':
 rows=[];audit=[]
 for name in ('irregular_outage','interrupted_storage','irregular_demand'):
  m=model(name)
  for step in (100,50,25):
   a,t=run(m,step,offline=False,hold=True,integral=True,strict=True);assert all(min(x['sent_rate_m3_s'])>=0 and min(x['served_rate_m3_s'])>=0 for x in a['segments']);rows.append(a);audit.append(dict(case=name,planner_tick=step,served_m3=a['served_m3'],repair_m3=a['strict_repair_m3'],mass_relative=a['max_mass_relative'],capacity_violation_m3=a['max_capacity_violation_m3'],demand_violation_m3=a['max_demand_violation_m3'],reserve_violation_m3=a['max_reserve_violation_m3'],actual_qualified=False));dump('STRICT-DYNAMICS.json',rows);table('STRICT-AUDIT.tsv',audit);print(name,step,a['strict_repair_m3'],flush=True)
