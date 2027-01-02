"""Evaluate independent locked spectral reference at cell/edge quadrature, with checked interpolation.
State stores cell means h and projected mean tangent u. Flux reference uses exact independent spectral field.
"""
import numpy as np
from scipy.interpolate import make_interp_spline
from scipy.special import sph_harm_y
from cell_moments import B,W
from spectral import Spectral,initial,S,axis
class FastEval:
 def __init__(self,ref,coef):
  theta=np.linspace(0,np.pi,513);z=np.empty((len(theta),4,ref.L+1),complex)
  for m,k in enumerate(ref.slices):
   l=np.arange(m,ref.L+1);Y=sph_harm_y(l[None,:],m,theta[:,None],0.);z[:,:,m]=(coef[:,k]@Y.T).T
  self.spline=make_interp_spline(theta,z,k=5,axis=0);self.L=ref.L
 def __call__(self,p):
  th=np.arccos(np.clip(p[:,2],-1,1));la=np.arctan2(p[:,1],p[:,0]);q=np.empty((len(p),4));m=np.arange(self.L+1);scale=np.where(m==0,1.,2.)
  for i in range(0,len(p),8192):
   sl=slice(i,i+8192);z=self.spline(th[sl]);q[sl]=np.sum((z*np.exp(1j*la[sl,None,None]*m[None,None,:])*scale).real,axis=2)
  return q

def average_field(M,evaluator):
 m=M.m;p=M.p;ids=np.r_[m['a'],m['b']];a=p[ids];b=np.tile(m['q0'],(2,1));c=np.tile(m['q1'],(2,1));N=len(p)
 v=B[:,0,None,None]*a+B[:,1,None,None]*b+B[:,2,None,None]*c;norm=np.linalg.norm(v,axis=-1);q=v/norm[...,None];jac=abs(np.sum(a*np.cross(b,c),axis=1))[None,:]/norm**3;w=W[:,None]*jac;area=np.bincount(ids,weights=w.sum(axis=0),minlength=N);val=evaluator(q.reshape(-1,3)).reshape(7,-1,4);avg=np.zeros((N,4));np.add.at(avg,ids,np.einsum('qt,qtf->tf',w,val));avg/=area[:,None]
 u=avg[:,1:];rad=float(np.max(abs(np.sum(u*p,axis=1))));u-=np.sum(u*p,axis=1)[:,None]*p
 # independent reference circulation along geodesic edges; high-order quadrature of spectral velocity.
 x,g=np.polynomial.legendre.leggauss(8);ang=x[:,None]*m['theta'][None,:]/2;mid=M.mid;t=M.t
 qp=np.cos(ang)[...,None]*mid+np.sin(ang)[...,None]*t;tan=-np.sin(ang)[...,None]*mid+np.cos(ang)[...,None]*t
 uedge=evaluator(qp.reshape(-1,3))[:,1:].reshape(8,-1,3);circ=M.L*.5*np.sum(g[:,None]*np.sum(uedge*tan,axis=-1),axis=0);z=(M.B@circ)/M.A
 return avg[:,0],u,np.zeros(N),(z+M.f)/avg[:,0],rad
