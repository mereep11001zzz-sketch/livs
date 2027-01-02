"""Calibrate circulation geometry to projected analytic toroidal basis fields.
No held-out/reference solution enters this construction. Preserve global oriented
edge circulation and discrete gradient-null; minimize change from cubic local VC.
"""
import numpy as np
from scipy.sparse import coo_matrix
from higher_curl import CubicQuadrature
class ProjectedToroidal(CubicQuadrature):
 def __init__(self,m,omega):
  super().__init__(m,omega);M1,M2,M3=self.cell_moments
  axes=np.eye(3);Q=[]
  for i,j in [(0,1),(0,2),(1,2)]:
   q=np.zeros((3,3));q[i,j]=q[j,i]=1;Q.append(q)
  Q.extend([np.diag([1.,-1.,0.]),np.diag([.5,.5,-1.])])
  fields=[];fun=[]
  for a in axes:
   fields.append(np.cross(M1,a));fun.append(lambda q,a=a:np.cross(q,a))
  for A in Q:
   V=M2@A.T;fields.append(np.stack([V[:,1,2]-V[:,2,1],V[:,2,0]-V[:,0,2],V[:,0,1]-V[:,1,0]],axis=1))
   fun.append(lambda q,A=A:np.cross(q,q@A.T))
  projected=[]
  for v in fields:
   v-=np.sum(v*self.p,axis=1)[:,None]*self.p;projected.append(self.project(v))
  S=np.stack(projected,axis=-1);nodes,w=np.polynomial.legendre.leggauss(8);rows=[];cols=[];data=[[],[],[]];maxcond=0.;maxres=0.;maxchange=0.;minrank=8
  C=self.VC
  for e in range(len(self.a)):
   ix=C[0].indices[C[0].indptr[e]:C[0].indptr[e+1]]
   # all component matrices share the same structural stencil
   base=np.stack([x.data[x.indptr[e]:x.indptr[e+1]] for x in C],axis=1)/self.L[e]
   A=S[ix].reshape(-1,8);scale=np.linalg.norm(A,axis=0);scale=np.maximum(scale,1e-30);AA=A/scale
   ang=m['theta'][e]*.5*nodes;qp=np.cos(ang)[:,None]*self.mid[e]+np.sin(ang)[:,None]*self.t[e];tan=-np.sin(ang)[:,None]*self.mid[e]+np.cos(ang)[:,None]*self.t[e]
   target=np.array([.5*np.sum(w*np.sum(f(qp)*tan,axis=1)) for f in fun])/scale
   old=base.ravel();uu,ss,vv=np.linalg.svd(AA,full_matrices=False);keep=ss>ss[0]*1e-12;rank=int(keep.sum());minrank=min(minrank,rank)
   delta=(target-old@AA)@((vv.T[:,keep]/ss[keep])@uu[:,keep].T);new=old+delta
   maxcond=max(maxcond,float(ss[0]/ss[-1]));maxres=max(maxres,float(np.max(abs(new@AA-target))));maxchange=max(maxchange,float(np.max(abs(delta))))
   new=new.reshape(-1,3)*self.L[e];rows += [e]*len(ix);cols+=ix.tolist()
   for k in range(3):data[k]+=new[:,k].tolist()
  self.VC=[coo_matrix((v,(rows,cols)),shape=C[0].shape).tocsr() for v in data]
  self.vector_diag.update(projected_toroidal_modes=8,projected_mode_min_rank=minrank,projected_mode_condition=maxcond,projected_mode_reproduction_residual=maxres,projected_mode_max_weight_change=maxchange)
  # Geometry-only setup projections excluded from physical run counters.
  self.proj_calls=0;self.cache_hits=0;self.solve_calls=0;self.solve_cpu=0.;self.proj_max_residual=0.;self.proj_max_change=0.;self._last_u=None;self._last_proj=None
