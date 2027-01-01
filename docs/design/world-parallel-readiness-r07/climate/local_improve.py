"""Separate local face evaluation of mass depth, velocity and circulation.
Adjoint pairing remains exact for each choice. No global solve or fitted forcing.
Variants predeclared; use pure quadratic on depth/curl or centered interpolation as controls.
"""
import json,numpy as np
from pathlib import Path
from scipy.sparse import coo_matrix
from local import Local
from run import geometry
import base_r04 as b
P=Path(__file__).parent
class Improved(Local):
 depth_fraction=1.
 curl_fraction=1.
 velocity_fraction=.5
 def __init__(self,m,omega):
  super().__init__(m,omega)
  e=len(self.a);i=np.arange(e);g=coo_matrix((np.full(2*e,.5),(np.r_[i,i],np.r_[self.a,self.b])),shape=(e,len(self.A))).tocsr()
  f=self.F
  self.F=self.velocity_fraction*f+(1-self.velocity_fraction)*g
  self.H=self.depth_fraction*f+(1-self.depth_fraction)*g
  self.C=self.curl_fraction*f+(1-self.curl_fraction)*g
  # The spherical edge arc mean for a linear Cartesian field is midpoint * sinc(theta/2).
  self.arc=np.sinc(m['theta']/(2*np.pi))
 def vert(self,u):
  return (self.B@(self.L*self.arc*np.sum((self.C@u)*self.t,axis=1)))/self.A
 def rhs(self,h,u,bottom,control=None):
  p=self.p;uf=self.F@u;z=self.vert(u) if control!='no_relative_vorticity' else 0.;f=self.f if control!='no_coriolis' else 0.
  fh=self.H@h;FL=fh*self.L*self.arc
  d=-(self.B@(FL*np.sum(uf*self.n,axis=1)))/self.A
  bern=b.g*(h+bottom)+.5*np.sum(u*u,axis=1)
  grad=-(self.F.T@((FL*(bern[self.a]-bern[self.b]))[:,None]*self.n))/(self.A[:,None]*h[:,None])
  w=-(z+f)[:,None]*np.cross(p,u)-grad
  w-=np.sum(w*p,axis=1)[:,None]*p
  return d,w
def main():
 b.Model=Improved;b.cfg['end_nondim']=2.
 runs=[]
 for variant,v,h,c in [('arc_control',.5,.5,.5),('depth_curl_quadratic',.5,1.,1.),('curl_quadratic',.5,.5,1.),('depth_quadratic',.5,1.,.5),('centered_flux_quadratic_curl',0.,0.,1.)]:
  Improved.velocity_fraction=v;Improved.depth_fraction=h;Improved.curl_fraction=c
  for case in ['moving','steady']:
   try:
    r=b.run(geometry(4,1250000),case);r.update(radius_m=1250000,level=4,variant=variant,completed=True)
    print(variant,case,r['height_relative'],r['pv_relative'],r['energy_dynamic_relative'],flush=True)
   except (AssertionError,ValueError,FloatingPointError) as e:r=dict(variant=variant,case=case,radius_m=1250000,level=4,completed=False,error=str(e))
   runs.append(r)
   (P/'LOCAL-IMPROVEMENT-RESULTS.json').write_text(json.dumps({'scope':'alternative conservative pressure adjoint face depth/velocity and curl interpolation, matched long test','runs':runs},indent=2)+'\n')
if __name__=='__main__':main()
