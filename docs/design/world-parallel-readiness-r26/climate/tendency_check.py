"""Independent reference derivative and exact-state PV tendency split.
Compare local discretization on locked spectral state, not evolved solution.
Pressure curl leakage, absolute-vorticity rotation, and continuity checked separately."""
import numpy as np,json,sys,time
from pathlib import Path
from run import geometry
from local_circulation import LocalCirculation
from pv_transport import EnstrophyNeutral,PVControl,LocalPVStep,MomentPVStep
from product_transport import ProductPVStep,ReducedPV,MatchedMoment
from quadrature_flux import QuadraturePV
from higher_curl import CubicQuadrature,CubicProduct,CubicMoment
from geometry_cache import install
install()
from projected_modes import ProjectedToroidal
from krylov_pv import KrylovPV,KrylovToroidal
from precondition_pv import DiagonalPV,ThreeDirection
from exact_pv import ExactOne,ExactTwo
from gradient_augmented import GradientModes,GradientModes2
from rotational_reconstruction import RotationalModes,RotationalModes3
from gradient_replacement import GradientReplacement
from local_geometry_cache import install as install_local
install_local()
from fast_complex import FastCurlCompatible,FastMMD,FastCOL,RankStable
from curl_null import CurlNull,CurlNullPressureOnly,CurlNullConservative,ConservativeNoProjection,CurlCompatible
from cell_reference import FastEval,average_field
from spectral import Spectral,C,S,axis
import base_r04 as b
P=Path(__file__).parent;l=int(sys.argv[1]);R=1250000;om=S/R;b.axis=axis;candidate=sys.argv[2] if len(sys.argv)>2 else 'R16A';model={'R15Q':LocalCirculation,'R16N':CurlNull,'R16P':CurlNullPressureOnly,'R16A':CurlNullConservative,'R16U':ConservativeNoProjection,'R16G':CurlCompatible,'R17D':FastCurlCompatible,'R17M':FastMMD,'R17C':FastCOL,'R17Q':RankStable,'R18E':EnstrophyNeutral,'R18U':PVControl,'R18L':LocalPVStep,'R18H':MomentPVStep,'R19A':ProductPVStep,'R19B':ReducedPV,'R19H':MatchedMoment,'R19Q':QuadraturePV,'R20Q':CubicQuadrature,'R20B':CubicProduct,'R20M':CubicMoment,'R20T':ProjectedToroidal,'R21K':KrylovPV,'R21T':KrylovToroidal,'R22D':DiagonalPV,'R22T':ThreeDirection,'R23E':ExactOne,'R23K':ExactTwo,'R24G':GradientModes,'R24H':GradientModes2,'R25T':RotationalModes,'R25C':RotationalModes3,'R25P':GradientReplacement,'R26P':GradientReplacement}[candidate];M=model(geometry(l,R),om);ref=Spectral(24);A=M.A
rms=lambda x:float(b.rms(x,A));rows=[]
for name in ['wave_B','wave_C']:
 r=next(x for x in json.load(open(P/f'REF-{name}.json')) if x['L']==24 and x['rtol']==1e-11);z=np.array(r['coefficient_real'])+1j*np.array(r['coefficient_imag'])
 h,u,bot,pv,_=average_field(M,FastEval(ref,z));zd=ref.rhs(2,z.ravel()).reshape(4,-1)*om
 # average_field uses arbitrary scalar component; circulation on averaged derivative is exact independent edge reference via pv*scalar−f.
 dh0,du0,_,pd,_=average_field(M,FastEval(ref,zd));dz0=pd*dh0-M.f
 dh,du=M.rhs(h,u,bot);_,pgrad=M.rhs(h,u,bot,'no_relative_vorticity');pgrad+=M.f[:,None]*np.cross(M.p,u);rot=du-pgrad
 dz=M.vert(du);dzpress=M.vert(pgrad);dzrot=M.vert(rot)
 # Derivative of circulation-mean PV, reference and discrete on same state.
 dpv0=dz0/h-pv*dh0/h;dpv=dz/h-pv*dh/h
 # Independent reference split: relative-vorticity and planetary term from reference gradients on spectral quadrature.
 q,grad=ref.synth(z,True);U=np.moveaxis(q[1:],0,-1);U-=np.sum(U*ref.p,axis=-1)[...,None]*ref.p
 curl=np.stack([grad[3,:,:,1]-grad[2,:,:,2],grad[1,:,:,2]-grad[3,:,:,0],grad[2,:,:,0]-grad[1,:,:,1]],axis=-1);rel=np.sum(curl*ref.p,axis=-1)/R;rot0=-(rel+2*om*ref.mu)[...,None]*np.cross(ref.p,U)
 coeff=ref.analysis(np.concatenate([np.ones_like(q[0])[None],np.moveaxis(rot0,-1,0)],axis=0));_,ro,_,rp,_=average_field(M,FastEval(ref,coeff));zrot0=rp-M.f
 # Pressure reference from total derivative minus rotational split; includes true projected mean geometry.
 zp0=dz0-zrot0;scale=max(rms(dz0),1e-30)
 flux=M.conservative_flux(h,u) if hasattr(M,"conservative_flux") else M.L*np.sum((M.F@(h[:,None]*u))*M.n,axis=1);q=(M.vert(u)+M.f)/h;face=.5*(q[M.a]+q[M.b])
 if getattr(M,'face_mode','centered')=='moment':
  delta=M.F@q-face;work=flux*(q[M.a]-q[M.b]);ww=float(np.dot(work,work))
  if ww>1e-60:delta-=float(np.dot(work,delta))/ww*work
  face+=delta
 target=-(M.B@(M.target_flux(h,u,M.vert(u),flux) if getattr(M,'face_mode','centered') in ('product','quadrature') else flux*face))/A
 target_err=rms(dz-target)/max(rms(target),1e-30)
 reference_flux_error=rms(dz0-target)/max(rms(dz0),1e-30)
 grad=M.curl_adjoint_area(q) if hasattr(M,'curl_adjoint_area') else None
 if grad is not None:
  x=A*np.sum(grad*du,axis=1);y=-.5*A*q*q*dh;enstrophy_work=float(abs(x.sum()+y.sum())/(np.sum(abs(x)+abs(y))+1e-30))
 else:enstrophy_work=None
 rows.append(dict(case=name,actual_centered_pv_flux_error=target_err,independent_reference_to_centered_flux_error=reference_flux_error,enstrophy_tendency_residual=enstrophy_work,dh_relative=rms(dh-dh0)/max(rms(dh0),1e-30),du_relative=rms(du-du0)/max(rms(du0),1e-30),pv_tendency_relative=rms(dpv-dpv0)/max(rms(dpv0),1e-30),curl_tendency_relative=rms(dz-dz0)/scale,pressure_curl_error_relative_to_ref_total=rms(dzpress-zp0)/scale,rotation_curl_error_relative_to_ref_total=rms(dzrot-zrot0)/scale,pressure_reference_curl_relative_to_total=rms(zp0)/scale,pressure_discrete_curl_relative_to_total=rms(dzpress)/scale,split_closure_relative=rms(dz-dzpress-dzrot)/scale,reference_approximation_note='rotational term reconstructed with locked L24 quadrature/projection; exact state diagnostic only'))
