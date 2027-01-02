"""Independent off-grid arc and deterministic tangent noise benchmark.
Build only circulation geometry (no pressure solve) for matched candidates. This is
not a physical integration nor a replacement for the full pressure/energy gates."""
import numpy as np,json,sys,time,resource
from pathlib import Path
from run import geometry,unit
from cell_moments import moments,B,W
from curl_schur_exact import EdgeAverageSchurExact
from compatible_schur_exact import CompatibleSchurExact
from local_circulation import LocalCirculation,LocalCubic
from vector_edges import VectorEdge
from local_adjoint import Adj
import base_r04 as b
P=Path(__file__).parent;l=int(sys.argv[1]);R=1250000;m=geometry(l,R)
# Isolate only the geometric circulation construction; retain parent geometry and moments.
def init(self,m,om):
 Adj.__init__(self,m,om);self.cell_moments= moments(m)[:3]
CompatibleSchurExact.__init__=init
t=time.process_time();models=[VectorEdge(m,40/R),LocalCirculation(m,40/R),LocalCubic(m,40/R)];M=models[0];p=M.p;A=M.A;N=len(p);M1,M2,M3=M.cell_moments
a=unit(np.array([.61,-.42,.665]));c=unit(np.array([-.42,.23,.87]));Q=np.outer(a,c)+np.outer(c,a);Q-=np.trace(Q)*np.eye(3)/3
proj=lambda u:u-np.sum(u*p,axis=1)[:,None]*p
Z=M2@Q.T;crossmean=np.stack([Z[:,1,2]-Z[:,2,1],Z[:,2,0]-Z[:,0,2],Z[:,0,1]-Z[:,1,0]],axis=1)
fields=[('solid_rotation',proj(np.cross(a,M1)),lambda q:np.cross(a,q)),('linear_gradient',proj(a-M2@a),lambda q:a-(q@a)[...,None]*q),('quadratic_toroidal',proj(2*crossmean),lambda q:2*np.cross(q,q@Q.T)),('quadratic_gradient',proj(2*(M1@Q.T-np.einsum('nijk,jk->ni',M3,Q))),lambda q:2*(q@Q.T-np.einsum('...i,ij,...j->...',q,Q,q)[...,None]*q))]
# Nonpolynomial held-out field, area-integrate separately using fixed cell triangle quadrature.
ids=np.r_[m['a'],m['b']];v=B[:,0,None,None]*p[ids]+B[:,1,None,None]*np.tile(m['q0'],(2,1))+B[:,2,None,None]*np.tile(m['q1'],(2,1));norm=np.linalg.norm(v,axis=-1);q=v/norm[...,None]
jac=abs(np.sum(p[ids]*np.cross(np.tile(m['q0'],(2,1)),np.tile(m['q1'],(2,1))),axis=1))[None,:]/norm**3;ww=W[:,None]*jac
def fun(q):return np.sin(4*q@a)[...,None]*np.cross(c,q)+np.cos(3*q@c)[...,None]*(a-(q@a)[...,None]*q)
avg=np.zeros((N,3));np.add.at(avg,ids,np.einsum('qt,qtj->tj',ww,fun(q)));avg/=np.bincount(ids,weights=ww.sum(axis=0),minlength=N)[:,None];fields.append(('nonpolynomial',proj(avg),fun))
x,w=np.polynomial.legendre.leggauss(12);ang=x[:,None]*m['theta'][None,:]/2;qp=np.cos(ang)[...,None]*M.mid+np.sin(ang)[...,None]*M.t;tan=-np.sin(ang)[...,None]*M.mid+np.cos(ang)[...,None]*M.t
rms=lambda v:float(b.rms(v,A));rows=[]
for lab,u,f in fields:
 tc=M.L*.5*np.sum(w[:,None]*np.sum(f(qp)*tan,axis=-1),axis=0);z=M.B@tc/A
 for model in models:
  vc=sum(C@u[:,k] for k,C in enumerate(model.VC));zz=M.B@vc/A;neg=vc.copy();neg[0]*=-1
  rows.append(dict(field=lab,candidate=type(model).__name__,edge_relative=float(np.linalg.norm(vc-tc)/np.linalg.norm(tc)),curl_absolute_scaled=rms(zz-z)*R,curl_relative=rms(zz-z)/max(rms(z),1e-30),sign_negative_edge_relative=float(np.linalg.norm(neg-tc)/np.linalg.norm(tc)),closed_sum_relative=float(abs(np.sum(M.B@vc))/max(np.sum(abs(M.B@vc)),1e-30))))
rng=np.random.default_rng(20270102)
for name in ['white','alternating']:
 u=proj(rng.standard_normal(p.shape) if name=='white' else np.where((np.arange(N)%2)==0,1.,-1.)[:,None]*a)
 for model in models:
  z=model.vert(u);rows.append(dict(field=name,candidate=type(model).__name__,dimensionless_noise_gain=rms(z)*np.sqrt(np.mean(A))/rms(u),closed_sum_relative=float(abs(np.dot(A,z))/np.dot(A,abs(z)))))
out=dict(level=l,cells=N,geometry=[dict(candidate=type(i).__name__,**i.vector_diag) for i in models],checks=rows);(P/f'OFFGRID-{l}.json').write_text(json.dumps(out,indent=2)+'\n');print(l,time.process_time()-t,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)
