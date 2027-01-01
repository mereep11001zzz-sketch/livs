"""Independent derivative-energy and curl-estimator test (not a PV conservation theorem)."""
import json,numpy as np
from pathlib import Path
from local_adjoint import Adj
from run import geometry
import base_r04 as b
P=Path(__file__).parent
class Capture(Adj):
 last=None
 def invariants(self,h,u,bottom):
  Capture.last=(self,h.copy(),u.copy(),bottom.copy())
  return super().invariants(h,u,bottom)
def curl_ls(M,u):
 # Different operator from flux-circulation in RHS: tangent gradient components, radial curl.
 grad=np.stack([G@u for G in M.G],axis=1)
 c=np.stack([grad[:,1,2]-grad[:,2,1],grad[:,2,0]-grad[:,0,2],grad[:,0,1]-grad[:,1,0]],axis=1)
 return np.sum(c*M.p,axis=1)
def energy_derivative(M,h,u,bottom,negative=False):
 dh,du=M.rhs(h,u,bottom)
 if negative:du=-du
 bern=b.g*(h+bottom)+.5*np.sum(u*u,axis=1)
 a=M.A*bern*dh;c=M.A*h*np.sum(u*du,axis=1)
 return abs(float(a.sum()+c.sum()))/(float(abs(a).sum()+abs(c).sum())+1e-30)
def main():
 b.Model=Capture;Capture.fraction=.5;b.cfg['end_nondim']=2.;runs=[]
 for R in b.cfg['radius_m']:
  for case in ['moving','steady']:
   m=geometry(4,R);r=b.run(m,case)
   M,h,u,bot=Capture.last;exact=M.exact(r['world_s'],case)[3];ls=(curl_ls(M,u)+M.f)/h;pvrel=b.rms(ls-exact,M.A)/b.rms(exact,M.A)
   # independent initial analytical solid rotation and randomized non-equilibrium check.
   sh,su,sb,sp=M.exact(0,case);rng=np.random.default_rng(527)
   sh=sh+50*rng.normal(size=len(sh));delta=rng.normal(size=su.shape);delta-=np.sum(delta*M.p,axis=1)[:,None]*M.p;su+=delta
   e=energy_derivative(M,sh,su,sb);neg=energy_derivative(M,sh,su,sb,True)
   print(R,case,pvrel,e,neg,flush=True)
   runs.append(dict(radius_m=R,case=case,level=4,independent_pv_relative=float(pvrel),rhs_pv_relative=r['pv_relative'],energy_derivative_relative=e,negative_energy_derivative_relative=neg,base_result=r))
   (P/'INDEPENDENT-RESULTS.json').write_text(json.dumps({'scope':'Independent final curl estimate; same physical state; randomized energy exchange derivative and sign-negative control','runs':runs},indent=2)+'\n')
if __name__=='__main__':main()
