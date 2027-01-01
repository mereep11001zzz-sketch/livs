"""Full independent nonlinear reference versus LIVS local mesh solver. Each process one run for peak RSS."""
from pathlib import Path
import sys,json,time,resource,os
import numpy as np
import psutil
from spectral import C,initial,S,Spectral,axis
from run import geometry
from local_adjoint import Adj
from moment import Moment
from moment_refined import MomentRefined
from curl import EdgeIntegral
from curl_dual import EdgeDual
from curl_quadratic import EdgeQuadratic
from curl_compatible import EdgeCompatible
import base_r04 as b
P=Path(__file__).parent;radius=int(sys.argv[1]);name=sys.argv[2];lev=int(sys.argv[3]);candidate=sys.argv[4];nmult=int(sys.argv[5]) if len(sys.argv)>5 else 1;control=sys.argv[6] if len(sys.argv)>6 else None;c=next(x for x in C['cases'] if x['name']==name);r=next(x for x in json.load(open(P/f'REF-{name}.json')) if x['L']==24 and x['rtol']==1e-11)
ref=Spectral(24);coef=np.array(r['coefficient_real'])+1j*np.array(r['coefficient_imag']);z0=ref.analysis(np.moveaxis(initial(ref.p,c),-1,0));b.cfg['end_nondim']=C['horizon'];b.axis=axis
rss=lambda:psutil.Process().memory_info().rss
class Interface:
 setup_cpu_s=0; rss_setup=0; end_radial=0; last=None
 def invariants(self,h,u,bottom):
  Interface.last=(self,h.copy(),u.copy());return super().invariants(h,u,bottom)
 def __init__(self,m,om):
  t=time.process_time();super().__init__(m,om);Interface.setup_cpu_s=time.process_time()-t;Interface.rss_setup=rss()
  self.ref0=self._exact(z0,True);self.ref1=self._exact(coef,False)
 def _exact(self,z,first):
  p=self.p;q=initial(p,c).T if first else ref.evaluate(z,p);_,d=ref.evaluate(z,p,gradient=True);h=q[0];u=q[1:].T;rad=np.max(abs(np.sum(u*p,axis=1)));u-=np.sum(u*p,axis=1)[:,None]*p
  curl=np.stack([d[3,:,1]-d[2,:,2],d[1,:,2]-d[3,:,0],d[2,:,0]-d[1,:,1]],axis=1);vort=np.sum(curl*p,axis=1);pv=(vort+2*S*(p@axis))/(self.R*h)
  if not first:Interface.end_radial=float(rad)
  return h,u,np.zeros(len(p)),pv
 def exact(self,t,case):
  return self.ref0 if t==0 else self.ref1
class Base(Interface,Adj):fraction=.5
class R08(Interface,Moment):fraction=.5
class R09(Interface,MomentRefined):fraction=.5
class New(Interface,EdgeIntegral):
 fraction=.5
 legacy=False
 def vert(self,u):return self.frozen_vert(u) if self.legacy else super().vert(u)
class Legacy(New):legacy=True
class Dual(Interface,EdgeDual):fraction=.5
class Quadratic(Interface,EdgeQuadratic):fraction=.5
class Point(Interface,EdgeCompatible):fraction=.5
b.Model={'R11':New,'R12':Dual,'R12Q':Quadratic,'R13P':Point}[candidate]
t0=time.process_time();m=geometry(lev,radius);gsec=time.process_time()-t0;start=time.process_time();wall=time.perf_counter();rss_before=rss()
try:r=b.run(m,name,nmult=nmult,control=control);r['completed']=True
except (AssertionError,ValueError,FloatingPointError) as e:r=dict(case=name,completed=False,error=str(e))
if r['completed']:
 M,h,u=Interface.last;exact=M.ref1[3];w=M.A;D=np.stack([G@u for G in M.G],axis=1);curl=np.stack([D[:,1,2]-D[:,2,1],D[:,2,0]-D[:,0,2],D[:,0,1]-D[:,1,0]],axis=1);ls=np.sum(curl*M.p,axis=1)
 vals={'legacy':M.frozen_vert(u),'gauss':EdgeIntegral.vert(M,u),'least_squares':ls};r['pv_estimators']={k:float(b.rms((z+M.f)/h-exact,w)/b.rms(exact,w)) for k,z in vals.items()};r['curl_geometry']=M.curl_geometry_diag;r['pressure_geometry']=M.diag
r.update(candidate=candidate,radius_m=radius,level=lev,cells=len(m['A']),nmult=nmult,control=control,reference_radial_m_s=Interface.end_radial,horizon=2)
tag=f'{name}-{lev}-{radius}-{candidate}-{nmult}-{control or "normal"}';cost=dict(candidate=candidate,geometry_cpu_s=gsec,setup_cpu_s=Interface.setup_cpu_s,full_run_cpu_s=time.process_time()-start,wall_s=time.perf_counter()-wall,rss_before_bytes=rss_before,rss_setup_bytes=Interface.rss_setup,peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024)
(P/f'NUM-{tag}.json').write_text(json.dumps(r,indent=2)+'\n');(P/f'COST-{tag}.json').write_text(json.dumps(cost,indent=2)+'\n');print(tag,r.get('height_relative'),r.get('velocity_relative'),r.get('pv_relative'),r.get('energy_dynamic_relative'),r.get('pv_estimators'),cost['full_run_cpu_s'],cost['peak_rss_bytes'],flush=True)
