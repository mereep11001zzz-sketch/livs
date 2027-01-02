"""Geometry-only sparse ordering and exact projection cache.
No modification to R16G compatible gradient/curl/mass operator or physical gates.
"""
import numpy as np,time
from scipy.sparse import diags,vstack
from scipy.sparse.csgraph import reverse_cuthill_mckee
from scipy.sparse.linalg import splu
from local_circulation import LocalCirculation
from curl_null import CurlCompatible

def nested_dissection(A,p,leaf=64):
 """Deterministic coordinate partition; both endpoints of graph crossing a cut are separators.
 Recursively eliminate interiors before separators; leaf ordering uses symmetric RCM.
 """
 def rec(ids):
  if len(ids)<=leaf:
   return ids[reverse_cuthill_mckee(A[ids][:,ids],symmetric_mode=True)]
  q=p[ids];q0=q-q.mean(axis=0);_,_,vt=np.linalg.svd(q0,full_matrices=False);s=q0@vt[0];side=s<=np.median(s)
  if not side.any() or side.all():return ids
  local=A[ids][:,ids].tocoo();cut=side[local.row]!=side[local.col];sep=np.zeros(len(ids),bool);sep[local.row[cut]]=True;sep[local.col[cut]]=True
  L=ids[side&~sep];R=ids[~side&~sep];S=ids[sep]
  if len(L)==0 or len(R)==0:return ids[reverse_cuthill_mckee(A[ids][:,ids],symmetric_mode=True)]
  S=S[reverse_cuthill_mckee(A[S][:,S],symmetric_mode=True)]
  return np.r_[rec(L),rec(R),S]
 return rec(np.arange(A.shape[0]))
class FastCurlCompatible(CurlCompatible):
 ordering='ND';cache_enabled=True
 def __init__(self,m,omega):
  LocalCirculation.__init__(self,m,omega);p=self.p;N=len(p);ref=np.where(abs(p[:,2,None])<.8,[0.,0.,1.],[1.,0.,0.]);a=np.cross(ref,p);a/=np.linalg.norm(a,axis=1)[:,None];b=np.cross(p,a);self.ta=a;self.tb=b;self.w=self.A/np.mean(self.A)
  T=self.B.T.tocsr();L=self.L*self.R;G=[-diags(1/self.A)@self.F.T@diags(L*self.n[:,k])@T for k in range(3)]
  Ga=sum(diags(a[:,k])@G[k] for k in range(3));Gb=sum(diags(b[:,k])@G[k] for k in range(3));self.Gd=vstack([Ga,Gb],format='csr');self.Gdr=self.Gd[:,:-1].tocsr();self.w2=np.tile(self.w,2);self.Gdt=self.Gdr.T.tocsr()
  gram=(self.Gdt@diags(self.w2)@self.Gdr).tocsc()
  self.perm=np.arange(N-1)
  if self.ordering=='ND':self.perm=nested_dissection(gram,p[:-1])
  elif self.ordering=='RCM':self.perm=reverse_cuthill_mckee(gram,symmetric_mode=True)
  assert len(np.unique(self.perm))==N-1
  Gp=gram[self.perm][:,self.perm].tocsc()
  self.factor=splu(Gp,permc_spec='NATURAL' if self.ordering in ('ND','RCM') else self.ordering,diag_pivot_thresh=0.,options={'SymmetricMode':True})
  self.proj_max_residual=0.;self.proj_max_change=0.;self.proj_calls=0;self.cache_hits=0;self.solve_calls=0;self._last_u=None;self._last_proj=None;self.solve_cpu=0.
  self.null_diag=dict(ordering=self.ordering,cells=N,gradient_nnz=self.Gd.nnz,gram_nnz=gram.nnz,lu_nnz=self.factor.L.nnz+self.factor.U.nnz,diagonal_pivot_min=float(np.min(abs(self.factor.U.diagonal()))),diagonal_pivot_max=float(np.max(abs(self.factor.U.diagonal()))),zero_gradient_constant_max=float(np.max(abs(self.Gd@np.ones(N)))))
 def solve(self,rhs):
  y=np.empty_like(rhs);y[self.perm]=self.factor.solve(rhs[self.perm]);return y
 def project(self,u):
  self.proj_calls+=1
  if self.cache_enabled and self._last_u is not None and np.array_equal(u,self._last_u):
   self.cache_hits+=1;return self._last_proj.copy()
  x=np.r_[np.sum(u*self.ta,axis=1),np.sum(u*self.tb,axis=1)];rhs=self.Gdt@(self.w2*x);t=time.process_time();y=self.solve(rhs);self.solve_cpu+=time.process_time()-t;self.solve_calls+=1;corr=self.Gdr@y;z=x-corr
  err=np.linalg.norm(self.Gdt@(self.w2*z))/max(np.linalg.norm(rhs),1e-30);change=np.linalg.norm(corr)/max(np.linalg.norm(x),1e-30)
  self.proj_max_residual=max(self.proj_max_residual,float(err));self.proj_max_change=max(self.proj_max_change,float(change))
  out=z[:len(self.p),None]*self.ta+z[len(self.p):,None]*self.tb
  if self.cache_enabled:self._last_u=u.copy();self._last_proj=out.copy()
  return out
class FastMMD(FastCurlCompatible):ordering='MMD_AT_PLUS_A'
class FastCOL(FastCurlCompatible):ordering='COLAMD'
class RankStable(FastCurlCompatible):
 """For small systems only, direct weighted-gradient SVD avoids squared conditioning.
 Uses machine-rank tolerance only; no data/reference tuning. Large systems follow ND."""
 def __init__(self,m,omega):
  super().__init__(m,omega);self.direct_basis=None
  if len(self.p)<=162:
   z=self.Gdr.toarray()*np.sqrt(self.w2)[:,None];U,s,V=np.linalg.svd(z,full_matrices=False);tol=np.finfo(float).eps*max(z.shape)*s[0];r=int((s>tol).sum());self.direct_basis=U[:,:r];self.null_diag.update(method='direct weighted gradient SVD',rank=r,svd_tolerance=float(tol),condition=float(s[0]/s[r-1]),smallest_sv=float(s[-1]))
 def project(self,u):
  if self.direct_basis is None:return super().project(u)
  self.proj_calls+=1
  if self.cache_enabled and self._last_u is not None and np.array_equal(u,self._last_u):
   self.cache_hits+=1;return self._last_proj.copy()
  x=np.r_[np.sum(u*self.ta,axis=1),np.sum(u*self.tb,axis=1)];w=np.sqrt(self.w2);rhs=self.Gdt@(self.w2*x);t=time.process_time();Y=self.direct_basis;corr=(Y@(Y.T@(w*x)))/w;z=x-corr;self.solve_cpu+=time.process_time()-t;self.solve_calls+=1
  err=np.linalg.norm(self.Gdt@(self.w2*z))/max(np.linalg.norm(rhs),1e-30);change=np.linalg.norm(corr)/max(np.linalg.norm(x),1e-30);self.proj_max_residual=max(self.proj_max_residual,float(err));self.proj_max_change=max(self.proj_max_change,float(change))
  out=z[:len(self.p),None]*self.ta+z[len(self.p):,None]*self.tb;self._last_u=u.copy();self._last_proj=out.copy();return out
