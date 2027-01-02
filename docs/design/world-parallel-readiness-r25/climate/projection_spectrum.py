"""Independent toroidal/poloidal modal response and frozen spectral-state residual.
Sectoral harmonic Re[(a·p+i b·p)^n], analytic tangent gradient. Two fixed axes,
degrees 1,2,4,8,16. Circulation reference is geodesic-edge Gauss integration.
No fitting, no RHS filtering, no qualification from underresolved modes.
"""
import numpy as np,json,sys,time,resource
from pathlib import Path
from run import geometry
from exact_pv import ExactTwo
from precondition_pv import ThreeDirection
from gradient_augmented import GradientModes,GradientModes2
from geometry_cache import install
from local_geometry_cache import install as local
from cell_reference import average_field,FastEval
from spectral import Spectral,S,axis as reference_axis
from roughness import split
import base_r04 as base
install();local();l=int(sys.argv[1]);R=1250000
base.axis=reference_axis;candidate=sys.argv[2] if len(sys.argv)>2 else "R24H";model={"R22T":ThreeDirection,"R24G":GradientModes,"R24H":GradientModes2}[candidate];start=time.process_time();M=model(geometry(l,R),S/R);setup=time.process_time()-start;A=M.A;p=M.p
rms=lambda x:float(np.sqrt(np.sum(A*x*x)/A.sum()))
normv=lambda x:float(np.sqrt(np.sum(A[:,None]*x*x)/A.sum()))
rows=[]
for axis in (np.array([0.,0.,1.]),np.array([.41,-.31,.861])):
 axis=axis/np.linalg.norm(axis);a=np.cross(axis,[0.,1.,0.]);a/=np.linalg.norm(a);b=np.cross(axis,a)
 for degree in [1,2,4,8,16]:
  def scalar(q):
   z=q@a+1j*(q@b);v=degree*(z**(degree-1))[:,None]*(a+1j*b);v=v.real;v-=np.sum(v*q,axis=1)[:,None]*q;return v/degree
  for name in ['toroidal','poloidal']:
   def f(q):
    v=scalar(q);v=np.cross(q,v) if name=='toroidal' else v;return np.c_[np.ones(len(q)),v]
   _,u,_,z,_=average_field(M,f);z-=M.f
   raw=M.raw_vert(u);pr=M.vert(u);proj=M.project(u);delta=pr-raw
   # Analytic poloidal gradient curl is zero; finite reference quadrature
   # remainder reported normalized by actual velocity/R.
   scale=normv(u)/R if name=='poloidal' else rms(z)
   rows.append(dict(axis=axis.tolist(),degree=degree,mode=name,reference_curl_relative_to_u_over_R=rms(z)/(normv(u)/R),raw_error=rms(raw-z)/scale,compatible_error=rms(pr-z)/scale,projection_change=normv(proj-u)/normv(u),projection_difference_curl=rms(delta)/scale,raw_error_graph=split(M,raw-z),compatible_error_graph=split(M,pr-z),projection_error_graph=split(M,delta)))
P=Path(__file__).parent;ref=Spectral(24);rhs=[]
for name in ['wave_B','wave_C']:
 r=next(x for x in json.load(open(P/f'REF-{name}.json')) if x['L']==24 and x['rtol']==1e-11);coef=np.array(r['coefficient_real'])+1j*np.array(r['coefficient_imag'])
 h,u,bot,pv,_=average_field(M,FastEval(ref,coef));zd=ref.rhs(2,coef.ravel()).reshape(4,-1)*(S/R)
 dh0,du0,_,pd,_=average_field(M,FastEval(ref,zd));dz0=pd*dh0-M.f
 dh,du=M.rhs(h,u,bot);dz=M.vert(du);dpv=dz/h-pv*dh/h;dpv0=dz0/h-pv*dh0/h
 q=(M.vert(u)+M.f)/h
 flux=M.L*np.sum((M.F@(h[:,None]*u))*M.n,axis=1);target=-(M.B@M.target_flux(h,u,M.vert(u),flux))/A
 raw=M.curl_adjoint_area(dz-target) # actual projected adjoint
 from product_transport import ReducedPV
 local=ReducedPV.raw_adjoint(M,dz-target)
 dot=np.sum(A[:,None]*raw*local);den=normv(raw)*normv(local)*A.sum()
 rhs.append(dict(case=name,pv_tendency_error=rms(dpv-dpv0)/rms(dpv0),curl_tendency_error=rms(dz-dz0)/rms(dz0),actual_flux_error=rms(dz-target)/rms(target),reference_flux_error=rms(dz0-target)/rms(dz0),adjoint_cosine=float(dot/den),adjoint_difference_relative=normv(raw-local)/normv(raw),pv_error_graph=split(M,dpv-dpv0),flux_error_graph=split(M,dz-target)))
out=dict(candidate=candidate,level=l,cells=len(A),rows=rows,independent_rhs=rhs,scope='independent modal and exact-state derivative diagnostic only; not high integrated run')
(P/f'PROJECTION-SPECTRUM-{l}-{candidate}.json').write_text(json.dumps(out,indent=2)+'\n')
(P/f'PROJECTION-COST-{l}-{candidate}.json').write_text(json.dumps(dict(setup_cpu_s=setup,full_cpu_s=time.process_time()-start,peak_rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,solve_calls=M.solve_calls,projection_solve_cpu_s=M.solve_cpu,pressure_geometry=M.diag),indent=2)+'\n')
print(l,len(rows),rhs,flush=True)
