"""R25P: rank-preserving replacement of geometric mean-gradient modes.
Construct linear output map L=I+E U^T in area-weighted Cartesian space,
Gnew=L G, negative divergence adjoint via L^T on mass momentum.
Projector complement: Pnew=Pold+UU^T−QQ^T. Q spans new gradient modes
after orthogonally removing the unchanged gradient range.
No reference solution, no gate tuning.
"""
import numpy as np
from precondition_pv import ThreeDirection
class GradientReplacement(ThreeDirection):
 def __init__(self,m,omega):
  self.replace_U=None;self.baseline_H=False;super().__init__(m,omega)
  p=self.p;A=self.A;M1,M2,M3=self.cell_moments;N=len(A);axes=np.eye(3)
  fields=[a-M2@a for a in axes];phi=[M1@a for a in axes];mats=[]
  for i,j in [(0,1),(0,2),(1,2)]:
   Q=np.zeros((3,3));Q[i,j]=Q[j,i]=1;mats.append(Q)
  mats.extend([np.diag([1.,-1.,0.]),np.diag([.5,.5,-1.])])
  for Q in mats:
   fields.append(M1@Q.T-np.einsum('nijk,jk->ni',M3,Q));phi.append(.5*np.einsum('nij,ij->n',M2,Q))
  old=[];new=[]
  for h,v in zip(phi,fields):
   g=self.Gd@h;u=g[:N,None]*self.ta+g[N:,None]*self.tb;v-=np.sum(v*p,axis=1)[:,None]*p
   old.append((u*np.sqrt(A)[:,None]).ravel());new.append((v*np.sqrt(A)[:,None]).ravel())
  B=np.stack(old,axis=1);C=np.stack(new,axis=1);U,s,V=np.linalg.svd(B,full_matrices=False);keep=s>np.finfo(float).eps*max(B.shape)*s[0]
  U=U[:,keep];E=(C-B)@(V.T[:,keep]/s[keep])
  z=[];old_res=[]
  for v in C.T:
   u=v.reshape(N,3)/np.sqrt(A)[:,None];pp=(super().project(u)*np.sqrt(A)[:,None]).ravel();z.append(pp+U@(U.T@v));old_res.append(pp)
  Q,t,_=np.linalg.svd(np.stack(z,axis=1),full_matrices=False);Q=Q[:,t>np.finfo(float).eps*max(np.stack(z,axis=1).shape)*t[0]]
  H,hs,_=np.linalg.svd(np.stack(old_res,axis=1),full_matrices=False);self.baseline_basis=H[:,hs>np.finfo(float).eps*max(H.shape)*hs[0]];self.replace_U=U;self.replace_E=E;self.replace_Q=Q
  mapped=B+E@(U.T@B)
  self.null_diag.update(replacement_rank=int(U.shape[1]),new_mode_rank=int(Q.shape[1]),mode_mapping_relative=float(np.linalg.norm(mapped-C)/np.linalg.norm(C)),gradient_mode_relative_change=float(np.linalg.norm(C-B)/np.linalg.norm(B)))
  self.proj_calls=0;self.cache_hits=0;self.solve_calls=0;self.solve_cpu=0.;self.proj_max_residual=0.;self.proj_max_change=0.;self._last_u=None;self._last_proj=None
 def pressure_map(self,g):
  if self.baseline_H:return g
  w=(g*np.sqrt(self.A)[:,None]).ravel();return (w+self.replace_E@(self.replace_U.T@w)).reshape(-1,3)/np.sqrt(self.A)[:,None]
 def mass_momentum(self,m):
  if self.baseline_H:return m
  w=(m*np.sqrt(self.A)[:,None]).ravel();return (w+self.replace_U@(self.replace_E.T@w)).reshape(-1,3)/np.sqrt(self.A)[:,None]
 def project(self,u):
  v=super().project(u)
  if self.replace_U is None:return v
  if self.baseline_H:
   w=(v*np.sqrt(self.A)[:,None]).ravel();return (w-self.baseline_basis@(self.baseline_basis.T@w)).reshape(-1,3)/np.sqrt(self.A)[:,None]
  w=(u*np.sqrt(self.A)[:,None]).ravel();z=(v*np.sqrt(self.A)[:,None]).ravel()+self.replace_U@(self.replace_U.T@w)-self.replace_Q@(self.replace_Q.T@w)
  return z.reshape(-1,3)/np.sqrt(self.A)[:,None]
 def conservative_flux(self,h,u):
  return self.L*np.sum((self.F@self.mass_momentum(h[:,None]*u))*self.n,axis=1)
