"""Separate actual discrete pressure-null identity from analytic cell-mean gradient reproduction.
No physical state or mesh adjustment. Polynomial analytic fields, independent quadrature.
"""
import numpy as np,sys,json
from pathlib import Path
from run import geometry
from exact_pv import ExactTwo
from precondition_pv import ThreeDirection
from gradient_augmented import GradientModes,GradientModes2
from cell_reference import average_field
from geometry_cache import install
from local_geometry_cache import install as local
import base_r04 as base
from spectral import S,axis
base.axis=axis;install();local();l=int(sys.argv[1]);R=1250000;candidate=sys.argv[2] if len(sys.argv)>2 else "R24H";M={"R22T":ThreeDirection,"R24G":GradientModes,"R24H":GradientModes2}[candidate](geometry(l,R),S/R);A=M.A;N=len(A);p=M.p
rms=lambda u:float(np.sqrt(np.sum(A[:,None]*u*u)/A.sum()))
sc=lambda u:float(np.sqrt(np.dot(A,u*u)/A.sum()))
out=[]
for n in [1,2,4,8]:
 def ev(q):
  z=q[:,0]+1j*q[:,1];v=(z**(n-1))[:,None]*np.array([1,1j,0])[None,:];v=v.real;v-=np.sum(v*q,axis=1)[:,None]*q
  # add positive offset to avoid dividing by zero in independent average evaluator
  return np.c_[2+(z**n).real/n,v]
 h,v,_,_,_=average_field(M,ev)
 g=M.Gd@h
 # Gd dimensionless derivative R*grad, relative to normalized analytic gradient.
 gu=g[:N,None]*M.ta+g[N:,None]*M.tb
 pv=M.project(v);pg=M.project(gu);pd=M.project(v-gu)
 z=M.vert(v);zg=M.vert(gu);zr=M.raw_vert(v)
 out.append(dict(degree=n,gradient_relative_error=rms(gu-v)/rms(v),gradient_sign_negative_error=rms(gu+v)/rms(v),analytic_gradient_residual=rms(pv)/rms(v),discrete_gradient_residual=rms(pg)/rms(gu),projected_difference_identity=rms(pv-pd)/rms(v),compatible_analytic_curl=sc(z)/(rms(v)/R),compatible_discrete_curl=sc(zg)/(rms(gu)/R),raw_analytic_curl=sc(zr)/(rms(v)/R)))
Path(__file__).with_name(f'GRADIENT-CONSISTENCY-{l}-{candidate}.json').write_text(json.dumps(dict(candidate=candidate,level=l,cells=N,rows=out),indent=2)+'\n');print(l,out,flush=True)
