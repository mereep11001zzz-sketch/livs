"""R25: augment H projected analytic gradients, then calibrate local oriented
circulation against analytic toroidal moments, not held-out spectral states.
Minimal coefficient change on original stencil. Preserve C' pressure null
because new circulation still acts on exactly same orthogonal projector.
"""
import numpy as np
from scipy.sparse import coo_matrix
from gradient_augmented import GradientModes2
from independent_cell_mean import average_field_independent
class RotationalModes(GradientModes2):
 toroidal_degree=2
 def __init__(self,m,omega):
  super().__init__(m,omega);self.baseline_VC=self.VC;self.baseline_gram=self.curl_gram;M1,M2,M3=self.cell_moments;p=self.p
  axes=np.eye(3);mats=[]
  for i,j in [(0,1),(0,2),(1,2)]:
   Q=np.zeros((3,3));Q[i,j]=Q[j,i]=1;mats.append(Q)
  mats.extend([np.diag([1.,-1.,0.]),np.diag([.5,.5,-1.])])
  fields=[np.cross(M1,a) for a in axes]
  funcs=[lambda q,a=a:np.cross(q,a) for a in axes]
  for Q in mats:
   V=M2@Q.T;fields.append(np.stack([V[:,1,2]-V[:,2,1],V[:,2,0]-V[:,0,2],V[:,0,1]-V[:,1,0]],axis=1));funcs.append(lambda q,Q=Q:np.cross(q,q@Q.T))
  if self.toroidal_degree>=3:
   # Seven real solid harmonic cubic basis polynomials. Homogeneous harmonic
   # gradients, derived analytically; no references. Independent Gauss-Duffy
   # integrates the cubic toroidal means, not fit to the validation grid.
   def grad(q,i):
    x,y,z=q.T
    if i==0:return np.stack([-3*x*z,-3*y*z,3*z*z-1.5*(x*x+y*y)],axis=1)
    if i==1:return np.stack([4*z*z-3*x*x-y*y,-2*x*y,8*x*z],axis=1)
    if i==2:return np.stack([-2*x*y,4*z*z-x*x-3*y*y,8*y*z],axis=1)
    if i==3:return np.stack([2*x*z,-2*y*z,x*x-y*y],axis=1)
    if i==4:return np.stack([y*z,x*z,x*y],axis=1)
    if i==5:return np.stack([3*(x*x-y*y),-6*x*y,np.zeros_like(x)],axis=1)
    return np.stack([6*x*y,3*(x*x-y*y),np.zeros_like(x)],axis=1)
   for i in range(7):
    f=lambda q,i=i:np.cross(q,grad(q,i))
    _,u,_,_,_=average_field_independent(self,lambda q,f=f:np.c_[np.ones(len(q)),f(q)],order=8)
    fields.append(u);funcs.append(f)
  S=[]
  for v in fields:
   v=v-np.sum(v*p,axis=1)[:,None]*p;S.append(self.project(v))
  S=np.stack(S,axis=-1);nodes,w=np.polynomial.legendre.leggauss(12);rows=[];cols=[];data=[[],[],[]];maxcond=0.;maxres=0.;maxchange=0.;minrank=len(fields)
  C=self.VC
  for e in range(len(self.a)):
   ix=C[0].indices[C[0].indptr[e]:C[0].indptr[e+1]]
   old=np.stack([x.data[x.indptr[e]:x.indptr[e+1]] for x in C],axis=1).ravel()/self.L[e]
   A=S[ix].reshape(-1,len(fields));scale=np.maximum(np.linalg.norm(A,axis=0),1e-30);AA=A/scale
   ang=m['theta'][e]*.5*nodes;qp=np.cos(ang)[:,None]*self.mid[e]+np.sin(ang)[:,None]*self.t[e];tan=-np.sin(ang)[:,None]*self.mid[e]+np.cos(ang)[:,None]*self.t[e]
   target=np.array([.5*np.sum(w*np.sum(f(qp)*tan,axis=1)) for f in funcs])/scale
   U,s,V=np.linalg.svd(AA,full_matrices=False);keep=s>np.finfo(float).eps*max(AA.shape)*s[0];rank=int(keep.sum());minrank=min(minrank,rank)
   delta=(target-old@AA)@((V.T[:,keep]/s[keep])@U[:,keep].T);new=old+delta
   maxcond=max(maxcond,float(s[0]/s[-1]));maxres=max(maxres,float(np.max(abs(new@AA-target))));maxchange=max(maxchange,float(np.max(abs(delta))))
   new=new.reshape(-1,3)*self.L[e];rows += [e]*len(ix);cols+=ix.tolist()
   for k in range(3):data[k]+=new[:,k].tolist()
  self.VC=[coo_matrix((v,(rows,cols)),shape=C[0].shape).tocsr() for v in data]
  self.vector_diag.update(toroidal_degree=self.toroidal_degree,toroidal_modes=len(fields),toroidal_min_rank=minrank,toroidal_condition=maxcond,toroidal_residual=maxres,toroidal_max_weight_change=maxchange)
  # R22 diagonal raw curl metric must follow the reconstructed operator.
  cols=[(self.B@v).multiply(1/np.sqrt(self.A)[:,None]).tocsr() for v in self.VC]
  self.curl_gram=np.stack([np.asarray(x.multiply(y).sum(axis=0)).ravel() for x in cols for y in cols],axis=1).reshape(-1,3,3)
  self.proj_calls=0;self.cache_hits=0;self.solve_calls=0;self.solve_cpu=0.;self.proj_max_residual=0.;self.proj_max_change=0.;self._last_u=None;self._last_proj=None
class RotationalModes3(RotationalModes):
 toroidal_degree=3
