"""Ablate reconstruction of curl separately from adjoint mass/energy stencil."""
import json,numpy as np
from scipy.sparse import coo_matrix
from pathlib import Path
from run import geometry
from local_adjoint import Adj
import base_r04 as base
P=Path(__file__).parent
class Split(Adj):
 mass_fraction=0.
 curl_fraction=1.
 def __init__(self,m,omega):
  self.fraction=1.
  super().__init__(m,omega)
  e=len(self.a);i=np.arange(e);G=coo_matrix((np.full(2*e,.5),(np.r_[i,i],np.r_[self.a,self.b])),shape=(e,len(self.A))).tocsr()
  W=self.F
  self.F=self.mass_fraction*W+(1-self.mass_fraction)*G
  self.V=self.curl_fraction*W+(1-self.curl_fraction)*G
 def vert(self,u):
  return (self.B@(self.L*np.sum((self.V@u)*self.t,axis=1)))/self.A
def main():
 base.Model=Split;out={'scope':'separate local mass adjoint and curl stencil; held-out second radius, no global solve; no adoption','runs':[],'checks':[]}
 for a,b in [(0,1),(0,.5),(.25,1),(.25,.5)]:
  Split.mass_fraction=a;Split.curl_fraction=b
  for horizon,R in [(2.,1250000),(.2,6371220)]:
   base.cfg['end_nondim']=horizon
   for case in ['moving','steady']:
    try:
     r=base.run(geometry(4,R),case);r.update(level=4,horizon=horizon,radius_m=R,mass_fraction=a,curl_fraction=b,completed=True)
     print(a,b,horizon,R,case,r['height_relative'],r['pv_relative'],flush=True)
    except (AssertionError,ValueError,FloatingPointError) as e:r=dict(level=4,horizon=horizon,radius_m=R,case=case,mass_fraction=a,curl_fraction=b,completed=False,error=str(e))
    out['runs'].append(r)
    for k in ['height','velocity','pv']:
     t=base.cfg['thresholds']['finest_'+k+'_relative'];v=r.get(k+'_relative')
     out['checks'].append(dict(horizon=horizon,radius_m=R,case=case,metric=k,mass_fraction=a,curl_fraction=b,threshold=t,observed=v,passed=v is not None and v<t))
 out['passed']=sum(x['passed'] for x in out['checks']);out['failed']=len(out['checks'])-out['passed'];(P/'LOCAL-SPLIT-RESULTS.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
