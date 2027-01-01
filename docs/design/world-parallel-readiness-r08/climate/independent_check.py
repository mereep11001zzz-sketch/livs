"""Held-out rotating analytic cases plus error controls; independent LS curl and energy derivative."""
import json,time
import numpy as np
from pathlib import Path
from run import geometry,unit
from moment import Moment
from local_adjoint import Adj
import base_r04 as b
P=Path(__file__).parent
b.cfg['end_nondim']=2.;b.axis=unit(np.array([.71,-.31,.63]));b.tilt=unit(np.array([.66,.2,-.51]));b.cfg['inertial_equatorial_speed_m_s']=47.;b.cfg['steady_equatorial_speed_m_s']=19.
class Capture(Moment):
 last=None
 def invariants(self,h,u,bottom):
  Capture.last=(self,h.copy(),u.copy(),bottom.copy());return super().invariants(h,u,bottom)
def residual(M,h,u,bot,negative=False):
 dh,du=M.rhs(h,u,bot);du=-du if negative else du
 v=M.A*(b.g*(h+bot)+.5*np.sum(u*u,axis=1))*dh;w=M.A*h*np.sum(u*du,axis=1)
 return float(abs(v.sum()+w.sum())/(np.sum(abs(v)+abs(w))+1e-30))
def ls_pv(M,h,u,t,case):
 grad=np.stack([G@u for G in M.G],axis=1);c=np.stack([grad[:,1,2]-grad[:,2,1],grad[:,2,0]-grad[:,0,2],grad[:,0,1]-grad[:,1,0]],axis=1);pv=(np.sum(c*M.p,axis=1)+M.f)/h;exact=M.exact(t,case)[3];return float(b.rms(pv-exact,M.A)/b.rms(exact,M.A))
R=1250000;runs=[];cost=[]
for name,model,level,case,nmult,control in [('baseline',Adj,4,'moving',1,None),('moment',Capture,4,'moving',1,None),('moment',Capture,4,'steady',1,None),('moment',Capture,3,'moving',2,None),('moment',Capture,3,'moving',1,None),('moment',Capture,3,'moving',1,'no_coriolis'),('moment',Capture,3,'moving',1,'no_relative_vorticity'),('moment',Capture,3,'rest',1,None)]:
 b.Model=model;model.fraction=.5;t=time.perf_counter();m=geometry(level,R)
 try:r=b.run(m,case,nmult=nmult,control=control);r['completed']=True
 except (AssertionError,ValueError,FloatingPointError) as e:r=dict(case=case,completed=False,error=str(e))
 if r['completed'] and name=='moment':
  M,h,u,bot=Capture.last;r['independent_pv_relative']=ls_pv(M,h,u,r['world_s'],case)
  sh,su,sb,_=M.exact(0,case);rng=np.random.default_rng(882);sh=sh.astype(float)+50*rng.normal(size=len(sh));du=rng.normal(size=su.shape);du-=np.sum(du*M.p,axis=1)[:,None]*M.p;su+=du
  r['energy_derivative_relative']=residual(M,sh,su,sb);r['negative_energy_derivative_relative']=residual(M,sh,su,sb,True)
 r.update(candidate=name,level=level,radius_m=R,nmult=nmult,control=control,horizon=2.);runs.append(r);cost.append(dict(candidate=name,level=level,case=case,nmult=nmult,control=control,wall_s=time.perf_counter()-t));print(name,level,case,control,r.get('height_relative'),r.get('pv_relative'),r.get('independent_pv_relative'),flush=True)
 (P/'HELDOUT-RESULTS.json').write_text(json.dumps(runs,indent=2)+'\n');(P/'HELDOUT-COST.json').write_text(json.dumps(cost,indent=2)+'\n')
