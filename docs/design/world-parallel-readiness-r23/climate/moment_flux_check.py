"""Verify moment face reconstruction and its global enstrophy constraint independently."""
import json,sys,numpy as np
from pathlib import Path
from run import geometry
from pv_transport import MomentPVStep
P=Path(__file__).parent;l=int(sys.argv[1]);M=MomentPVStep(geometry(l,1250000),40/1250000);A=M.A;rng=np.random.default_rng(441+l);p=M.p;h=3000+50*rng.normal(size=len(A));u=rng.normal(size=p.shape);u-=np.sum(u*p,axis=1)[:,None]*p;q=(M.vert(u)+M.f)/h
flux=M.L*np.sum((M.F@(h[:,None]*u))*M.n,axis=1);d=-(M.B@flux)/A
avg=.5*(q[M.a]+q[M.b]);delta=M.F@q-avg;work=flux*(q[M.a]-q[M.b]);coeff=float(np.dot(work,delta)/np.dot(work,work));projected=delta-coeff*work
rows=[]
for name,face in [('centered',avg),('raw_moment_negative',avg+delta),('projected_moment',avg+projected)]:
 z=-(M.B@(flux*face))/A;x=A*q*z;y=-.5*A*q*q*d;rows.append(dict(case=name,enstrophy_identity=float(abs(x.sum()+y.sum())/(np.sum(abs(x)+abs(y))+1e-30)),global_vorticity_relative=float(abs(np.dot(A,z))/np.dot(A,abs(z)))))
r=dict(level=l,cells=len(A),checks=rows,face_change_ratio=float(np.linalg.norm(projected-delta)/np.linalg.norm(delta)),constraint_relative=float(abs(np.dot(work,projected))/max(np.sum(abs(work*projected)),1e-30)))
(P/f'MOMENT-FLUX-{l}.json').write_text(json.dumps(r,indent=2)+'\n');print(r,flush=True)
