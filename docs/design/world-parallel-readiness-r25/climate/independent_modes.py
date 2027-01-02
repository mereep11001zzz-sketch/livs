import numpy as np,json,sys,time,resource
from pathlib import Path
from run import geometry
from gradient_augmented import GradientModes2
from rotational_reconstruction import RotationalModes,RotationalModes3
from geometry_cache import install
from local_geometry_cache import install as local
from independent_cell_mean import average_field_independent
from cell_reference import average_field,FastEval
from spectral import S,axis,Spectral
import base_r04 as base
install();local();base.axis=axis;l=int(sys.argv[1]);R=1250000;start=time.process_time();cand=sys.argv[2] if len(sys.argv)>2 else 'R25C';M={'R25T':RotationalModes,'R25C':RotationalModes3}[cand](geometry(l,R),S/R);A=M.A;p=M.p;vc=M.VC;gram=M.curl_gram
rms=lambda x:float(np.sqrt(np.dot(A,x*x)/A.sum()))
rmsv=lambda x:float(np.sqrt(np.sum(A[:,None]*x*x)/A.sum()))
rows=[]
for ax in (np.array([0.,0.,1.]),np.array([.41,-.31,.861])):
 ax=ax/np.linalg.norm(ax);a=np.cross(ax,[0.,1.,0.]);a/=np.linalg.norm(a);b=np.cross(ax,a)
 for n in [1,2,4,8,16]:
  def v(q):
   z=q@a+1j*(q@b);v=((z**(n-1))[:,None]*(a+1j*b)).real;v-=np.sum(v*q,axis=1)[:,None]*q;return v
  for mode in ['toroidal','poloidal']:
   def fn(q):
    u=v(q);u=np.cross(q,u) if mode=='toroidal' else u;return np.c_[np.ones(len(q)),u]
   _,u,_,z,_=average_field_independent(M,fn);z-=M.f
   _,u0,_,z0,_=average_field(M,fn);z0-=M.f
   M.VC=M.baseline_VC;old=M.vert(u);M.VC=vc;new=M.vert(u)
   scale=rms(z) if mode=='toroidal' else rmsv(u)/R
   rows.append(dict(axis=ax.tolist(),degree=n,mode=mode,old_error=rms(old-z)/scale,new_error=rms(new-z)/scale,mean_quadrature_difference=rmsv(u-u0)/rmsv(u),curl_quadrature_difference=rms(z-z0)/scale,scope='degrees1/2/3 geometry reproduction as applicable; degrees4/8/16 heldout'))
P=Path(__file__).parent;ref=Spectral(24);rhs=[]
for name in ['wave_B','wave_C']:
 r=next(x for x in json.load(open(P/f'REF-{name}.json')) if x['L']==24 and x['rtol']==1e-11);coef=np.array(r['coefficient_real'])+1j*np.array(r['coefficient_imag'])
 h,u,b,pv,_=average_field_independent(M,FastEval(ref,coef));dcoef=ref.rhs(2,coef.ravel()).reshape(4,-1)*(S/R)
 dh0,du0,_,pd,_=average_field_independent(M,FastEval(ref,dcoef));dz0=pd*dh0-M.f;dpv0=dz0/h-pv*dh0/h
 a={}
 for c,V,G in [('R24H',M.baseline_VC,M.baseline_gram),(cand,vc,gram)]:
  M.VC=V;M.curl_gram=G;dh,du=M.rhs(h,u,b);z=M.vert(u);dz=M.vert(du);dpv=dz/h-pv*dh/h
  flux=M.L*np.sum((M.F@(h[:,None]*u))*M.n,axis=1);target=-(M.B@M.target_flux(h,u,z,flux))/A
  a[c]=dict(pv_tendency_error=rms(dpv-dpv0)/rms(dpv0),curl_tendency_error=rms(dz-dz0)/rms(dz0),actual_flux_error=rms(dz-target)/rms(target),reference_flux_error=rms(dz0-target)/rms(dz0))
 rhs.append(dict(case=name,values=a))
M.VC=vc;M.curl_gram=gram
out=dict(candidate=cand,level=l,cells=len(A),rows=rows,independent_rhs=rhs,mode_rank=M.vector_diag['toroidal_min_rank'],reconstruction=M.vector_diag,scope='Gauss-Duffy independent quadrature; not time integration')
(P/f'INDEPENDENT-MODES-{l}-{cand}.json').write_text(json.dumps(out,indent=2)+'\n')
(P/f'INDEPENDENT-COST-{l}-{cand}.json').write_text(json.dumps(dict(cpu_s=time.process_time()-start,peak_rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,pressure_geometry=M.diag),indent=2)+'\n');print(l,rhs,flush=True)
