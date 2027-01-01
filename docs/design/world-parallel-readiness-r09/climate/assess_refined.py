"""LIVS full 2D solver versus independent axisymmetric spectral solution."""
from pathlib import Path
import sys,json,time
import numpy as np
from scipy.interpolate import BarycentricInterpolator
from reference import C,initial,nodes,S
from run import geometry
from local_adjoint import Adj
from moment_refined import MomentRefined as Moment
import base_r04 as b
P=Path(__file__).parent;R=int(sys.argv[1]);name=sys.argv[2];lev=int(sys.argv[3]);conf=next(c for c in C['cases'] if c['name']==name);r=next(x for x in json.load(open(P/'REFERENCE-RESULTS.json')) if x['name']==name and x['N']==96 and x['rtol']==1e-12)
x=np.array(r['x']);q=1-x*x;_,D=nodes(96);state=np.array([r['h'],r['U'],r['V']]);J=BarycentricInterpolator(x,state,axis=1,rng=0);Jz=BarycentricInterpolator(x,-D@(q*state[1]),rng=0)
b.cfg['end_nondim']=C['horizon']
class Nonlinear:
 def exact(self,t,case):
  mu=self.p@b.axis;h,U,V=initial(mu,conf) if t==0 else J(mu)
  if t==0:
   a,c=conf['U0'],conf['U2'];vort=2*mu*(a-c+2*c*mu*mu)
  else:vort=Jz(mu)
  vel=U[:,None]*np.cross(b.axis,self.p)+V[:,None]*(b.axis-mu[:,None]*self.p)
  return h,vel,np.zeros(len(mu)),(vort+2*S*mu)/(self.R*h)
class Base(Nonlinear,Adj):fraction=.5
class Corrected(Nonlinear,Moment):
 fraction=.5
 shared=None
 def __init__(self,m,omega):
  super().__init__(m,omega);Corrected.shared=self.diag
runs=[];cost=[]
for model,candidate,nmult,control in [(Corrected,'R09-geometry1200',1,None)]:
 t=time.perf_counter();b.Model=model;m=geometry(lev,R);start=time.process_time()
 try:row=b.run(m,name,nmult=nmult,control=control);row['completed']=True
 except (AssertionError,ValueError,FloatingPointError) as e:row=dict(case=name,completed=False,error=str(e))
 row.update(geometry_diagnostic=Corrected.shared,candidate=candidate,radius_m=R,level=lev,cells=len(m['A']),nmult=nmult,control=control,horizon=2);runs.append(row);cost.append(dict(candidate=candidate,nmult=nmult,control=control,cpu_s=time.process_time()-start,wall_s=time.perf_counter()-t));print(candidate,name,lev,R,nmult,control,row.get('height_relative'),row.get('velocity_relative'),row.get('pv_relative'),row.get('energy_dynamic_relative'),flush=True)
 (P/f'REFINED-{name}-{lev}-{R}.json').write_text(json.dumps(runs,indent=2)+'\n');(P/f'REFINED-COST-{name}-{lev}-{R}.json').write_text(json.dumps(cost,indent=2)+'\n')
