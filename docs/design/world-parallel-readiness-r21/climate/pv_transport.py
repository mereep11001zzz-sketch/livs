"""Compatible PV diagnostics and energy-neutral global enstrophy constraint.
No reference fields or gates enter the correction. State-dependent rotational correction
preserves mass and pointwise kinetic work; not a local PV flux proof.
"""
import numpy as np
from fast_complex import RankStable
import base_r04 as base
class EnstrophyNeutral(RankStable):
 correction=True
 local_steps=0
 face_mode='centered'
 def __init__(self,m,omega):
  super().__init__(m,omega);self.pv_stats=dict(calls=0,raw_enstrophy_tendency_max=0.,corrected_enstrophy_tendency_max=0.,relative_rotation_change_max=0.,relative_work_max=0.,pv_flux_tendency_error_max=0.,local_step_error_before_max=0.,local_step_error_after_max=0.,local_step_increase_max=0.)
 def curl_adjoint_area(self,q):
  # C' = C P, P area-self-adjoint. Gradient of sum A z q in area metric.
  v=np.stack([x.T@(self.B.T@q) for x in self.VC],axis=1)/self.A[:,None]
  v-=np.sum(v*self.p,axis=1)[:,None]*self.p
  return self.project(v)
 def rhs(self,h,u,bottom,control=None):
  # Preserve R16/R17 pressure-gradient and mass adjoint pair.
  p=self.p;normal=np.sum((self.F@(h[:,None]*u))*self.n,axis=1);flux=self.L*normal;d=-(self.B@flux)/self.A
  bern=base.g*(h+bottom)+.5*np.sum(u*u,axis=1);g=-(self.F.T@((self.L*(bern[self.a]-bern[self.b]))[:,None]*self.n))/self.A[:,None];g-=np.sum(g*p,axis=1)[:,None]*p
  z=self.vert(u);f=self.f;rot=-( (z if control!='no_relative_vorticity' else 0.)+(f if control!='no_coriolis' else 0.))[:,None]*np.cross(p,u);a=rot-g
  a-=np.sum(a*p,axis=1)[:,None]*p
  if control is not None:return d,a # omit correction on explicit removed-physics controls
  q=(z+f)/h;grad=self.curl_adjoint_area(q)
  x=self.A*np.sum(grad*a,axis=1);y=-.5*self.A*q*q*d
  raw=float(x.sum()+y.sum());norm=float(np.sum(abs(x)+abs(y)))+1e-30
  # Projection onto each cell's tangent direction perpendicular to u; pointwise work zero.
  J=np.cross(p,u);J2=np.sum(J*J,axis=1);coef=np.divide(np.sum(grad*J,axis=1),h*J2,out=np.zeros(len(h)),where=J2>1e-24)
  direction=coef[:,None]*J;den=float(np.sum(self.A*np.sum(grad*direction,axis=1)))
  corr=-raw/den*direction if den>1e-45 and self.correction else np.zeros_like(a)
  adj=a+corr
  # Reference-free comparison to conservative centered PV transport using same mass flux.
  # This is an independent tendency diagnostic, NOT imposed by the global constraint.
  face=.5*(q[self.a]+q[self.b])
  if self.face_mode=='moment':
   # Face-average moment reconstruction, plus minimum Euclidean correction to
   # make its global enstrophy transfer equal centered flux (not local equality).
   delta=self.F@q-face;work=flux*(q[self.a]-q[self.b]);ww=float(np.dot(work,work))
   if ww>1e-60:delta-=float(np.dot(work,delta))/ww*work
   face+=delta
  target=-(self.B@(self.target_flux(h,u,z,flux) if self.face_mode=='product' else flux*face))/self.A
  zz=self.vert(adj);scale=float(np.sqrt(np.sum(self.A*target*target)))+1e-30
  before=float(np.sqrt(np.sum(self.A*(zz-target)**2))/scale)
  # One exact line minimization in the energy- and global-enstrophy-neutral
  # rotational direction. Target is conservative centered PV flux, not a reference solution.
  for _ in range(self.local_steps):
   res=zz-target;gr=self.curl_adjoint_area(res);cr=np.divide(np.sum(gr*J,axis=1),h*J2,out=np.zeros(len(h)),where=J2>1e-24);dr=cr[:,None]*J
   if den>1e-45:dr-=float(np.sum(self.A*np.sum(grad*dr,axis=1)))/den*direction
   dz=self.vert(dr);den2=float(np.sum(self.A*dz*dz))
   alpha=-float(np.sum(self.A*res*dz))/den2 if den2>1e-60 else 0.
   corr+=alpha*dr;adj=a+corr;zz=zz+alpha*dz
  after=float(np.sqrt(np.sum(self.A*(zz-target)**2))/scale)
  err=abs(raw+float(np.sum(self.A*np.sum(grad*corr,axis=1))))/norm
  pvs=self.pv_stats;pvs['calls']+=1
  def update(k,v):pvs[k]=max(pvs[k],float(v))
  update('raw_enstrophy_tendency_max',abs(raw)/norm);update('corrected_enstrophy_tendency_max',err)
  update('relative_rotation_change_max',np.sqrt(np.sum(self.A[:,None]*corr*corr))/max(np.sqrt(np.sum(self.A[:,None]*rot*rot)),1e-30))
  update('relative_work_max',abs(np.sum(self.A*h*np.sum(u*corr,axis=1)))/(np.sum(abs(self.A*h*np.sum(u*rot,axis=1)))+np.sum(self.A*h*np.linalg.norm(u,axis=1)*np.linalg.norm(corr,axis=1))+1e-30))
  update('pv_flux_tendency_error_max',after);update('local_step_error_before_max',before);update('local_step_error_after_max',after);update('local_step_increase_max',max(0.,after-before))
  return d,adj
class PVControl(EnstrophyNeutral):correction=False

class LocalPVStep(EnstrophyNeutral):local_steps=1

class MomentPVStep(LocalPVStep):face_mode='moment'
