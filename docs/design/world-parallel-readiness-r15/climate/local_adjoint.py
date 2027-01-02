"""Local conservative face reconstruction/pressure-adjoint comparison."""
import json,numpy as np
from pathlib import Path
from run import geometry
from local import Local
import base_r04 as base
P=Path(__file__).parent
class Adj(Local):
 fraction=1.
 def __init__(self,m,omega):
  super().__init__(m,omega)
  from scipy.sparse import coo_matrix
  e=len(self.a);i=np.arange(e);g=coo_matrix((np.full(2*e,.5),(np.r_[i,i],np.r_[self.a,self.b])),shape=(e,len(self.A))).tocsr()
  self.F=self.fraction*self.F+(1-self.fraction)*g
 def rhs(self,h,u,bottom,control=None):
  p=self.p;uf=self.F@u;z=self.vert(u) if control!='no_relative_vorticity' else 0.;f=self.f if control!='no_coriolis' else 0.
  fh=self.F@h;F=self.L*np.sum(uf*self.n,axis=1)*fh;d=-(self.B@F)/self.A
  bern=base.g*(h+bottom)+.5*np.sum(u*u,axis=1)
  grad=-(self.F.T@((fh*self.L*(bern[self.a]-bern[self.b]))[:,None]*self.n))/(self.A[:,None]*h[:,None])
  w=-(z+f)*np.cross(p,u).T;w=w.T-grad
  w-=np.sum(w*p,axis=1)[:,None]*p
  return d,w
def main():
 base.Model=Adj;out={'scope':'local mass-face reconstruction and pressure-adjoint pair; exact semi-discrete energy exchange; no global solve, no adoption','runs':[],'checks':[]}
 for f in [.5,1.]:
  Adj.fraction=f
  for horizon in [.2,2.]:
   base.cfg['end_nondim']=horizon
   for lev in [3,4]:
    for case in ['moving','steady']:
     try:
      r=base.run(geometry(lev,1250000),case);r.update(level=lev,horizon=horizon,flux_fraction=f,completed=True)
      print(f,horizon,lev,case,r['height_relative'],r['pv_relative'],flush=True)
     except (AssertionError,ValueError,FloatingPointError) as e:r=dict(level=lev,horizon=horizon,case=case,flux_fraction=f,completed=False,error=str(e))
     out['runs'].append(r)
     if lev==4:
      for k in ['height','velocity','pv']:
       t=base.cfg['thresholds']['finest_'+k+'_relative'];v=r.get(k+'_relative')
       out['checks'].append(dict(horizon=horizon,case=case,metric=k,flux_fraction=f,threshold=t,observed=v,passed=v is not None and v<t))
 out['passed']=sum(x['passed'] for x in out['checks']);out['failed']=len(out['checks'])-out['passed'];(P/'LOCAL-ADJOINT-RESULTS.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
