"""Geometry-only stencil correction: match row constants and adjoint tangent moments.
No exact case-dependent fitting; residuals explicitly measured. Retains adjoint mass-pressure pair.
"""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import cg,LinearOperator
from local_adjoint import Adj
class MomentQuadratic(Adj):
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
  # Centered tangential quadratic pressure gradients have exact value zero at cell i.
  pa=p[self.a[e]];pb=p[self.b[e]];ax=np.sum(pa*a[i],axis=1);ay=np.sum(pa*b[i],axis=1);bx=np.sum(pb*a[i],axis=1);by=np.sum(pb*b[i],axis=1)
  fscale=L[e]*R/A[i]/scale
  for j,q in enumerate([ax*ax-bx*bx,ax*ay-bx*by,ay*ay-by*by]):
   for k,nt in enumerate([na,nb]):
    coeff.append(-fscale*q*nt);rr.append(3*E+(5+2*j+k)*N+i)
  Q=coo_matrix((np.concatenate(coeff),(np.concatenate(rr),np.tile(np.arange(K),len(coeff)))),shape=(3*E+11*N,K)).tocsr()
  rhs=np.zeros(Q.shape[0]);old=Q@w;rhs[:3*E]=old[:3*E];rhs[3*E:3*E+2*N]=1.
  r=rhs-old;lam=.01**2;qt=Q.T.tocsr();D=np.asarray(Q.multiply(Q).sum(axis=1)).ravel()+lam
  op=LinearOperator((len(r),len(r)),matvec=lambda y:Q@(qt@y)+lam*y,dtype=np.float64)
  M=LinearOperator(op.shape,matvec=lambda y:y/D,dtype=np.float64);iters=[0]
  def callback(y):iters[0]+=1
  y,info=cg(op,r,rtol=1e-8,atol=0.,maxiter=2400,M=M,callback=callback);delta=qt@y;nw=w+delta
  dual_residual=float(np.linalg.norm(op@y-r)/np.linalg.norm(r));stationary=float(np.linalg.norm(qt@(Q@delta-r)+lam*delta)/np.linalg.norm(qt@r));objective=float(np.linalg.norm(Q@delta-r)**2+lam*np.linalg.norm(delta)**2)
  # Row constant exactness by a final normalization. Stencil is state-independent.
  FF=coo_matrix((nw,(e,i)),shape=(E,N)).tocsr();rs=np.asarray(FF.sum(axis=1)).ravel();self.F=FF.multiply(1/rs[:,None]).tocsr()
  self.diag=dict(old=float(np.linalg.norm(old-rhs)),new=float(np.linalg.norm(Q@(nw/rs[e])-rhs)),iterations=iters[0],solver_info=int(info),dual_relative_residual=dual_residual,stationary_relative=stationary,objective=objective,max_weight=float(np.max(abs(nw))),sum_error=float(np.max(abs(rs-1))))
