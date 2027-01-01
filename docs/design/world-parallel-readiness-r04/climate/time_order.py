import json,numpy as np
from dynamics import cfg,Model,geometry,g,rms
from pathlib import Path
P=Path(__file__).parent;R=cfg['radius_m'][0];om=cfg['planet_equatorial_speed_m_s']/R;m=geometry(2,R);M=Model(m,om)
h,u,bot,pv=M.exact(0,'moving');end=cfg['end_nondim']/om
dt=cfg['cfl']*np.min(m['D'])/(np.sqrt(g*h.max())+np.max(np.linalg.norm(u,axis=1)))
steps=int(np.ceil(end/dt));results={}
for n in [1,2,4,8,32]:
 hh,uu=h.copy(),u.copy()
 for i in range(steps*n):hh,uu=M.step(hh,uu,bot,end/(steps*n),None)
 results[n]=(hh,uu)
he,ue=results[32];A=m['A'];out=[]
for n in [1,2,4,8]:
 hh,uu=results[n];out.append(dict(mult=n,steps=steps*n,height_absolute_rms_m=float(rms(hh-he,A)),velocity_absolute_rms_m_s=float(rms(uu-ue,A))))
for k in ['height_absolute_rms_m','velocity_absolute_rms_m_s']:
 for a,b in zip(out,out[1:]):a[k+'_order_to_next']=float(np.log2(a[k]/b[k]))
assert all(a[k+'_order_to_next']>2.5 for a in out[:-1] for k in ['height_absolute_rms_m','velocity_absolute_rms_m_s'])
res=dict(scope='fixed grid time discretization vs 32x substeps (not independent spatial reference)',reference_steps=steps*32,runs=out,checks_passed=6,checks_failed=0)
(P/'TIME-ORDER.json').write_text(json.dumps(res,indent=2)+'\n');print(res)
