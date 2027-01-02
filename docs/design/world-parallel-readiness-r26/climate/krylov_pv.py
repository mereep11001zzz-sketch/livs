"""Two-direction local tendency minimization with exact compatible rates.
Pointwise rotation work and global enstrophy are constraints, no case-fit.
"""
import numpy as np
from higher_curl import CubicQuadrature
from projected_modes import ProjectedToroidal
import base_r04 as base
class KrylovPV(CubicQuadrature):
 local_iterations=2
 def rhs(self,h,u,bottom,control=None):
  p=self.p;A=self.A;normal=np.sum((self.F@(self.mass_momentum(h[:,None]*u) if hasattr(self,"mass_momentum") else h[:,None]*u))*self.n,axis=1);flux=self.L*normal;d=-(self.B@flux)/A
  bern=base.g*(h+bottom)+.5*np.sum(u*u,axis=1);g=-(self.F.T@((self.L*(bern[self.a]-bern[self.b]))[:,None]*self.n))/A[:,None];g-=np.sum(g*p,axis=1)[:,None]*p
  if hasattr(self,"pressure_map"):g=self.pressure_map(g)
  z=self.vert(u);f=self.f;rot=-((z if control!='no_relative_vorticity' else 0.)+(f if control!='no_coriolis' else 0.))[:,None]*np.cross(p,u);a=rot-g;a-=np.sum(a*p,axis=1)[:,None]*p
  if control is not None:return d,a
  q=(z+f)/h;target=-(self.B@self.target_flux(h,u,z,flux))/A;zz=self.vert(a);res=zz-target
  x=A*q*zz;y=-.5*A*q*q*d;raw=float(x.sum()+y.sum());norm=float(np.sum(abs(x)+abs(y)))+1e-30
  J=np.cross(p,u);J2=np.sum(J*J,axis=1)
  def direction(v):
   c=np.divide(np.sum(v*J,axis=1),h*J2,out=np.zeros(len(h)),where=J2>1e-24);return c[:,None]*J
  d1=direction(self.raw_adjoint(q));z1=self.vert(d1);c1=float(np.dot(A*q,z1));corr=np.zeros_like(d1);zz1=zz.copy()
  # Degenerate local direction: try the exact compatible adjoint. If no
  # feasible direction exists, return raw dynamics and record the unresolved
  # tendency instead of silently violating the enstrophy constraint.
  if abs(c1)<=1e-45:
   d1=direction(self.curl_adjoint_area(q));z1=self.vert(d1);c1=float(np.dot(A*q,z1))
   if abs(c1)<=1e-45:
    self.pv_stats['degenerate_constraints']=self.pv_stats.get('degenerate_constraints',0)+1
    self.pv_stats['corrected_enstrophy_tendency_max']=max(self.pv_stats['corrected_enstrophy_tendency_max'],abs(raw)/norm)
    return d,a
  if abs(c1)>1e-45:k=-raw/c1;corr=k*d1;zz1=zz+k*z1
  scale=float(np.sqrt(np.sum(A*target*target)))+1e-30
  before=float(np.sqrt(np.sum(A*(zz1-target)**2))/scale);basis=[]
  # residual-minimizing directions are orthogonalized in actual C' rate
  # space. Every direction separately has zero enstrophy tendency/point work.
  for i in range(self.local_iterations):
   res=zz1-target;dr=(self.residual_direction(self.raw_adjoint(res),h,J,J2) if hasattr(self,"residual_direction") else direction(self.raw_adjoint(res)));dz=self.vert(dr)
   if abs(c1)>1e-45:
    c=float(np.dot(A*q,dz))/c1;dr-=c*d1;dz-=c*z1
   for vec,rate,den in basis:
    c=float(np.dot(A*rate,dz))/den;dr-=c*vec;dz-=c*rate
   den=float(np.dot(A*dz,dz))
   if den>1e-60:
    step=-float(np.dot(A*res,dz))/den;corr+=step*dr;zz1+=step*dz;basis.append((dr,dz,den))
  after=float(np.sqrt(np.sum(A*(zz1-target)**2))/scale);err=abs(float(np.sum(A*q*zz1)+y.sum()))/norm;adj=a+corr
  pvs=self.pv_stats;pvs['calls']+=1
  def upd(k,v):pvs[k]=max(pvs[k],float(v))
  upd('raw_enstrophy_tendency_max',abs(raw)/norm);upd('corrected_enstrophy_tendency_max',err);upd('relative_rotation_change_max',np.sqrt(np.sum(A[:,None]*corr*corr))/max(np.sqrt(np.sum(A[:,None]*rot*rot)),1e-30));upd('relative_work_max',abs(np.sum(A*h*np.sum(u*corr,axis=1)))/(np.sum(A*h*np.linalg.norm(u,axis=1)*np.linalg.norm(corr,axis=1))+1e-30));upd('pv_flux_tendency_error_max',after);upd('local_step_error_before_max',before);upd('local_step_error_after_max',after);upd('local_step_increase_max',max(0.,after-before))
  return d,adj
class KrylovToroidal(KrylovPV,ProjectedToroidal):
 # explicit init keeps analytic correction; MRO ensures physical rhs above.
 def __init__(self,m,omega):ProjectedToroidal.__init__(self,m,omega)
