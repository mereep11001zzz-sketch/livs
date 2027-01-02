"""Independent tensor Gauss-Duffy integration of spherical cell triangles.
No Dunavant nodes used, independent radial projection Jacobian and 12-node edge quadrature.
Chunked triangles to bound memory.
"""
import numpy as np
def average_field_independent(M,fn,order=8):
 m=M.m;p=M.p;ids=np.r_[m['a'],m['b']];a=p[ids];b=np.tile(m['q0'],(2,1));c=np.tile(m['q1'],(2,1));N=len(p)
 z,w=np.polynomial.legendre.leggauss(order);x=(z+1)/2;w=w/2
 s,t=np.meshgrid(x,x,indexing='ij');sw,tw=np.meshgrid(w,w,indexing='ij')
 B=np.stack([1-s,s*(1-t),s*t],axis=-1).reshape(-1,3);W=(sw*tw*s).ravel()
 total=np.zeros((N,4));area=np.zeros(N)
 for i in range(0,len(ids),1024):
  sl=slice(i,i+1024);aa=a[sl];bb=b[sl];cc=c[sl];v=B[:,0,None,None]*aa+B[:,1,None,None]*bb+B[:,2,None,None]*cc
  norm=np.linalg.norm(v,axis=-1);q=v/norm[...,None];jac=abs(np.sum(aa*np.cross(bb,cc),axis=1))[None,:]/norm**3;wt=W[:,None]*jac
  val=fn(q.reshape(-1,3)).reshape(len(W),-1,4);np.add.at(area,ids[sl],wt.sum(axis=0));np.add.at(total,ids[sl],np.einsum('qt,qtf->tf',wt,val))
 avg=total/area[:,None];u=avg[:,1:];rad=float(np.max(abs(np.sum(u*p,axis=1))));u-=np.sum(u*p,axis=1)[:,None]*p
 z,w=np.polynomial.legendre.leggauss(12);ang=z[:,None]*m['theta'][None,:]/2;mid=M.mid;t=M.t
 qp=np.cos(ang)[...,None]*mid+np.sin(ang)[...,None]*t;tan=-np.sin(ang)[...,None]*mid+np.cos(ang)[...,None]*t
 ue=fn(qp.reshape(-1,3))[:,1:].reshape(12,-1,3);circ=M.L*.5*np.sum(w[:,None]*np.sum(ue*tan,axis=-1),axis=0);curl=(M.B@circ)/M.A
 return avg[:,0],u,np.zeros(N),(curl+M.f)/avg[:,0],rad
