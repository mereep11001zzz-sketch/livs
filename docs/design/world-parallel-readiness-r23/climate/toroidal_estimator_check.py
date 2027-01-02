"""Independent exact reference curl and tangent perturbation gain, degree2 vs degree3.
Model uses same compatible pressure gradient projection and locked spectral reference.
"""
import json,sys,numpy as np
from pathlib import Path
from run import geometry
from quadrature_flux import QuadraturePV
from higher_curl import CubicQuadrature
from projected_modes import ProjectedToroidal
from geometry_cache import install
install()
from cell_reference import FastEval,average_field
from spectral import Spectral,C,S,axis
import base_r04 as b
P=Path(__file__).parent;l=int(sys.argv[1]);R=1250000;om=S/R;b.axis=axis;m=geometry(l,R);ref=Spectral(24);rows=[]
for model in [ProjectedToroidal]:
 M=model(m,om);A=M.A;p=M.p;rng=np.random.default_rng(8112+l);v=rng.standard_normal(p.shape);v-=np.sum(v*p,axis=1)[:,None]*p
 for name in ['wave_B','wave_C']:
  r=next(x for x in json.load(open(P/f'REF-{name}.json')) if x['L']==24 and x['rtol']==1e-11);co=np.array(r['coefficient_real'])+1j*np.array(r['coefficient_imag']);h,u,bot,pv,_=average_field(M,FastEval(ref,co));z=pv*h-M.f;zz=M.vert(u);raw=M.raw_vert(u);flux=M.L*np.sum((M.F@(h[:,None]*u))*M.n,axis=1)
  # Transport error due only to C' vorticity estimation, same exact h and u.
  F1=M.target_flux(h,u,zz,flux);F2=M.target_flux(h,u,z,flux);d1=-(M.B@F1)/A;d2=-(M.B@F2)/A
  grad=-(M.F.T@((M.L*(h[M.a]-h[M.b]))[:,None]*M.n))/A[:,None];grad-=np.sum(grad*p,axis=1)[:,None]*p
  rms=lambda x:float(b.rms(x,A));rows.append(dict(model=model.__name__,case=name,degree=M.degree,compatible_curl_relative=rms(zz-z)/rms(z),raw_curl_relative=rms(raw-z)/rms(z),estimator_flux_divergence_relative=rms(d1-d2)/max(rms(d2),1e-30),noise_dimensionless_gain=rms(M.vert(v))*np.sqrt(np.mean(A))/rms(v),pressure_curl_dimensionless=rms(M.vert(grad))*R/max(rms(grad),1e-30),vector_geometry=M.vector_diag))
(P/f'TOROIDAL-ESTIMATOR-{l}.json').write_text(json.dumps(dict(level=l,cells=len(m['A']),checks=rows),indent=2)+'\n');print(l,rows,flush=True)
