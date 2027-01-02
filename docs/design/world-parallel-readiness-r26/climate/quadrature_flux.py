"""Face quadrature of separately reconstructed scalar absolute vorticity and
normal projected mean velocity. Local polynomial basis, geometry-only."""
import numpy as np
from scipy.sparse import coo_matrix
from cell_moments import B,W
from product_transport import ReducedPV
class QuadraturePV(ReducedPV):
 face_mode='quadrature'
 def __init__(self,m,omega):
  super().__init__(m,omega);N=len(self.p);E=len(self.a);near=[set() for _ in range(N)]
  for i,j in zip(self.a,self.b):near[i].add(int(j));near[j].add(int(i))
  ring=[({i}|near[i]|set().union(*(near[j] for j in near[i]))) for i in range(N)]
  ids=np.r_[m['a'],m['b']];a=self.p[ids];b=np.tile(m['q0'],(2,1));c=np.tile(m['q1'],(2,1));v=B[:,0,None,None]*a+B[:,1,None,None]*b+B[:,2,None,None]*c;norm=np.linalg.norm(v,axis=-1)
  q=v/norm[...,None];w=W[:,None]*abs(np.sum(a*np.cross(b,c),axis=1))[None,:]/norm**3;order=np.argsort(ids,kind='stable');counts=np.bincount(ids,minlength=N);start=np.r_[0,np.cumsum(counts)]
  pts=np.zeros((N,42,3));ww=np.zeros((N,42))
  for i in range(N):
   ii=order[start[i]:start[i+1]];n=len(ii)*7;pts[i,:n]=q[:,ii].reshape(-1,3);t=w[:,ii].ravel();ww[i,:n]=t/t.sum()
  nodes,gw=np.polynomial.legendre.leggauss(3);rows=[];cols=[];adata=[[],[],[]];vdata=[[[],[],[]] for _ in range(3)];maxcond=0.;maxres=0.
  def scal(q,n,t,s):
   x=q@n/s;y=q@t/s;return np.stack([np.ones_like(x),x,y,x*x,x*y,y*y],axis=-1)
  def vect(q,n,t,s):
   phi=scal(q,n,t,s);pn=n-q*(q@n)[...,None];pt=t-q*(q@t)[...,None];return np.concatenate([pn[...,None]*phi[...,None,:],pt[...,None]*phi[...,None,:]],axis=-1)
  def solve(A,target):
   scale=np.linalg.norm(A,axis=0);AA=A/scale;tt=target/scale
   U,s,V=np.linalg.svd(AA,full_matrices=False);inv=(V.T/s)@U.T;z=tt@inv
   return z,float(s[0]/s[-1]),float(np.max(abs(z@AA-tt)))
  for e,(i,j) in enumerate(zip(self.a,self.b)):
   idx=np.array(sorted(ring[i]|ring[j]));p=self.p[idx];mid=self.mid[e];n=self.n[e];t=self.t[e];s=np.max(np.linalg.norm(p-mid,axis=1));Q=pts[idx];w=ww[idx]
   ang=m['theta'][e]*.5*nodes;qp=np.cos(ang)[:,None]*mid+np.sin(ang)[:,None]*t
   A=np.einsum('nq,nqk->nk',w,scal(Q,n,t,s));as_,c1,r1=solve(A,scal(qp,n,t,s))
   U=np.einsum('nq,nqjk->njk',w,vect(Q,n,t,s));U-=np.sum(U*p[:,:,None],axis=1)[:,None,:]*p[:,:,None]
   vs_,c2,r2=solve(U.reshape(-1,12),np.einsum('j,qjk->qk',n,vect(qp,n,t,s)));vs_=vs_.reshape(3,-1,3);maxcond=max(maxcond,c1,c2);maxres=max(maxres,r1,r2)
   rows += [e]*len(idx);cols+=idx.tolist()
   for k in range(3):
    adata[k]+=as_[k].tolist()
    for j in range(3):vdata[k][j]+=vs_[k,:,j].tolist()
  self.PS=[coo_matrix((v,(rows,cols)),shape=(E,N)).tocsr() for v in adata]
  self.PV=[[coo_matrix((v,(rows,cols)),shape=(E,N)).tocsr() for v in vs] for vs in vdata];self.qweights=gw*.5
  self.null_diag.update(face_quad_condition=maxcond,face_quad_reproduction_residual=maxres,face_quad_nnz=sum(x.nnz for x in self.PS)+sum(x.nnz for z in self.PV for x in z))
 def target_flux(self,h,u,z,flux):
  q=(z+self.f)/h;dq=q[self.a]-q[self.b];baseflux=flux*.5*(q[self.a]+q[self.b]);absolute=z+self.f
  raw=self.L*sum(w*(S@absolute)*sum(V@u[:,k] for k,V in enumerate(Vs)) for w,S,Vs in zip(self.qweights,self.PS,self.PV))
  delta=raw-baseflux;den=float(np.dot(dq,dq))
  if den>1e-60:delta-=float(np.dot(dq,delta))/den*dq
  return baseflux+delta
