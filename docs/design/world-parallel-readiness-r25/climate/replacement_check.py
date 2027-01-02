"""Independent test exact mean gradients and changed pressure/mass adjoint."""
import numpy as np,json,sys
from pathlib import Path
from run import geometry
from gradient_replacement import GradientReplacement
from independent_cell_mean import average_field_independent
from geometry_cache import install
from local_geometry_cache import install as local
from spectral import S,axis
import base_r04 as base
base.axis=axis;install();local();l=int(sys.argv[1]);R=1250000;M=GradientReplacement(geometry(l,R),S/R);N=len(M.A);A=M.A;p=M.p
rms=lambda x:float(np.sqrt(np.sum(A[:,None]*x*x)/A.sum()))
rng=np.random.default_rng(2501);u=rng.normal(size=p.shape);u-=np.sum(u*p,axis=1)[:,None]*p;v=rng.normal(size=p.shape);v-=np.sum(v*p,axis=1)[:,None]*p
a=A[:,None]*u*M.pressure_map(v);b=A[:,None]*M.mass_momentum(u)*v;ad=float(abs(a.sum()-b.sum())/(np.sum(abs(a)+abs(b))+1e-30));neg=float(abs(a.sum()+b.sum())/(np.sum(abs(a)+abs(b))+1e-30))
rows=[]
for n in [1,2,4,8]:
 def ev(q):
  z=q[:,0]+1j*q[:,1];v=(z**(n-1))[:,None]*np.array([1,1j,0])[None,:];v=v.real;v-=np.sum(v*q,axis=1)[:,None]*q;return np.c_[2+(z**n).real/n,v]
 h,u,_,_,_=average_field_independent(M,ev);g=M.Gd@h;old=g[:N,None]*M.ta+g[N:,None]*M.tb;new=M.pressure_map(old)
 M.baseline_H=True;old_p=M.project(old);M.baseline_H=False
 new_p=M.project(new)
 rows.append(dict(degree=n,old_gradient_error=rms(old-u)/rms(u),new_gradient_error=rms(new-u)/rms(u),old_pressure_null=rms(old_p)/rms(old),new_pressure_null=rms(new_p)/rms(new),analytic_projection_residual=rms(M.project(u))/rms(u)))
res=dict(level=l,cells=N,pressure_mass_adjoint=ad,sign_negative=neg,rank_old=M.null_diag['replacement_rank'],rank_new=M.null_diag['new_mode_rank'],mapping_relative=M.null_diag['mode_mapping_relative'],rows=rows)
Path(__file__).with_name(f'REPLACEMENT-CHECK-{l}.json').write_text(json.dumps(res,indent=2)+'\n');print(res,flush=True)
