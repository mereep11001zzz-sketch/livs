"""Axisymmetric reference on a 2D sphere: separate azimuthal leakage from representable zonal error.
Degree-16 weighted polynomial regression measures leakage plus any unresolved higher zonal modes.
"""
import json,time
import numpy as np
from pathlib import Path
from scipy.interpolate import BarycentricInterpolator
from numpy.polynomial.legendre import legvander
from reference import C,initial,nodes,S
from run import geometry,unit
from local_adjoint import Adj
from moment import Moment
import base_r04 as b
P=Path(__file__).parent;R=1250000;name='zonal_wave';conf=C['cases'][0];r=next(x for x in json.load(open(P/'REFERENCE-RESULTS.json')) if x['name']==name and x['N']==96 and x['rtol']==1e-12);xx=np.array(r['x']);_,D=nodes(96);state=np.array([r['h'],r['U'],r['V']]);J=BarycentricInterpolator(xx,state,axis=1,rng=0);Jz=BarycentricInterpolator(xx,-D@((1-xx*xx)*state[1]),rng=0)
class Capture:
 last=None
 def invariants(self,h,u,bottom):
  Capture.last=(self,h.copy(),u.copy(),bottom.copy());return super().invariants(h,u,bottom)
 def exact(self,t,case):
  mu=self.p@b.axis;h,U,V=initial(mu,conf) if t==0 else J(mu)
  if t==0:a,c=conf['U0'],conf['U2'];vort=2*mu*(a-c+2*c*mu*mu)
  else:vort=Jz(mu)
  return h,U[:,None]*np.cross(b.axis,self.p)+V[:,None]*(b.axis-mu[:,None]*self.p),np.zeros(len(mu)),(vort+2*S*mu)/(self.R*h)
class Base(Capture,Adj):fraction=.5
class Corrected(Capture,Moment):fraction=.5
b.cfg['end_nondim']=2.;runs=[]
for axis in C['additional_diagnostic']['axis_variants']:
 b.axis=unit(np.array(axis));m=geometry(4,R)
 for model,candidate in [(Base,'R07'),(Corrected,'R08')]:
  b.Model=model;t=time.process_time();r=b.run(m,name);M,h,u,bot=Capture.last;mu=M.p@b.axis;W=np.sqrt(M.A/M.A.sum());design=legvander(mu,C['additional_diagnostic']['fit_degree']);hfit=design@np.linalg.lstsq(W[:,None]*design,W*h,rcond=None)[0];he,ue,_,_=M.exact(r['world_s'],name)
  # Independent reference residual from same finite regression estimates spectral tail.
  efit=design@np.linalg.lstsq(W[:,None]*design,W*he,rcond=None)[0];hs=b.rms(he-np.dot(M.A,he)/M.A.sum(),M.A)
  r.update(candidate=candidate,axis=axis,level=4,radius_m=R,azimuthal_plus_unresolved_rms_m=float(b.rms(h-hfit,M.A)),reference_fit_rms_m=float(b.rms(he-efit,M.A)),zonal_projection_error_relative=float(b.rms(hfit-efit,M.A)/hs));runs.append(r);print(candidate,axis,r['height_relative'],r['azimuthal_plus_unresolved_rms_m'],r['reference_fit_rms_m'],r['zonal_projection_error_relative'],flush=True);(P/'LEAKAGE-RESULTS.json').write_text(json.dumps(runs,indent=2)+'\n')
