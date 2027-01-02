"""R19: mean absolute-vorticity momentum flux and reduced projection constrained solve.
All targets depend only on current state and geometry, never reference fields/gates.
"""
import numpy as np
from pv_transport import LocalPVStep,MomentPVStep
import base_r04 as base
class ProductPVStep(LocalPVStep):
 ordering='MMD_AT_PLUS_A'
 face_mode='product'
 def target_flux(self,h,u,z,flux):
  q=(z+self.f)/h;dq=q[self.a]-q[self.b];avg=.5*(q[self.a]+q[self.b])
  baseflux=flux*avg
  # Reconstruct mean absolute-vorticity momentum directly, avoiding product
  # of separately reconstructed means q and hu. Enstrophy transfer correction
  # is minimum Euclidean correction in flux space, no per-case weights.
  raw=self.L*np.sum((self.F@((z+self.f)[:,None]*u))*self.n,axis=1)
  delta=raw-baseflux;den=float(np.dot(dq,dq))
  if den>1e-60:delta-=float(np.dot(dq,delta))/den*dq
  return baseflux+delta
class MatchedMoment(MomentPVStep):
 ordering='MMD_AT_PLUS_A'
class ReducedPV(ProductPVStep):
 """Energy-neutral two-direction constrained line solve with raw local adjoint directions.
 Actual C' is used for direction rates, enforcing global enstrophy and testing the
 target residual without projecting both adjoint directions. Eliminates one global solve.
 """
 def raw_adjoint(self,q):
  v=np.stack([x.T@(self.B.T@q) for x in self.VC],axis=1)/self.A[:,None]
  return v-np.sum(v*self.p,axis=1)[:,None]*self.p
 def rhs(self,h,u,bottom,control=None):
  p=self.p;A=self.A;normal=np.sum((self.F@(h[:,None]*u))*self.n,axis=1);flux=self.L*normal;d=-(self.B@flux)/A
  bern=base.g*(h+bottom)+.5*np.sum(u*u,axis=1);g=-(self.F.T@((self.L*(bern[self.a]-bern[self.b]))[:,None]*self.n))/A[:,None];g-=np.sum(g*p,axis=1)[:,None]*p
  z=self.vert(u);f=self.f;rot=-((z if control!='no_relative_vorticity' else 0.)+(f if control!='no_coriolis' else 0.))[:,None]*np.cross(p,u);a=rot-g;a-=np.sum(a*p,axis=1)[:,None]*p
  if control is not None:return d,a
  q=(z+f)/h;target=-(self.B@self.target_flux(h,u,z,flux))/A;zz=self.vert(a);res=zz-target
  x=A*q*zz;y=-.5*A*q*q*d;raw=float(x.sum()+y.sum());norm=float(np.sum(abs(x)+abs(y)))+1e-30
  J=np.cross(p,u);J2=np.sum(J*J,axis=1)
  def direction(v):
   c=np.divide(np.sum(v*J,axis=1),h*J2,out=np.zeros(len(h)),where=J2>1e-24);return c[:,None]*J
  # The raw adjoint is geometry-local, not claimed to equal C'^T. Actual C' rates
  # below enforce the constraints and measure a true descent direction.
  d1=direction(self.raw_adjoint(q));d2=direction(self.raw_adjoint(res));z1=self.vert(d1);z2=self.vert(d2)
  c1=float(np.dot(A*q,z1));c2=float(np.dot(A*q,z2))
  scale=float(np.sqrt(np.sum(A*target*target)))+1e-30
  if abs(c1)>1e-45:
   k=-raw/c1;corr=k*d1;zz1=zz+k*z1
   v=d2-c2/c1*d1;vz=z2-c2/c1*z1
  elif abs(c2)>1e-45:
   k=-raw/c2;corr=k*d2;zz1=zz+k*z2;v=np.zeros_like(d1);vz=np.zeros_like(z1)
  else:
   corr=np.zeros_like(d1);zz1=zz;v=np.zeros_like(d1);vz=np.zeros_like(z1)
  before=float(np.sqrt(np.sum(A*(zz1-target)**2))/scale);den=float(np.dot(A*vz,vz));alpha=-float(np.dot(A*(zz1-target),vz))/den if den>1e-60 else 0.;corr+=alpha*v;zz2=zz1+alpha*vz;after=float(np.sqrt(np.sum(A*(zz2-target)**2))/scale)
  err=abs(float(np.sum(A*q*zz2)+y.sum()))/norm;adj=a+corr
  pvs=self.pv_stats;pvs['calls']+=1
  def update(k,v):pvs[k]=max(pvs[k],float(v))
  update('raw_enstrophy_tendency_max',abs(raw)/norm);update('corrected_enstrophy_tendency_max',err)
  update('relative_rotation_change_max',np.sqrt(np.sum(A[:,None]*corr*corr))/max(np.sqrt(np.sum(A[:,None]*rot*rot)),1e-30))
  update('relative_work_max',abs(np.sum(A*h*np.sum(u*corr,axis=1)))/(np.sum(A*h*np.linalg.norm(u,axis=1)*np.linalg.norm(corr,axis=1))+1e-30))
  update('pv_flux_tendency_error_max',after);update('local_step_error_before_max',before);update('local_step_error_after_max',after);update('local_step_increase_max',max(0.,after-before))
  return d,adj
