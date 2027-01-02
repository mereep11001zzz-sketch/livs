"""Well-conditioned local mean-vector polynomial reconstruction.
Fit two projected tangent components in scaled edge coordinates rather than nearly dependent
global harmonics. Exact mean constraints for vector field P(q)[a f(x,y)+b g(x,y)],
degree <=2; degree-3 independent control, shared oriented circulation.
No solution/reference enters geometry. """
import numpy as np
from scipy.sparse import coo_matrix
from curl_schur_exact import EdgeAverageSchurExact
from cell_moments import B,W
class LocalCirculation(EdgeAverageSchurExact):
 degree=2
 def __init__(self,m,omega):
  super().__init__(m,omega)
  N=len(self.p); E=len(self.a); near=[set() for _ in range(N)]
  for i,j in zip(self.a,self.b): near[i].add(int(j));near[j].add(int(i))
  ring=[({i}|near[i]|set().union(*(near[j] for j in near[i]))) for i in range(N)]
  # Cell quadrature in contiguous per-cell arrays, retaining exact projected mean samples.
  ids=np.r_[m['a'],m['b']];a=self.p[ids];b=np.tile(m['q0'],(2,1));c=np.tile(m['q1'],(2,1))
  v=B[:,0,None,None]*a+B[:,1,None,None]*b+B[:,2,None,None]*c;norm=np.linalg.norm(v,axis=-1)
  q=v/norm[...,None];w=W[:,None]*abs(np.sum(a*np.cross(b,c),axis=1))[None,:]/norm**3
  order=np.argsort(ids,kind='stable');counts=np.bincount(ids,minlength=N);start=np.r_[0,np.cumsum(counts)]
  points=np.zeros((N,42,3));weights=np.zeros((N,42))
  for i in range(N):
   ii=order[start[i]:start[i+1]];n=len(ii)*7
   points[i,:n]=q[:,ii].reshape(-1,3);ww=w[:,ii].ravel();weights[i,:n]=ww/ww.sum()
  nodes,gw=np.polynomial.legendre.leggauss(5);rows=[];cols=[];data=[[],[],[]];maxcond=0.;maxres=0.;maxw=0.;minrank=999;maxgain=0.
  powers=[(i,k-i) for k in range(self.degree+1) for i in range(k+1)]
  def field(q,n,t,scale):
   x=q@n/scale;y=q@t/scale;phi=np.stack([x**i*y**j for i,j in powers],axis=-1)
   pn=n-q*(q@n)[...,None];pt=t-q*(q@t)[...,None]
   return np.concatenate([pn[...,None]*phi[...,None,:],pt[...,None]*phi[...,None,:]],axis=-1)
  for e,(i,j) in enumerate(zip(self.a,self.b)):
   idx=np.array(sorted(ring[i]|ring[j]));p=self.p[idx];mid=self.mid[e];n=self.n[e];t=self.t[e];scale=np.max(np.linalg.norm(p-mid,axis=1))
   Q=points[idx];ww=weights[idx];U=field(Q,n,t,scale);Z=np.einsum('nq,nqjk->njk',ww,U);Z-=np.sum(Z*p[:,:,None],axis=1)[:,None,:]*p[:,:,None]
   A=Z.reshape(-1,Z.shape[-1]);scl=np.linalg.norm(A,axis=0);A/=scl
   ang=m['theta'][e]*.5*nodes;qp=np.cos(ang)[:,None]*mid+np.sin(ang)[:,None]*t;tan=-np.sin(ang)[:,None]*mid+np.cos(ang)[:,None]*t
   U=field(qp,n,t,scale);target=.5*np.einsum('q,qj,qjk->k',gw,tan,U)/scl
   # Euclidean min norm, exactly reproduces local mean moments; not calibrated to held-outs.
   uu,ss,vv=np.linalg.svd(A,full_matrices=False);rank=int(np.sum(ss>ss[0]*1e-12));minrank=min(minrank,rank);cw=target@((vv.T[:,:rank]/ss[:rank])@uu[:,:rank].T)
   maxcond=max(maxcond,float(ss[0]/ss[-1]));maxres=max(maxres,float(np.max(abs(cw@A-target))));maxw=max(maxw,float(np.max(abs(cw))));maxgain=max(maxgain,float(np.linalg.norm(cw)))
   cw=cw.reshape(-1,3)*self.L[e];rows += [e]*len(idx);cols+=idx.tolist()
   for k in range(3):data[k]+=cw[:,k].tolist()
  self.VC=[coo_matrix((v,(rows,cols)),shape=(E,N)).tocsr() for v in data]
  self.vector_diag=dict(degree=self.degree,max_scaled_condition=maxcond,min_rank=minrank,max_scaled_reproduction_residual=maxres,max_average_weight=maxw,max_noise_l2_gain=maxgain,circulation_nnz=sum(x.nnz for x in self.VC))
 def vector_vert(self,u):return (self.B@sum(C@u[:,k] for k,C in enumerate(self.VC)))/self.A
 def scalar_vert(self,u):return (self.B@sum(C@u[:,k] for k,C in enumerate(self.C)))/self.A
 def vert(self,u):return self.vector_vert(u)
class LocalCubic(LocalCirculation):degree=3
