"""Geometry-only compatible point/mean pressure and edge-average interpolation.
Dual CG block-Jacobi with independent local edge and cell blocks. No reference solution fitting.
"""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import cg,LinearOperator
from local_adjoint import Adj
from cell_moments import moments
class CompatibleSchurExact(Adj):
 fraction=.5
 use_average=False
 def __init__(self,m,omega):
  super().__init__(m,omega);F=self.F.tocoo();e,i,w=F.row,F.col,F.data;E,N=F.shape;K=len(w);R=self.R;p=self.p;n=self.n;A=self.A;L=self.L;mid=self.mid;t=self.t
  M1,M2,M3,md=moments(m);self.cell_moments=(M1,M2,M3);self.cell_diag=md
  V1=M1 if self.use_average else p;V2=M2 if self.use_average else p[:,:,None]*p[:,None,:]
  ref=np.where(abs(p[:,2,None])<.8,[0.,0.,1.],[1.,0.,0.]);a=np.cross(ref,p);a/=np.linalg.norm(a,axis=1)[:,None];b=np.cross(p,a);scale=np.sqrt(np.mean(A))/R
  # Edge polynomial moments using orthonormal normal/tangent and offset radial, scaled by mesh spacing.
  # x=n·q/s, y=t·q/s, z=(mid·q−1)/s².
  def polyval(v1,v2,x,y,z):
   xv=np.sum(v1*x,axis=-1)/scale;yv=np.sum(v1*y,axis=-1)/scale;zv=(np.sum(v1*z,axis=-1)-1)/scale**2
   dot=lambda u,v:np.einsum('ni,nij,nj->n',u,v2,v)
   return [np.ones(len(v1)),xv,yv,zv,dot(x,y)/scale**2,(dot(x,x)-dot(y,y))/scale**2,(dot(x,z)-np.sum(v1*x,axis=-1))/scale**3,(dot(y,z)-np.sum(v1*y,axis=-1))/scale**3,(dot(z,z)-2*np.sum(v1*z,axis=-1)+1)/scale**4]
  # Arc average of first and second moments, exact trigonometric formulas
  theta=m['theta'];c1=np.sinc(theta/(2*np.pi));c2=.5*(1+np.sinc(theta/np.pi));s2=1-c2
  E1=mid*c1[:,None];E2=c2[:,None,None]*mid[:,:,None]*mid[:,None,:]+s2[:,None,None]*t[:,:,None]*t[:,None,:]
  rowcoeff=polyval(V1[i],V2[i],n[e],t[e],mid[e]);erhs=polyval(E1,E2,n,t,mid);NR=len(rowcoeff)
  # pressure adjoint cell linear/quadratic gradient; separate actual sample moments from targets.
  T2=M2 if self.use_average else p[:,:,None]*p[:,None,:];T1=M1 if self.use_average else p;T3=M3 if self.use_average else np.einsum('ni,nj,nk->nijk',p,p,p)
  na=np.sum(n[e]*a[i],axis=1);nb=np.sum(n[e]*b[i],axis=1);delta=V1[self.b[e]]-V1[self.a[e]];fac=L[e]*R/A[i]
  colcoeff=[];crhs=[]
  tangent=[a,b,p]
  for out,nt in [(a,na),(b,nb)]:
   for inp in tangent:
    colcoeff.append(fac*nt*np.sum(delta*inp[i],axis=1));crhs.append(np.sum(out*inp,axis=1)-np.einsum('ni,nij,nj->n',out,T2,inp))
  d2=V2[self.b[e]]-V2[self.a[e]]
  for u,v in [(a,a),(a,b),(b,b)]:
   val=np.einsum('ni,nij,nj->n',u[i],d2,v[i]);G=u*np.sum(T1*v,axis=1)[:,None]+v*np.sum(T1*u,axis=1)[:,None]-2*np.einsum('nj,nijk,nk->ni',u,T3,v)
   for out,nt in [(a,na),(b,nb)]:colcoeff.append(fac*nt*val/scale);crhs.append(np.sum(G*out,axis=1)/scale)
  NC=len(colcoeff)
  QE=coo_matrix((np.concatenate(rowcoeff),(np.concatenate([j*E+e for j in range(NR)]),np.tile(np.arange(K),NR))),shape=(NR*E,K)).tocsr()
  QC=coo_matrix((np.concatenate(colcoeff),(np.concatenate([j*N+i for j in range(NC)]),np.tile(np.arange(K),NC))),shape=(NC*N,K)).tocsr()
  TE=QE.T.tocsr();TC=QC.T.tocsr()
  def q(v):return np.concatenate([QE@v,QC@v])
  def qt(v):return TE@v[:NR*E]+TC@v[NR*E:]
  rhs=np.concatenate(erhs+crhs);r=rhs-q(w);lam=.01**2
  # exact local block Jacobi for Q Q^T + lambda I; no dense global solve.
  def gram(data,ids,num):
   d=len(data);G=np.zeros((num,d,d));
   for j in range(d):
    for k in range(j+1):
     v=np.bincount(ids,weights=data[j]*data[k],minlength=num);G[:,j,k]=v;G[:,k,j]=v
   G[:,np.arange(d),np.arange(d)]+=lam
   return np.linalg.inv(G)
  GE=gram(rowcoeff,e,E)
  # Exact Schur cell diagonal blocks; each edge/cell pair has one scalar unknown coefficient.
  rv=np.stack(rowcoeff,axis=1);alpha=np.empty(K)
  for j in range(0,K,32768):
   sl=slice(j,j+32768);alpha[sl]=np.einsum('ni,nij,nj->n',rv[sl],GE[e[sl]],rv[sl])
  assert alpha.min()>=-1e-9 and alpha.max()<=1+1e-9,(alpha.min(),alpha.max())
  weight=np.sqrt(np.maximum(0.,1-alpha));GC=gram([c*weight for c in colcoeff],i,N);del rowcoeff,colcoeff,rv
  leverage=dict(min=float(alpha.min()),max=float(alpha.max()),mean=float(alpha.mean()),min_schur_weight=float(weight.min()))
  # Schur eliminate independent edge dual blocks using exact block inverses.
  k=NR*E;
  def einv(v):return np.einsum('nij,nj->ni',GE,v.reshape(NR,E).T).T.ravel()
  def cinv(v):return np.einsum('nij,nj->ni',GC,v.reshape(NC,N).T).T.ravel()
  def schur(v):
   z=TC@v
   return QC@(z-TE@einv(QE@z))+lam*v
  op=LinearOperator((NC*N,NC*N),matvec=schur,dtype=np.float64);M=LinearOperator(op.shape,matvec=cinv,dtype=np.float64);iters=[0]
  def cb(y):iters[0]+=1
  target=r[k:]-QC@(TE@einv(r[:k]));yc,info=cg(op,target,rtol=1e-8,atol=0.,maxiter=2400,M=M,callback=cb)
  # Numerical refinement of the SAME regularized normal equations; no change
  # to moments, regularizer, geometry or acceptance. Measure true full dual
  # residual rather than rely on recursively updated Schur residual.
  def assemble(yc):
   ye=einv(r[:k]-QE@(TC@yc));y=np.concatenate([ye,yc]);rr=r-q(qt(y))-lam*y
   return y,rr
  y,rr=assemble(yc);rn=np.linalg.norm(r);gate=1e-8;initial_info=int(info);initial_iters=iters[0];initial_res=float(np.linalg.norm(rr)/rn);refinements=[]
  for _ in range(2):
   current=float(np.linalg.norm(rr)/rn)
   if current<=gate and info==0:break
   # Schur complement of true full residual; exact block reconstruction
   # fixes both edge and cell components on each restarted correction.
   rt=rr[k:]-QC@(TE@einv(rr[:k]));before=iters[0]
   dy,ci=cg(op,rt,rtol=0.,atol=gate*rn*.25,maxiter=2000,M=M,callback=cb)
   trial=yc+dy;yt,rt_full=assemble(trial);after=float(np.linalg.norm(rt_full)/rn)
   refinements.append(dict(before=current,after=after,iterations=iters[0]-before,correction_info=int(ci)))
   if after>=current:break
   yc=trial;y=yt;rr=rt_full;info=ci
  delta=qt(y);nw=w+delta;FF=coo_matrix((nw,(e,i)),shape=(E,N)).tocsr();rs=np.asarray(FF.sum(axis=1)).ravel();self.F=FF.multiply(1/rs[:,None]).tocsr();res=q(nw/rs[e])-rhs
  self.diag=dict(old=float(np.linalg.norm(r)),new=float(np.linalg.norm(res)),row_residual=float(np.linalg.norm(res[:NR*E])),pressure_residual=float(np.linalg.norm(res[NR*E:])),max_row_residual=float(np.max(abs(res[:NR*E]))),max_pressure_residual=float(np.max(abs(res[NR*E:]))),iterations=iters[0],solver_info=int(info),initial_iterations=initial_iters,initial_solver_info=initial_info,initial_dual_residual=initial_res,refinements=refinements,dual_relative_residual=float(np.linalg.norm(q(qt(y))+lam*y-r)/np.linalg.norm(r)),stationary_relative=float(np.linalg.norm(qt(q(delta)-r)+lam*delta)/np.linalg.norm(qt(r))),objective=float(np.linalg.norm(q(delta)-r)**2+lam*np.linalg.norm(delta)**2),max_weight=float(np.max(abs(nw))),sum_error=float(np.max(abs(rs-1))),constraint_nnz=QE.nnz+QC.nnz,cell_quadrature=md,average_samples=self.use_average,schur_leverage=leverage)
class AverageSchurExact(CompatibleSchurExact):use_average=True
