"""Independent geometrically conservative edge-circulation quadrature.
Use degree-2 spherical polynomial reproduction on a union of endpoint 2-ring neighbours.
No physical data or reference solution enters the interpolation. Pressure/mass F unchanged.
"""
import numpy as np
from scipy.sparse import coo_matrix
from compatible_schur_exact import CompatibleSchurExact,AverageSchurExact
class EdgeSchurExact(CompatibleSchurExact):
 def __init__(self,m,omega):
  super().__init__(m,omega);N=len(self.p);E=len(self.a);near=[set() for _ in range(N)]
  for i,j in zip(self.a,self.b):near[i].add(int(j));near[j].add(int(i))
  ring=[({i}|near[i]|set().union(*(near[j] for j in near[i]))) for i in range(N)]
  nodes,gw=np.polynomial.legendre.leggauss(3);rows=[];cols=[];data=[[],[],[]];maxcond=0.;maxw=0.;maxres=0.
  for e,(i,j) in enumerate(zip(self.a,self.b)):
   ids=sorted(ring[i]|ring[j]);p=self.p[ids];mid=self.mid[e];n=self.n[e];t=self.t[e];sc=np.max(np.linalg.norm(p-mid,axis=1));
   def basis(q):
    x=(q@n)/sc;y=(q@t)/sc;z=(q@mid-1)/(sc*sc)
    return np.stack([np.ones(len(q)),x,y,z,x*y,x*x-y*y,x*z,y*z,z*z],axis=1)
   if self.use_average:
    m1=self.cell_moments[0][ids];m2=self.cell_moments[1][ids];dot=lambda a,b:np.einsum('i,nij,j->n',a,m2,b);x=m1@n/sc;y=m1@t/sc;z=(m1@mid-1)/sc**2
    A=np.stack([np.ones(len(ids)),x,y,z,dot(n,t)/sc**2,(dot(n,n)-dot(t,t))/sc**2,(dot(n,mid)-m1@n)/sc**3,(dot(t,mid)-m1@t)/sc**3,(dot(mid,mid)-2*(m1@mid)+1)/sc**4],axis=1)
   else:A=basis(p)
   ang=m['theta'][e]*.5*nodes;qp=np.cos(ang)[:,None]*mid+np.sin(ang)[:,None]*t;tan=-np.sin(ang)[:,None]*mid+np.cos(ang)[:,None]*t
   # Fit exact polynomial reproduction on the geometry, then integrate trace around actual arc.
   weights=basis(qp)@np.linalg.pinv(A,rcond=1e-12);maxres=max(maxres,float(np.max(abs(weights@A-basis(qp)))));maxcond=max(maxcond,float(np.linalg.cond(A)));maxw=max(maxw,float(np.max(abs(weights))))
   w=(gw[:,None]*tan).T@weights*self.L[e]*.5
   rows += [e]*len(ids);cols+=ids
   for k in range(3):data[k]+=w[k].tolist()
  self.C=[coo_matrix((v,(rows,cols)),shape=(E,N)).tocsr() for v in data]
  self.curl_geometry_diag=dict(max_condition=maxcond,max_abs_interpolation_weight=maxw,max_polynomial_reproduction_residual=maxres,operator_nnz=sum(C.nnz for C in self.C))
 def vert(self,u):return (self.B@sum(C@u[:,k] for k,C in enumerate(self.C)))/self.A
 def frozen_vert(self,u):return (self.B@(self.L*np.sum((self.F@u)*self.t,axis=1)))/self.A

class EdgeAverageSchurExact(EdgeSchurExact):
 use_average=True
 def __init__(self,m,omega):
  super().__init__(m,omega)
  import base_r04 as b
  self.f=2*omega*(self.cell_moments[0]@b.axis)
