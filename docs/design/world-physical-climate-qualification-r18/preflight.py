from moving_column import simulate
import numpy as np,time,json
for dur in (2.5,60.):
 for tol in (.02,.005):
  t=time.monotonic()
  r,*_=simulate('mixed_seeded',80,48,2.5,1,shape='gamma',duration=dur,collision_scheme=3,adaptive_tol=tol)
  s=np.array(r['adaptive_stats'])
  print(dur,tol,r['completed'],r['reason'],r['ground_total'],s[:,0:3].sum(0),s[:,3].min(),s[:,5].max(),time.monotonic()-t,flush=True)
  open(f'preflight-{dur}-{tol}.json','w').write(json.dumps(r,indent=2)+'\n')
