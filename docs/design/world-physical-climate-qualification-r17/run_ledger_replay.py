"""Re-run R16 failing two-cohort 0.625 s case with ordered cap and compensated ledgers."""
import json,pathlib,time,numpy as np
from moving_column import simulate
m=json.load(open('matrix-final.json'));j=dict(key='case-029',case='mixed_seeded',n=80,B=48,dtcap=.625,mode=1,shape='gamma',collision_mode=0,vapor_mode=5,settle_mode=-1,cohorts=2,temporal_mode=2,collision_scheme=2,collision_dt=0.)
m.append(j);json.dump(m,open('matrix-complete.json','w'),indent=2)
simulate('mixed_seeded',4,12,2.5,1,duration=2.5,collision_scheme=2,cohorts=2)
st=time.monotonic();r,h,p,X,ov,b,ch=simulate(**{k:v for k,v in j.items() if k!='key'});r['key']=j['key'];r['wall_s']=time.monotonic()-st
dest=pathlib.Path('replay-parts');dest.mkdir(exist_ok=True);key=j['key']
np.savez_compressed(dest/(key+'.npz'),**{key+'-hist':h,key+'-profile':p,key+'-state':X,key+'-overflow':ov,key+'-interval_edges':b,key+'-collision-ledgers':ch})
(dest/(key+'.json')).write_text(json.dumps(r,indent=2)+'\n');print(r,flush=True)
