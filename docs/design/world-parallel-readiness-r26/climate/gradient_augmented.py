"""R24 augment discrete gradient-null projector with analytic poloidal means.
Geometric degree-1/2 basis from exact/independent cell moments only, not heldout.
No change to pressure/mass pair. Preserve Euclidean area-self-adjoint projector:
P_new=P-Q Q^T_W with Q weighted orthonormal span(P grad phi).
Warning: added null directions can remove physical rotational components.
"""
import numpy as np
from precondition_pv import ThreeDirection
class GradientModes(ThreeDirection):
 mode_degree=1
 def __init__(self,m,omega):
  self.grad_basis=None
  super().__init__(m,omega)
  p=self.p;A=self.A;M1,M2,M3=self.cell_moments
  axes=np.eye(3);fields=[a-M2@a for a in axes]
  if self.mode_degree>=2:
   mats=[]
   for i,j in [(0,1),(0,2),(1,2)]:
    Q=np.zeros((3,3));Q[i,j]=Q[j,i]=1;mats.append(Q)
   mats.extend([np.diag([1.,-1.,0.]),np.diag([.5,.5,-1.])])
   for Q in mats:
    # gradient of phi=.5 p^T Q p, average of Qp-p(p^T Qp)
    fields.append(M1@Q.T-np.einsum('nijk,jk->ni',M3,Q))
  v=[];rel=[]
  for x in fields:
   x=x-np.sum(x*p,axis=1)[:,None]*p
   z=super().project(x)
   rel.append(float(np.sqrt(np.sum(A[:,None]*z*z)/np.sum(A[:,None]*x*x))))
   v.append((z*np.sqrt(A)[:,None]).ravel())
  U,s,V=np.linalg.svd(np.stack(v,axis=1),full_matrices=False)
  # rank tolerance based on numerical linear dependence, not benchmark.
  keep=s>np.finfo(float).eps*max(U.shape)*s[0]
  self.grad_basis=U[:,keep]
  self.null_diag.update(analytic_gradient_degree=self.mode_degree,analytic_gradient_modes=len(fields),analytic_gradient_rank=int(keep.sum()),analytic_gradient_singular_values=s.tolist(),analytic_gradient_old_residual=rel)
  self.proj_calls=0;self.cache_hits=0;self.solve_calls=0;self.solve_cpu=0.;self.proj_max_residual=0.;self.proj_max_change=0.;self._last_u=None;self._last_proj=None
 def project(self,u):
  v=super().project(u)
  if self.grad_basis is None:return v
  w=(v*np.sqrt(self.A)[:,None]).ravel();z=w-self.grad_basis@(self.grad_basis.T@w)
  return z.reshape(-1,3)/np.sqrt(self.A)[:,None]
class GradientModes2(GradientModes):
 mode_degree=2
