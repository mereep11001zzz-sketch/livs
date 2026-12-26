"""W128 endpoint decomposition, not gross phase trajectory.
Vapor if coarse cell retains fine phases vs equilibrates exact coarse mean,
then independently computed coarse dynamical endpoint."""
import numpy as np, json, hashlib
import flow as F, solver as S
from pathlib import Path
P=Path(__file__).parent;B=P.parent/'w128-air';S.configure(False)
paths={h:B/f'muscl-projected-{h}-{.06*h/200:g}.npz' for h in [200,100,50]}
rows=[]
for h in [200,100,50]:
 a=F.refs(1600//h,3200//h,dx=h,dz=h);a50=F.refs(32,64,dx=50,dz=50)
 for label in ['initial','final']:
  V=np.load(paths[50])[label]; U=np.load(paths[h])[label]
  fine=F.diagnose(V,a50['zc'][:,None]);rf=h//50
  projection=V.reshape(1600//h,rf,3200//h,rf,6).mean((1,3))
  d=F.diagnose(projection,a['zc'][:,None]);D=F.diagnose(U,a['zc'][:,None])
  v_imm=fine['v'].reshape(1600//h,rf,3200//h,rf).mean((1,3))
  A=h*h
  assert np.max(abs(projection.sum((0,1))*A-V.sum((0,1))*2500)/np.maximum(abs(V.sum((0,1))*2500),1))<1e-7
  avg_delta=(d['v']-v_imm)*A;dyn_delta=(D['v']-d['v'])*A
  out=dict(grid=h,stage=label,retained_fine_vapor=float(v_imm.sum()*A),eq_average_vapor=float(d['v'].sum()*A),actual_coarse_vapor=float(D['v'].sum()*A),average_net_vapor=float(avg_delta.sum()),average_positive_vapor=float(np.maximum(avg_delta,0).sum()),average_negative_vapor=float(np.maximum(-avg_delta,0).sum()),dynamic_net_vapor=float(dyn_delta.sum()),dynamic_positive_vapor=float(np.maximum(dyn_delta,0).sum()),dynamic_negative_vapor=float(np.maximum(-dyn_delta,0).sum()))
  rows.append(out)
(P/'endpoint.json').write_text(json.dumps(dict(units='kg per m depth; instantaneous inventory differences, not cumulative physical phase conversion',sha256={str(p.relative_to(P.parent)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths.values()},rows=rows),indent=2)+'\n')
print(rows)
