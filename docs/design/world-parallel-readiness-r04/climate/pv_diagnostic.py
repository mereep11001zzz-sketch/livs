"""Locate steady-flow PV convergence bottleneck, without changing original thresholds."""
import numpy as np,json
from pathlib import Path
from dynamics import cfg,Model,geometry,g,rms
P=Path(__file__).parent;out=[]
for l in cfg['levels']:
 R=cfg['radius_m'][0];m=geometry(l,R);om=cfg['planet_equatorial_speed_m_s']/R;M=Model(m,om)
 h,u,b,pve=M.exact(0,'steady');h0=h.copy();u0=u.copy()
 end=cfg['end_nondim']/om;dt=cfg['cfl']*np.min(m['D'])/(np.sqrt(g*h.max())+np.max(np.linalg.norm(u,axis=1)));n=int(np.ceil(end/dt))
 pvinit=(M.vert(u)+M.f)/h
 for i in range(n):h,u=M.step(h,u,b,end/n,None)
 pv=(M.vert(u)+M.f)/h;d=pv-pve;A=m['A'];a,b=m['a'],m['b'];deg=np.bincount(np.r_[a,b],minlength=len(A));ring0=deg==5;near0=ring0.copy();near0[a[ring0[b]]]=True;near0[b[ring0[a]]]=True
 def region(q):
  return dict(count=int(q.sum()),area_fraction=float(A[q].sum()/A.sum()),error_relative=float(rms(d[q],A[q])/rms(pve,A)),initial_relative=float(rms((pvinit-pve)[q],A[q])/rms(pve,A)),share_end_squared_error=float(np.sum(A[q]*d[q]**2)/np.sum(A*d*d)))
 record=dict(level=l,cells=len(A),total=region(np.ones(len(A),bool)),pentagons=region(ring0),pentagon_neighbors_else=region(near0&~ring0),others=region(~near0))
 # source vorticity discretization vs evolution difference on identical output state
 record['initial_curl_rel']=float(rms(pvinit-pve,A)/rms(pve,A));record['end_minus_initial_pv_rel']=float(rms(pv-pvinit,A)/rms(pve,A));out.append(record)
 if l==4:
  np.savez_compressed(P/'pv-steady-level4.npz',positions=m['p'],cell_area_m2=A,neighbor_degree=deg,pentagon_near=near0,exact_pv=pve,init_pv=pvinit,final_pv=pv,final_depth_m=h,final_velocity_m_s=u)
(P/'PV-DIAGNOSTIC.json').write_text(json.dumps(dict(scope='diagnostic separation, no change to space convergence threshold',rows=out),indent=2)+'\n')
print(out)
