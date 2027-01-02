"""Independent analytic projected-mean fields, high-order arc flux and pressure-adjoint work."""
import json,sys,time,resource
from pathlib import Path
import numpy as np
from run import geometry,unit
from vector_edges import VectorEdge,VectorFlux
import base_r04 as b
P=Path(__file__).parent;l=int(sys.argv[1]);R=1250000;M=VectorEdge(geometry(l,R),40/R);p=M.p;A=M.A;M1,M2,M3=M.cell_moments;a=unit(np.array([.61,-.42,.665]));c=unit(np.array([-.42,.23,.87]));Q=np.outer(a,c)+np.outer(c,a);Q-=np.trace(Q)*np.eye(3)/3
proj=lambda u:u-np.sum(u*p,axis=1)[:,None]*p
# distinct true sphere fields, independent from local fit coordinate bases.
Z=M2@Q.T;crossmean=np.stack([Z[:,1,2]-Z[:,2,1],Z[:,2,0]-Z[:,0,2],Z[:,0,1]-Z[:,1,0]],axis=1)
fields=[('solid_rotation',proj(np.cross(a,M1)),lambda q:np.cross(a,q)),('linear_gradient',proj(a-M2@a),lambda q:a-(q@a)[...,None]*q),('quadratic_toroidal',proj(2*crossmean),lambda q:2*np.cross(q,q@Q.T)),('quadratic_gradient',proj(2*(M1@Q.T-np.einsum('nijk,jk->ni',M3,Q))),lambda q:2*(q@Q.T-np.einsum('...i,ij,...j->...',q,Q,q)[...,None]*q))]
x,w=np.polynomial.legendre.leggauss(12);ang=x[:,None]*M.m['theta'][None,:]/2;qp=np.cos(ang)[...,None]*M.mid+np.sin(ang)[...,None]*M.t;tan=-np.sin(ang)[...,None]*M.mid+np.cos(ang)[...,None]*M.t
rows=[]
for case,u,fun in fields:
 v=fun(qp);tc=M.L*.5*np.sum(w[:,None]*np.sum(v*tan,axis=-1),axis=0);tn=.5*np.sum(w[:,None]*np.sum(v*M.n,axis=-1),axis=0);vc=sum(C@u[:,k] for k,C in enumerate(M.VC));vn=sum(C@u[:,k] for k,C in enumerate(M.VN));sc=sum(C@u[:,k] for k,C in enumerate(M.C));sn=np.sum((M.F@u)*M.n,axis=1)
 rel=lambda x,y:float(np.linalg.norm(x-y)/max(np.linalg.norm(y),1e-30));neg=vc.copy();neg[0]*=-1
 rows.append(dict(case=case,vector_circ_relative=rel(vc,tc),scalar_circ_relative=rel(sc,tc),vector_normal_relative=rel(vn,tn),scalar_normal_relative=rel(sn,tn),sign_control_relative=rel(neg,tc),closed_sum_circ=float(abs(np.sum(M.B@vc))/max(np.sum(abs(M.B@vc)),1e-30))))
# Pressure adjoint consistency, mean scalar samples and true projected mean gradients.
for label,v,g in [('linear',M1@a,proj(a-M2@a)),('quadratic',np.einsum('nij,ij->n',M2,Q),proj(2*(M1@Q.T-np.einsum('nijk,jk->ni',M3,Q))))]:
 ed=M.L*(v[M.a]-v[M.b]);q_scalar=-M.F.T@(ed[:,None]*M.n)/A[:,None];q_vector=-np.stack([C.T@ed for C in M.VN],axis=1)/A[:,None];rms=lambda v:float(b.rms(v,A));rows.append(dict(case='pressure_'+label,scalar_gradient_relative=rms(proj(q_scalar)*R-g)/rms(g),vector_adjoint_gradient_relative=rms(proj(q_vector)*R-g)/rms(g)))
# Random non-equilibrium energy-work residual + actual sign-control with both physical RHS choices.
rng=np.random.default_rng(712);h=3000+50*rng.normal(size=len(p));u=proj(rng.normal(size=p.shape)*12);bot=50*rng.normal(size=len(p));bern=b.g*(h+bot)+.5*np.sum(u*u,axis=1)
for mode in [False,True]:
 M.vector_normal=mode;dh,du=M.rhs(h,u,bot);x=A*bern*dh;y=A*h*np.sum(u*du,axis=1);den=np.sum(abs(x)+abs(y));rows.append(dict(case='energy_actual_rhs',vector_normal=mode,residual=float(abs(x.sum()+y.sum())/den),sign_negative_residual=float(abs(x.sum()-y.sum())/den),mass_derivative_relative=float(abs(np.dot(A,dh))/max(np.dot(A,abs(dh)),1e-30))))
out=dict(level=l,cells=len(p),geometry=M.diag,vector_geometry=M.vector_diag,checks=rows);(P/f'VECTOR-CHECK-{l}.json').write_text(json.dumps(out,indent=2)+'\n');print(l,M.vector_diag,rows[-2:],flush=True)
