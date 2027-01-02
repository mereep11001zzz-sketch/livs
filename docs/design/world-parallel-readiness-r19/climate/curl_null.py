"""Geometry-only, area-orthogonal projection onto discrete mean circulation nullspace.
Apply paired projection and its h-weighted adjoint to pressure and mass flux.
No solution or reference data enters the construction.
"""
import numpy as np
from scipy.sparse import diags, hstack, vstack
from scipy.sparse.linalg import splu
from local_circulation import LocalCirculation
import base_r04 as base
class CurlNull(LocalCirculation):
 # Core projection uses integrated curl (shared signed edges); remove sole constant null.
 def __init__(self,m,omega):
  super().__init__(m,omega);p=self.p;N=len(p);ref=np.where(abs(p[:,2,None])<.8,[0.,0.,1.],[1.,0.,0.]);a=np.cross(ref,p);a/=np.linalg.norm(a,axis=1)[:,None];b=np.cross(p,a);self.ta=a;self.tb=b;self.w=self.A/np.mean(self.A)
  C=[self.B@x/self.R for x in self.VC];Ca=sum(C[k]@diags(a[:,k]) for k in range(3));Cb=sum(C[k]@diags(b[:,k]) for k in range(3))
  K=hstack([Ca,Cb],format='csr');self.K=K;self.Kr=K[:-1].tocsr();self.inv=np.tile(1/self.w,2);self.KT=self.Kr.T.tocsr()
  G=(self.Kr@diags(self.inv)@self.KT).tocsc();self.gram=G;self.factor=splu(G,permc_spec='MMD_AT_PLUS_A')
  self.proj_max_residual=0.;self.proj_max_change=0.;self.proj_calls=0
  self.null_diag=dict(cells=N,curl_nnz=K.nnz,gram_nnz=G.nnz,lu_nnz=self.factor.L.nnz+self.factor.U.nnz,diagonal_pivot_min=float(np.min(abs(self.factor.U.diagonal()))),diagonal_pivot_max=float(np.max(abs(self.factor.U.diagonal()))),zero_integral_max=float(np.max(abs(np.asarray(K.sum(axis=0)).ravel()))))
 def project(self,u):
  x=np.r_[np.sum(u*self.ta,axis=1),np.sum(u*self.tb,axis=1)];rhs=self.Kr@x;y=self.factor.solve(rhs)
  corr=self.inv*(self.KT@y);z=x-corr;out=z[:len(self.p),None]*self.ta+z[len(self.p):,None]*self.tb
  err=np.linalg.norm(self.K@z)/max(np.linalg.norm(self.K@x),1e-30);change=np.linalg.norm(corr)/max(np.linalg.norm(x),1e-30)
  self.proj_max_residual=max(self.proj_max_residual,float(err));self.proj_max_change=max(self.proj_max_change,float(change));self.proj_calls+=1
  return out
 def pressure(self,h,bern):
  fh=self.F@h;FL=fh*self.L
  g=-(self.F.T@((FL*(bern[self.a]-bern[self.b]))[:,None]*self.n))/(self.A[:,None]*h[:,None]);g-=np.sum(g*self.p,axis=1)[:,None]*self.p
  return self.project(g)
 def rhs(self,h,u,bottom,control=None):
  p=self.p;v=self.project(h[:,None]*u)/h[:,None];fh=self.F@h;FL=fh*self.L;normal=np.sum((self.F@v)*self.n,axis=1);d=-(self.B@(FL*normal))/self.A
  bern=base.g*(h+bottom)+.5*np.sum(u*u,axis=1);grad=self.pressure(h,bern)
  z=self.vert(u) if control!='no_relative_vorticity' else 0.;f=self.f if control!='no_coriolis' else 0.
  w=-(z+f)[:,None]*np.cross(p,u)-grad;w-=np.sum(w*p,axis=1)[:,None]*p
  return d,w
class CurlNullPressureOnly(CurlNull):
 """Negative control intentionally omits mass adjoint; never adoption."""
 def rhs(self,h,u,bottom,control=None):
  d,w=super().rhs(h,u,bottom,control);fh=self.F@h;normal=np.sum((self.F@u)*self.n,axis=1);d=-(self.B@(fh*self.L*normal))/self.A
  return d,w
