from moving_column import simulate
import json,numpy as np,time
for case in ('mixed_seeded','dry_snow','warm_cloud','homogeneous_cold'):
 for duration in (2.5,60.):
  t=time.monotonic();r,*_=simulate(case,40,32,2.5,1,shape='bounded' if case=='dry_snow' else 'gamma',duration=duration,collision_scheme=2,collision_dt=.625,cohorts=2,representation=1)
  print(case,duration,r['completed'],r['reason'],r['time_s'],r['closure_diagnostics'],r['closure_aux'],time.monotonic()-t,flush=True)
  open(f'preflight-{case}-{duration}.json','w').write(json.dumps(r,indent=2)+'\n')
