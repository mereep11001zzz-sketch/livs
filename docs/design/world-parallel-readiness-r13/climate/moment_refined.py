"""Geometry-only stencil correction: match row constants and adjoint tangent moments.
No exact case-dependent fitting; residuals explicitly measured. Retains adjoint mass-pressure pair.
"""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import lsmr
from local_adjoint import Adj
class MomentRefined(Adj):
 fraction=.5
 constraint='tangent'
 def __init__(self,m,omega):
  super().__init__(m,omega)
  F=self.F.tocoo(); e,i,w=F.row,F.col,F.data;E,N=F.shape;K=len(w);R=self.R
  p=self.p;n=self.n;A=self.A;L=self.L
  ref=np.where(abs(p[:,2,None])<.8,np.array([0.,0.,1.]),np.array([1.,0.,0.]));a=np.cross(ref,p);a/=np.linalg.norm(a,axis=1)[:,None];b=np.cross(p,a)
  # Preserve constant and centered tangent first moments (existing interpolation). Exact spherical gradient condition for tangent output.
  me=self.mid[e];ea=np.cross(np.where(abs(me[:,2,None])<.8,[0.,0.,1.],[1.,0.,0.]),me);ea/=np.linalg.norm(ea,axis=1)[:,None];eb=np.cross(me,ea)
  dx=p[i]-me;scale=np.sqrt(np.mean(A))/R; x=np.sum(dx*ea,axis=1)/scale;y=np.sum(dx*eb,axis=1)/scale
  fac=L[e]*np.linalg.norm(p[self.b[e]]-p[self.a[e]],axis=1)*R/A[i]
  na=np.sum(n[e]*a[i],axis=1);nb=np.sum(n[e]*b[i],axis=1);np_=np.sum(n[e]*p[i],axis=1)
  coeff=[np.ones(K),x,y,fac*na*na,fac*nb*nb,fac*na*nb,fac*na*np_,fac*nb*np_]
  rr=[e,E+e,2*E+e,3*E+i,3*E+N+i,3*E+2*N+i,3*E+3*N+i,3*E+4*N+i]
  Q=coo_matrix((np.concatenate(coeff),(np.concatenate(rr),np.tile(np.arange(K),8))),shape=(3*E+5*N,K)).tocsr()
  rhs=np.zeros(Q.shape[0]);old=Q@w;rhs[:3*E]=old[:3*E];rhs[3*E:3*E+2*N]=1.
  result=lsmr(Q,rhs-old,atol=1e-8,btol=1e-8,maxiter=1200,damp=.01);nw=w+result[0]
  # Row constant exactness by a final normalization. Stencil is state-independent.
  FF=coo_matrix((nw,(e,i)),shape=(E,N)).tocsr();rs=np.asarray(FF.sum(axis=1)).ravel();self.F=FF.multiply(1/rs[:,None]).tocsr()
  self.diag=dict(old=float(np.linalg.norm(old-rhs)),new=float(np.linalg.norm(Q@(nw/rs[e])-rhs)),iterations=result[2],max_weight=float(np.max(abs(nw))),sum_error=float(np.max(abs(rs-1))))
