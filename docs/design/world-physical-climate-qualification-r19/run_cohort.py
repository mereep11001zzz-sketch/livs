import json,time,pathlib,numpy as np
from moving_column import simulate
j=dict(case='mixed_seeded',n=80,B=48,dtcap=2.5,mode=1,shape='gamma',collision_mode=0,vapor_mode=5,settle_mode=-1,cohorts=2,temporal_mode=2,collision_scheme=2,collision_dt=.625,adaptive_tol=0.)
json.dump(dict(key='case-010',**j),open('cohort-matrix.json','w'),indent=2)
t=time.monotonic()
r,h,p,X,ov,b,ch,ah=simulate(**j);key='case-010';r['key']=key;r['wall_s']=time.monotonic()-t
dest=pathlib.Path('cohort-parts');dest.mkdir(exist_ok=True)
np.savez_compressed(dest/(key+'.npz'),**{key+'-hist':h,key+'-profile':p,key+'-state':X,key+'-overflow':ov,key+'-interval_edges':b,key+'-collision-ledgers':ch,key+'-adaptive-hist':ah})
(dest/(key+'.json')).write_text(json.dumps(r,indent=2)+'\n')
print(key,r['completed'],r['reason'],r['ground_total'],r['wall_s'],flush=True)
