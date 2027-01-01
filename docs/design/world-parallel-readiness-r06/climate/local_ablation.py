import json,numpy as np
from pathlib import Path
from run import geometry
import local,base_r04 as base
P=Path(__file__).parent
class Candidate(local.Local):
 flux_fraction=0.
 def face(self,u):return (1-self.flux_fraction)*(u[self.a]+u[self.b])*.5+self.flux_fraction*(self.F@u)
 def vert(self,u):return (self.B@(self.L*np.sum(self.face(u)*self.t,axis=1)))/self.A
 def rhs(self,h,u,bottom,control=None):
  p=self.p;uf=self.face(u);z=self.vert(u) if control!='no_relative_vorticity' else 0.;f=self.f if control!='no_coriolis' else 0.
  F=self.L*np.sum(uf*self.n,axis=1)*self.face(h);d=-(self.B@F)/self.A
  bern=base.g*(h+bottom)+.5*np.sum(u*u,axis=1)
  grad=np.stack([G@bern for G in self.G],axis=-1);w=-(z+f)*np.cross(p,u).T;w=w.T-grad
  w-=np.sum(w*p,axis=1)[:,None]*p
  return d,w
def main():
 base.Model=Candidate;out={'scope':'ablation of face reconstruction vs fixed quadratic gradient; no global solve; no adoption','runs':[],'checks':[]}
 for f in [0.,.25,.5]:
  Candidate.flux_fraction=f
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
 out['passed']=sum(x['passed'] for x in out['checks']);out['failed']=len(out['checks'])-out['passed'];(P/'ABLATION-RESULTS.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
