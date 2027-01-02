"""Mean-compatible vector edge interpolation of poloidal/toroidal sphere fields.
Reproduces projected mean velocity samples from exact M1/M2/M3, not scalar point samples.
Independent circulation and normal flux; transpose pressure work for normal-flux variant.
"""
import numpy as np
from scipy.sparse import coo_matrix
from curl_schur_exact import EdgeAverageSchurExact
import base_r04 as base
class VectorEdge(EdgeAverageSchurExact):
 vector_normal=False
 def __init__(self,m,omega):
  super().__init__(m,omega);N=len(self.p);E=len(self.a);near=[set() for _ in range(N)]
  for i,j in zip(self.a,self.b):near[i].add(int(j));near[j].add(int(i))
  ring=[({i}|near[i]|set().union(*(near[j] for j in near[i]))) for i in range(N)]
  nodes,gw=np.polynomial.legendre.leggauss(5);rows=[];cols=[];cdata=[[],[],[]];ndata=[[],[],[]];maxcond=0.;maxw=0.;maxres=0.;minrank=16
  M1,M2,M3=self.cell_moments
  def fields(u1,u2,u3,axes,p):
   out=[]
   for a in axes:
    out.extend([a-u2@a,np.cross(u1,a)])
   a,b,c=axes;outer=lambda x,y:np.outer(x,y)
   for Q in [outer(a,a)-outer(b,b),outer(a,b)+outer(b,a),outer(a,c)+outer(c,a),outer(b,c)+outer(c,b),outer(c,c)-.5*(outer(a,a)+outer(b,b))]:
    g=2*(u1@Q.T-np.einsum('nijk,jk->ni',u3,Q));Z=u2@Q.T;tor=2*np.stack([Z[:,1,2]-Z[:,2,1],Z[:,2,0]-Z[:,0,2],Z[:,0,1]-Z[:,1,0]],axis=1);out.extend([g,tor])
   z=np.stack(out,axis=-1);z-=np.sum(z*p[:,:,None],axis=1)[:,None,:]*p[:,:,None];return z
  for e,(i,j) in enumerate(zip(self.a,self.b)):
   ids=sorted(ring[i]|ring[j]);p=self.p[ids];mid=self.mid[e];n=self.n[e];t=self.t[e];axes=[n,t,mid]
   A=fields(M1[ids],M2[ids],M3[ids],axes,p).reshape(-1,16);scale=np.linalg.norm(A,axis=0);scale=np.maximum(scale,1e-30);A=A/scale
   ang=m['theta'][e]*.5*nodes;qp=np.cos(ang)[:,None]*mid+np.sin(ang)[:,None]*t;tan=-np.sin(ang)[:,None]*mid+np.cos(ang)[:,None]*t
   U=fields(qp,qp[:,:,None]*qp[:,None,:],np.einsum('ni,nj,nk->nijk',qp,qp,qp),axes,qp);ct=.5*np.einsum('q,qj,qjk->k',gw,tan,U)/scale;nt=.5*np.einsum('q,j,qjk->k',gw,n,U)/scale
   u,s,v=np.linalg.svd(A,full_matrices=False);keep=s>s[0]*1e-12;rank=int(keep.sum());minrank=min(minrank,rank);inv=(v.T[:,keep]/s[keep])@u[:,keep].T;cw=ct@inv;nw=nt@inv
   maxcond=max(maxcond,float(s[0]/max(s[-1],1e-30)));maxres=max(maxres,float(np.max(abs(cw@A-ct))),float(np.max(abs(nw@A-nt))));maxw=max(maxw,float(np.max(abs(cw))),float(np.max(abs(nw))))
   cw=cw.reshape(-1,3)*self.L[e];nw=nw.reshape(-1,3);rows += [e]*len(ids);cols+=ids
   for k in range(3):cdata[k]+=cw[:,k].tolist();ndata[k]+=nw[:,k].tolist()
  self.VC=[coo_matrix((v,(rows,cols)),shape=(E,N)).tocsr() for v in cdata];self.VN=[coo_matrix((v,(rows,cols)),shape=(E,N)).tocsr() for v in ndata]
  self.vector_diag=dict(max_scaled_condition=maxcond,min_rank=minrank,max_scaled_reproduction_residual=maxres,max_average_weight=maxw,circulation_nnz=sum(x.nnz for x in self.VC),normal_nnz=sum(x.nnz for x in self.VN))
 def vector_vert(self,u):return (self.B@sum(C@u[:,k] for k,C in enumerate(self.VC)))/self.A
 def scalar_vert(self,u):return (self.B@sum(C@u[:,k] for k,C in enumerate(self.C)))/self.A
 def vert(self,u):return self.vector_vert(u)
 def rhs(self,h,u,bottom,control=None):
  if not self.vector_normal:return super().rhs(h,u,bottom,control)
  p=self.p;z=self.vert(u) if control!='no_relative_vorticity' else 0.;f=self.f if control!='no_coriolis' else 0.;fh=self.F@h;FL=fh*self.L;normal=sum(C@u[:,k] for k,C in enumerate(self.VN));d=-(self.B@(FL*normal))/self.A
  bern=base.g*(h+bottom)+.5*np.sum(u*u,axis=1);ed=FL*(bern[self.a]-bern[self.b]);grad=-np.stack([C.T@ed for C in self.VN],axis=1)/(self.A[:,None]*h[:,None]);w=-(z+f)[:,None]*np.cross(p,u)-grad;w-=np.sum(w*p,axis=1)[:,None]*p;return d,w
class VectorFlux(VectorEdge):vector_normal=True

class VectorDiagnostic(VectorEdge):
 def vert(self,u):return self.scalar_vert(u)
