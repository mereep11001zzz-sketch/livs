"""Geometry-only gradient/divergence consistency, weighted adjoint work, independent test scalars.
No use of reference wave_B or C states. CPU and memory measured in separate per-case process.
"""
import json,sys,time,resource
from pathlib import Path
import numpy as np
from run import geometry,unit
from moment_refined import MomentRefined
from moment_dual import MomentDual
from moment_quadratic import MomentQuadratic
import base_r04 as b
P=Path(__file__).parent;lev=int(sys.argv[1]);name=sys.argv[2];R=1250000;model={'R11':MomentRefined,'R12':MomentDual,'R12Q':MomentQuadratic}[name];model.fraction=.5
m=geometry(lev,R);t=time.process_time();M=model(m,40/R);setup=time.process_time()-t;A=M.A;p=M.p;a=unit(np.array([.61,.14,-.77]));c=unit(np.array([-.29,.85,.43]));x=p@a;y=p@c;ap=a-x[:,None]*p;cp=c-y[:,None]*p
fields=[('constant',np.ones(len(p)),np.zeros_like(p),np.zeros(len(p))),('linear',x,ap,-2*x),('quadratic',x*y-np.dot(a,c)/3,y[:,None]*ap+x[:,None]*cp,-6*(x*y-np.dot(a,c)/3))]
rows=[]
for depth_case,h in [('flat',np.full(len(p),3000.)),('variable',3000+130*x+65*y*y)]:
 fh=M.F@h;FL=fh*M.L
 for label,v,grad,lap in fields:
  q=-(M.F.T@((FL*(v[M.a]-v[M.b]))[:,None]*M.n))/(A[:,None]*h[:,None]);q-=np.sum(q*p,axis=1)[:,None]*p;q*=R
  div=(M.B@(M.L*np.sum((M.F@grad)*M.n,axis=1)))/A*R
  er=b.rms(q-grad,A);d=b.rms(div-lap,A)
  rows.append(dict(field=label,depth=depth_case,gradient_rms=er,gradient_relative=float(er/max(b.rms(grad,A),1e-30)),divergence_rms=d,divergence_relative=float(d/max(b.rms(lap,A),1e-30))))
 # matched adjoint work identity in random non-equilibrium geometry
 rng=np.random.default_rng(712);v=rng.normal(size=len(p));u=rng.normal(size=p.shape);u-=np.sum(u*p,axis=1)[:,None]*p
 dh=-(M.B@(FL*np.sum((M.F@u)*M.n,axis=1)))/A
 q=-(M.F.T@((FL*(v[M.a]-v[M.b]))[:,None]*M.n))/(A[:,None]*h[:,None]);q-=np.sum(q*p,axis=1)[:,None]*p
 # dh*v + h*u*(-q) should cancel
 a1=A*v*dh;a2=-A*h*np.sum(u*q,axis=1);scale=np.sum(abs(a1)+abs(a2));rows.append(dict(field='adjoint_work',depth=depth_case,normalized_residual=float(abs(a1.sum()+a2.sum())/scale),sign_negative_residual=float(abs(a1.sum()-a2.sum())/scale)))
out=dict(level=lev,candidate=name,cells=len(p),geometry=M.diag,checks=rows);(P/f'PRESSURE-{lev}-{name}.json').write_text(json.dumps(out,indent=2)+'\n');(P/f'PRESSURE-COST-{lev}-{name}.json').write_text(json.dumps(dict(setup_cpu_s=setup,peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024),indent=2)+'\n');print(name,lev,setup,M.diag,flush=True)
