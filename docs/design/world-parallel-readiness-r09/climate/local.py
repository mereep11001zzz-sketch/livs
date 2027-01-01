"""Local two-ring quadratic reconstruction diagnostic; no global solve."""
import numpy as np,json
from scipy.sparse import coo_matrix
from pathlib import Path
import base_r04 as base
from run import geometry,unit
P=Path(__file__).parent
Original=base.Model
class Local(Original):
 def __init__(self,m,omega):
  super().__init__(m,omega)
  p=self.p;n=len(p);a,b=self.a,self.b
  near=[set() for _ in range(n)]
  for i,j in zip(a,b):
   near[i].add(int(j));near[j].add(int(i))
  basis=[];stencils=[]
  for i in range(n):
   ref=np.array([0.,0.,1.]) if abs(p[i,2])<.8 else np.array([1.,0.,0.])
   e1=unit(np.cross(ref,p[i]));e2=np.cross(p[i],e1)
   basis.append([e1,e2]);ids=sorted(near[i]|set().union(*(near[j] for j in near[i]))-{i})
   ids=[j for j in ids if j!=i]
   d=p[ids]-p[i];xy=d@np.array([e1,e2]).T;scale=np.max(np.linalg.norm(xy,axis=1));xy/=scale
   x,y=xy.T;D=np.stack([x,y,x*x,x*y,y*y],axis=1);weight=1/np.linalg.norm(xy,axis=1)
   c=np.linalg.pinv(D*weight[:,None])*weight
   stencils.append((ids,c,scale))
  self.G=[]
  for k in range(3):
   row=[];col=[];val=[]
   for i,(ids,c,scale) in enumerate(stencils):
    v=(np.array(basis[i])[:,k]@c[:2])/(self.R*scale)
    row += [i]*(len(ids)+1);col+=ids+[i];val+=list(v)+[-float(v.sum())]
   self.G.append(coo_matrix((val,(row,col)),shape=(n,n)).tocsr())
  # Reconstruction of any scalar at actual face midpoint, using polynomial on local tangent plane.
  eids=[];cs=[];vv=[]
  for edge,(i,j) in enumerate(zip(a,b)):
   for cell in [i,j]:
    ids,c,scale=stencils[cell];x,y=((self.mid[edge]-p[cell])@np.array(basis[cell]).T)/scale
    v=np.array([x,y,x*x,x*y,y*y])@c*.5
    eids += [edge]*(len(ids)+1);cs+=ids+[int(cell)];vv+=list(v)+[.5-float(v.sum())]
  self.F=coo_matrix((vv,(eids,cs)),shape=(len(a),n)).tocsr()
 def vert(self,u):
  return (self.B@(self.L*np.sum((self.F@u)*self.t,axis=1)))/self.A
 def rhs(self,h,u,bottom,control=None):
  a,b=self.a,self.b;p=self.p;uf=self.F@u
  vort=self.vert(u);z=vort if control!='no_relative_vorticity' else 0.;f=self.f if control!='no_coriolis' else 0.
  F=self.L*np.sum(uf*self.n,axis=1)*(self.F@h);d=-(self.B@F)/self.A
  bern=base.g*(h+bottom)+.5*np.sum(u*u,axis=1)
  grad=np.stack([G@bern for G in self.G],axis=-1);w=-(z+f)*np.cross(p,u).T;w=w.T-grad
  w-=np.sum(w*p,axis=1)[:,None]*p
  return d,w
def main():
 base.Model=Local;out={'scope':'two-ring quadratic reconstruction; frozen R04/R05 thresholds; no global solve, no qualification','runs':[],'checks':[],'global_qualified':False,'f06_qualified_rows_produced':0}
 for horizon in [.2,2.]:
  base.cfg['end_nondim']=horizon
  for lev in [2,3,4]:
   for case in ['moving','steady','rest']:
    if horizon==2. and (lev==2 or case=='rest'):continue
    try:
     r=base.run(geometry(lev,1250000),case);r.update(level=lev,horizon=horizon,completed=True)
     print(horizon,lev,case,r['height_relative'],r['pv_relative'],flush=True)
    except (AssertionError,ValueError,FloatingPointError) as e:r=dict(level=lev,horizon=horizon,case=case,completed=False,error=str(e))
    out['runs'].append(r)
    if lev==4 and case!='rest':
     for k in ['height','velocity','pv']:
      t=base.cfg['thresholds']['finest_'+k+'_relative'];v=r.get(k+'_relative')
      out['checks'].append(dict(horizon=horizon,case=case,metric=k,threshold=t,observed=v,passed=v is not None and v<t))
 out['passed']=sum(x['passed'] for x in out['checks']);out['failed']=len(out['checks'])-out['passed'];(P/'LOCAL-RESULTS.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
