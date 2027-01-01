from moving_column import simulate
import numpy as np,json
# Force a reject at the minimum trial step; entire collision stage must roll back.
r,h,p,X,ov,b,c,a=simulate('mixed_seeded',8,16,2.5,1,shape='gamma',duration=2.5,collision_scheme=3,adaptive_tol=1e-12,adaptive_cap=.5,adaptive_hmin=.5)
s=np.array(r['adaptive_stats']);d=np.array(r['collision_diagnostics'])
checks={'stopped_at_floor':not r['completed'] and r['reason']=='adaptive collision failure at minimum step','rejection_exercised':s[:,2].sum()>0,'uncommitted_stage_diagnostics_zero':np.all(d==0),'uncommitted_stage_events_zero':r['ledger'][3]==0.,'no_simulated_time_after_failure':r['time_s']==0.}
out=dict(checks={k:bool(v) for k,v in checks.items()},result=r)
open('rollback-test.json','w').write(json.dumps(out,indent=2)+'\n')
print(checks,flush=True)
assert all(checks.values())