# Independent random h,u, Bernoulli state with actual RHS, pressure/mass work sign control.
rng=np.random.default_rng(6089);p=M.p;h=3000+80*rng.standard_normal(len(p));u=rng.standard_normal(p.shape)*10;u-=np.sum(u*p,axis=1)[:,None]*p;bot=rng.standard_normal(len(p))*50
dh,du=M.rhs(h,u,bot);bern=b.g*(h+bot)+.5*np.sum(u*u,axis=1);x=A*bern*dh;y=A*h*np.sum(u*du,axis=1);den=np.sum(abs(x)+abs(y))
work=dict(energy_residual=float(abs(x.sum()+y.sum())/den),sign_negative_residual=float(abs(x.sum()-y.sum())/den),mass_residual=float(abs(np.dot(A,dh))/max(np.dot(A,abs(dh)),1e-30)))
if hasattr(M,'project'):
 v=M.project(u);v2=M.project(v);w=rng.standard_normal(p.shape);w-=np.sum(w*p,axis=1)[:,None]*p;wp=M.project(w)
 work.update(idempotence=rms(v2-v)/rms(v),weighted_symmetry=float(abs(np.sum(A[:,None]*v*w)-np.sum(A[:,None]*u*wp))/max(np.sum(abs(A[:,None]*v*w))+np.sum(abs(A[:,None]*u*wp)),1e-30)),curl_relative=rms(M.vert(v))/max(rms(M.vert(u)),1e-30),projection_change=rms(v-u)/rms(u))
(P/f'TENDENCY-{l}-{candidate}.json').write_text(json.dumps(dict(level=l,cells=len(A),candidate=candidate,checks=rows,work=work,null_geometry=getattr(M,'null_diag',None)),indent=2)+'\n');print(l,candidate,rows,work,flush=True)