class CurlNullConservative(CurlNull):
 """Depth-independent pressure gradient, conservative mean mass momentum and exact adjoint.
 Pressure gradient of Bernoulli is independent of h; h resides in continuity flux."""
 def pressure(self,h,bern):
  g=-(self.F.T@((self.L*(bern[self.a]-bern[self.b]))[:,None]*self.n))/self.A[:,None]
  g-=np.sum(g*self.p,axis=1)[:,None]*self.p
  return self.project(g)
 def rhs(self,h,u,bottom,control=None):
  p=self.p;v=self.project(h[:,None]*u);normal=np.sum((self.F@v)*self.n,axis=1);d=-(self.B@(self.L*normal))/self.A
  bern=base.g*(h+bottom)+.5*np.sum(u*u,axis=1);grad=self.pressure(h,bern)
  z=self.vert(u) if control!='no_relative_vorticity' else 0.;f=self.f if control!='no_coriolis' else 0.
  w=-(z+f)[:,None]*np.cross(p,u)-grad;w-=np.sum(w*p,axis=1)[:,None]*p
  return d,w
class ConservativeNoProjection(CurlNullConservative):
 """Control: same centered mass momentum, no null projection."""
 def project(self,u):return u
class CurlCompatible(LocalCirculation):
 """Alternative discrete complex: retain conservative centered pressure/mass pair,
 and construct curl on the area-orthogonal complement of its pressure gradient range.
 Then C'G=0 by construction without distorting continuity with the null projector.
 """
 def __init__(self,m,omega):
  super().__init__(m,omega);p=self.p;N=len(p);ref=np.where(abs(p[:,2,None])<.8,[0.,0.,1.],[1.,0.,0.]);a=np.cross(ref,p);a/=np.linalg.norm(a,axis=1)[:,None];b=np.cross(p,a);self.ta=a;self.tb=b;self.w=self.A/np.mean(self.A)
  # dimensionless gradient, actual pressure gradient normalized by R only.
  T=self.B.T.tocsr();L=self.L*self.R
  G=[-diags(1/self.A)@self.F.T@diags(L*self.n[:,k])@T for k in range(3)]
  Ga=sum(diags(a[:,k])@G[k] for k in range(3));Gb=sum(diags(b[:,k])@G[k] for k in range(3));self.Gd=vstack([Ga,Gb],format='csr')
  self.Gdr=self.Gd[:,:-1].tocsr();self.w2=np.tile(self.w,2);self.Gdt=self.Gdr.T.tocsr()
  gram=(self.Gdt@diags(self.w2)@self.Gdr).tocsc();self.factor=splu(gram,permc_spec='MMD_AT_PLUS_A')
  self.proj_max_residual=0.;self.proj_max_change=0.;self.proj_calls=0
  self.null_diag=dict(cells=N,gradient_nnz=self.Gd.nnz,gram_nnz=gram.nnz,lu_nnz=self.factor.L.nnz+self.factor.U.nnz,diagonal_pivot_min=float(np.min(abs(self.factor.U.diagonal()))),diagonal_pivot_max=float(np.max(abs(self.factor.U.diagonal()))),zero_gradient_constant_max=float(np.max(abs(self.Gd@np.ones(N)))))
 def project(self,u):
  x=np.r_[np.sum(u*self.ta,axis=1),np.sum(u*self.tb,axis=1)];rhs=self.Gdt@(self.w2*x);y=self.factor.solve(rhs);corr=self.Gdr@y;z=x-corr
  err=np.linalg.norm(self.Gdt@(self.w2*z))/max(np.linalg.norm(rhs),1e-30);change=np.linalg.norm(corr)/max(np.linalg.norm(x),1e-30)
  self.proj_max_residual=max(self.proj_max_residual,float(err));self.proj_max_change=max(self.proj_max_change,float(change));self.proj_calls+=1
  return z[:len(self.p),None]*self.ta+z[len(self.p):,None]*self.tb
 def raw_vert(self,u):return super().vector_vert(u)
 def vector_vert(self,u):return self.raw_vert(self.project(u))
 def vert(self,u):return self.vector_vert(u)
 # No projection of mass flux or gradient; conservative flux of mean momentum.
 def rhs(self,h,u,bottom,control=None):
  p=self.p;normal=np.sum((self.F@(h[:,None]*u))*self.n,axis=1);d=-(self.B@(self.L*normal))/self.A
  bern=base.g*(h+bottom)+.5*np.sum(u*u,axis=1);g=-(self.F.T@((self.L*(bern[self.a]-bern[self.b]))[:,None]*self.n))/self.A[:,None];g-=np.sum(g*p,axis=1)[:,None]*p
  z=self.vert(u) if control!='no_relative_vorticity' else 0.;f=self.f if control!='no_coriolis' else 0.
  w=-(z+f)[:,None]*np.cross(p,u)-g;w-=np.sum(w*p,axis=1)[:,None]*p
  return d,w
