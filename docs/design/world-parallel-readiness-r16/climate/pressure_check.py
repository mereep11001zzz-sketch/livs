import json,sys,time,resource
from pathlib import Path
import numpy as np
from run import geometry,unit
from compatible import Compatible,Average
from compatible_schur import AverageSchur
from compatible_reduced import AverageReduced
from compatible_schur_exact import AverageSchurExact
from moment_quadratic import MomentQuadratic
from cell_moments import moments
import base_r04 as b
P=Path(__file__).parent;lev=int(sys.argv[1]);name=sys.argv[2];R=1250000;model={'R12Q':MomentQuadratic,'R13P':Compatible,'R13A':Average,'R13S':AverageSchur,'R13L':AverageReduced,'R14S':AverageSchurExact}[name];model.fraction=.5;m=geometry(lev,R);t=time.process_time();M=model(m,40/R);setup=time.process_time()-t
A=M.A;p=M.p;a=unit(np.array([.61,.14,-.77]));c=unit(np.array([-.29,.85,.43]));M1,M2,M3,md=moments(m);mean=name in ('R13A','R13S','R13L','R14S');V1=M1 if mean else p;V2=M2 if mean else p[:,:,None]*p[:,None,:];V3=M3 if mean else np.einsum('ni,nj,nk->nijk',p,p,p)
def tangent(u):return u-np.sum(u*p,axis=1)[:,None]*p
x=V1@a;y=V1@c;xy=np.einsum('ni,nij,nj->n',np.broadcast_to(a,p.shape),V2,np.broadcast_to(c,p.shape))-np.dot(a,c)/3
# gradients and divergence targets for mean and point separately
G1=a-np.einsum('nij,j->ni',V2,a);G2=a*y[:,None]+c*x[:,None]-2*np.einsum('nj,nijk,nk->ni',np.broadcast_to(a,p.shape),V3,np.broadcast_to(c,p.shape))
fields=[('constant',np.ones(len(p)),np.zeros_like(p),np.zeros(len(p)),np.zeros(len(p))),('linear',x,G1,-2*x,-2*(M1@a)),('quadratic',xy,G2,-6*xy,-6*(np.einsum('j,njk,k->n',a,M2,c)-np.dot(a,c)/3))]
rows=[]
for depth_case,h in [('flat',np.full(len(p),3000.)),('variable',3000+130*x+65*np.einsum('j,njk,k->n',c,V2,c))]:
 fh=M.F@h;FL=fh*M.L
 for label,v,grad,lap,lap_mean in fields:
  q=-(M.F.T@((FL*(v[M.a]-v[M.b]))[:,None]*M.n))/(A[:,None]*h[:,None]);q=tangent(q)*R
  # Cartesian gradient sample as physical input before tangent projection, isolates flux representation.
  div=(M.B@(M.L*np.sum((M.F@grad)*M.n,axis=1)))/A*R;div_projected=(M.B@(M.L*np.sum((M.F@tangent(grad))*M.n,axis=1)))/A*R
  er=b.rms(q-tangent(grad),A);d=b.rms(div-lap,A);dm=b.rms(div-lap_mean,A);dp=b.rms(div_projected-lap_mean,A)
  rows.append(dict(field=label,depth=depth_case,gradient_rms=er,gradient_relative=float(er/max(b.rms(tangent(grad),A),1e-30)),divergence_rep_relative=float(d/max(b.rms(lap,A),1e-30)),divergence_cellmean_relative=float(dm/max(b.rms(lap_mean,A),1e-30)),projected_divergence_cellmean_relative=float(dp/max(b.rms(lap_mean,A),1e-30))))
 rng=np.random.default_rng(712);v=rng.normal(size=len(p));u=tangent(rng.normal(size=p.shape));dh=-(M.B@(FL*np.sum((M.F@u)*M.n,axis=1)))/A;q=-(M.F.T@((FL*(v[M.a]-v[M.b]))[:,None]*M.n))/(A[:,None]*h[:,None]);q=tangent(q);a1=A*v*dh;a2=-A*h*np.sum(u*q,axis=1);scale=np.sum(abs(a1)+abs(a2));rows.append(dict(field='adjoint_work',depth=depth_case,normalized_residual=float(abs(a1.sum()+a2.sum())/scale),sign_negative_residual=float(abs(a1.sum()-a2.sum())/scale)))
out=dict(level=lev,candidate=name,cells=len(p),geometry=M.diag,cell_quadrature=md,checks=rows);(P/f'PRESSURE-{lev}-{name}.json').write_text(json.dumps(out,indent=2)+'\n');(P/f'PRESSURE-COST-{lev}-{name}.json').write_text(json.dumps(dict(setup_cpu_s=setup,peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024),indent=2)+'\n');print(name,lev,setup,M.diag['new'],M.diag.get('iterations'),M.diag.get('solver_info'),flush=True)
