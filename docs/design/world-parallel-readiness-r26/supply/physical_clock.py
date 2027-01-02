from r26 import *
if __name__=='__main__':
 rows=[];aud=[]
 for name in ('outage','interrupted_storage'):
  m=old.model(name)
  for clock in (100,50,25):
   if clock==25 and name=='interrupted_storage':continue
   a,t=run(m,clock,False,clock=clock);rows.append(a);aud.append(dict(case=name,control_tick=clock,planner_tick=clock,served_m3=a['served_m3'],qp_plans=a['qp_plans'],qp_failures=a['qp_failures'],mass_relative=a['max_mass_relative'],max_storage_violation_m3=a['max_storage_violation_m3'],actual_qualified=False));dump('PHYSICAL-CLOCK-DYNAMICS.json',rows);table('PHYSICAL-CLOCK-AUDIT.tsv',aud);dump('PHYSICAL-CLOCK-QP-METRICS.json',METRICS);dump('PHYSICAL-CLOCK-QP-FAILURES.json',PLAN_FAILURES);print(name,clock,a['served_m3'],a['qp_failures'],flush=True)
