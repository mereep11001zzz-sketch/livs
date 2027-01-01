import json, numpy as np
from pathlib import Path
from scipy.sparse import diags
from scipy.sparse.linalg import factorized
import dynamics_pv as pv
from run import geometry
P=Path(__file__).parent
Original=pv.Model
plan=json.loads((P/'PLAN.json').read_text())
class Refined(Original):
 config=plan['methods'][0]
 def __init__(self,m,omega):
    super().__init__(m,omega)
    if self.config['weighted']:
        # Weight kinetic norm by static area, scaled by mean. Constant in time.
        self.weight=np.repeat(self.A.mean()/self.A,3)
        self.solve=factorized((self.C@diags(self.weight)@self.C.T).tocsc())
    else:self.weight=np.ones(3*len(self.A))
 def repair(self,h,u,dh,w,bottom,F,zeta):
    q=(zeta+self.f)/h;target=-(self.B@(F*(q[self.a]+q[self.b])*.5))/self.R
    wf=w.ravel().copy();cf=self.C
    wf+=self.config['alpha']*self.weight*(cf.T@self.solve(target[:-1]-cf@wf))
    # W-null correction preserving partial curl target and enforcing exact energy tendency
    A=self.A;ge=(A[:,None]*h[:,None]*u).ravel()
    bern=pv.g*(h+bottom)+.5*np.sum(u*u,axis=1)
    scale=max(np.linalg.norm(ge),1.);ie=ge/scale
    direction=self.weight*(ie-cf.T@self.solve(cf@(self.weight*ie)))
    denom=np.dot(ie,direction)
    defect=(np.dot(A*bern,dh)+np.dot(ge,wf))/scale
    if denom>1e-14:wf-=direction*(defect/denom)
    return wf.reshape(u.shape)
def main():
 o={'scope':plan['scope'],'runs':[],'checks':[],'global_qualified':False,'f06_qualified_rows_produced':0}
 pv.Model=Refined
 for config in plan['methods']:
    Refined.config=config
    pv.cfg['end_nondim']=plan['horizon']
    for lev in plan['levels']:
     for case in ['moving','steady']:
      try:
        r=pv.run(geometry(lev,plan['radius_m']),case);r.update(method=config['name'],level=lev,completed=True)
        print(config['name'],lev,case,r['height_relative'],r['pv_relative'],flush=True)
      except (AssertionError,ValueError,FloatingPointError) as e:r=dict(method=config['name'],level=lev,case=case,completed=False,error=str(e))
      o['runs'].append(r)
      if lev==max(plan['levels']):
       for metric in ['height','velocity','pv']:
        t=pv.cfg['thresholds']['finest_'+metric+'_relative'];v=r.get(metric+'_relative')
        o['checks'].append(dict(method=config['name'],case=case,metric=metric,threshold=t,observed=v,passed=v is not None and v<t))
 o['passed']=sum(x['passed'] for x in o['checks']);o['failed']=len(o['checks'])-o['passed']
 (P/'REFINED-LONG.json').write_text(json.dumps(o,indent=2)+'\n')
if __name__=='__main__':main()
