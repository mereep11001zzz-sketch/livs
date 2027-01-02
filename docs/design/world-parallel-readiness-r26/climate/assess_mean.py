"""Actual mean-state numerical evolution, separate representation contract and frozen point comparison."""
from pathlib import Path
import sys,json,time,resource
import numpy as np,psutil
from spectral import C,initial,S,Spectral,axis
from run import geometry
from curl_schur_exact import EdgeAverageSchurExact
from vector_edges import VectorEdge,VectorFlux,VectorDiagnostic
from local_circulation import LocalCirculation,LocalCubic
from curl_null import CurlNull,CurlNullPressureOnly,CurlNullConservative,ConservativeNoProjection,CurlCompatible
from fast_complex import FastCurlCompatible,FastMMD,FastCOL,RankStable
from pv_transport import EnstrophyNeutral,PVControl,LocalPVStep,MomentPVStep
from product_transport import ProductPVStep,ReducedPV,MatchedMoment
from quadrature_flux import QuadraturePV
from higher_curl import CubicQuadrature,CubicProduct,CubicMoment
from geometry_cache import install
install()
from local_geometry_cache import install as install_local
install_local()
from projected_modes import ProjectedToroidal
from krylov_pv import KrylovPV,KrylovToroidal
from precondition_pv import DiagonalPV,ThreeDirection
from exact_pv import ExactOne,ExactTwo
from gradient_augmented import GradientModes,GradientModes2
from rotational_reconstruction import RotationalModes,RotationalModes3
from gradient_replacement import GradientReplacement
from cell_reference import FastEval,average_field
import base_r04 as b
from roughness import evolved
P=Path(__file__).parent;radius=int(sys.argv[1]);name=sys.argv[2];lev=int(sys.argv[3]);nmult=int(sys.argv[4]) if len(sys.argv)>4 else 1;control=sys.argv[5] if len(sys.argv)>5 and sys.argv[5]!='normal' else None;candidate=sys.argv[6] if len(sys.argv)>6 else 'R14S';c=next(x for x in C['cases'] if x['name']==name);r=next(x for x in json.load(open(P/f'REF-{name}.json')) if x['L']==24 and x['rtol']==1e-11);ref=Spectral(24);coef=np.array(r['coefficient_real'])+1j*np.array(r['coefficient_imag']);fast=FastEval(ref,coef);b.cfg['end_nondim']=C['horizon'];b.axis=axis
class Mean({'R14S':EdgeAverageSchurExact,'R14V':VectorEdge,'R14F':VectorFlux,'R14D':VectorDiagnostic,'R15Q':LocalCirculation,'R15C':LocalCubic,'R16N':CurlNull,'R16P':CurlNullPressureOnly,'R16A':CurlNullConservative,'R16U':ConservativeNoProjection,'R16G':CurlCompatible,'R17D':FastCurlCompatible,'R17M':FastMMD,'R17C':FastCOL,'R17Q':RankStable,'R18E':EnstrophyNeutral,'R18U':PVControl,'R18L':LocalPVStep,'R18H':MomentPVStep,'R19A':ProductPVStep,'R19B':ReducedPV,'R19H':MatchedMoment,'R19Q':QuadraturePV,'R20Q':CubicQuadrature,'R20B':CubicProduct,'R20M':CubicMoment,'R20T':ProjectedToroidal,'R21K':KrylovPV,'R21T':KrylovToroidal,'R22D':DiagonalPV,'R22T':ThreeDirection,'R23E':ExactOne,'R23K':ExactTwo,'R24G':GradientModes,'R24H':GradientModes2,'R25T':RotationalModes,'R25C':RotationalModes3,'R25P':GradientReplacement,'R26P':GradientReplacement}[candidate]):
 fraction=.5;last=None;diag_shared=None;setup=0;rss_setup=0;reference_diag=None
 def __init__(self,m,om):
  t=time.process_time();super().__init__(m,om);Mean.setup=time.process_time()-t;Mean.rss_setup=psutil.Process().memory_info().rss
  p=self.p;ids=np.linspace(0,len(p)-1,min(512,len(p)),dtype=int);direct=ref.evaluate(coef,p[ids]).T;err=float(np.max(abs(fast(p[ids])-direct)))
  self.ref0=average_field(self,lambda q:initial(q,c));self.ref1=average_field(self,fast);Mean.reference_diag=dict(interpolation_linf=err,initial_mean_radial_m_s=self.ref0[4],final_mean_radial_m_s=self.ref1[4]);assert err<1e-5,err
 def exact(self,t,case):return (self.ref0 if t==0 else self.ref1)[:4]
 def invariants(self,h,u,bottom):Mean.last=(self,h.copy(),u.copy());return super().invariants(h,u,bottom)
b.Model=Mean;t=time.process_time();m=geometry(lev,radius);gtime=time.process_time()-t;start=time.process_time();wall=time.perf_counter();before=psutil.Process().memory_info().rss
try:r=b.run(m,name,nmult=nmult,control=control);r['completed']=True
except (AssertionError,ValueError,FloatingPointError) as e:r=dict(case=name,completed=False,error=str(e))
if r['completed']:
 M,h,u=Mean.last;A=M.A;exact=M.ref1[3];D=np.stack([G@u for G in M.G],axis=1);curl=np.stack([D[:,1,2]-D[:,2,1],D[:,2,0]-D[:,0,2],D[:,0,1]-D[:,1,0]],axis=1);ls=np.sum(curl*M.p,axis=1);vals={'legacy':M.frozen_vert(u),'gauss':M.scalar_vert(u) if hasattr(M,'scalar_vert') else M.vert(u),'least_squares':ls};
 if hasattr(M,'vector_vert'):vals['vector']=M.vector_vert(u)
 if hasattr(M,'raw_vert'):vals['raw_unprojected']=M.raw_vert(u)
 he,ue,be,pve=M.ref1[:4];zi=pve*he-M.f
 diag={}
 for k,fn in [('local',M.vert),('scalar',getattr(M,'scalar_vert',M.vert))]:
  z0=fn(ue);dz=fn(u-ue);d0=z0-zi
  adj=M.rhs(he,ue,be)[1]-M.rhs(he,ue,be,'no_relative_vorticity')[1]
  diag[k]=dict(exact_state_curl_error=float(b.rms(d0,A)/b.rms(zi,A)),evolved_velocity_curl_error=float(b.rms(dz,A)/b.rms(zi,A)),cross_correlation=float(np.sum(A*d0*dz)/np.sqrt(np.sum(A*d0*d0)*np.sum(A*dz*dz))),gradient_free_force_error=float(b.rms(adj+zi[:,None]*np.cross(M.p,ue),A)))
 r['error_decomposition']=diag
 r['graph_roughness_diagnostic']=evolved(M,h,u)
 r['pv_estimators']={k:float(b.rms((z+M.f)/h-exact,A)/b.rms(exact,A)) for k,z in vals.items()};r['curl_geometry']=M.curl_geometry_diag;r['pressure_geometry']=M.diag;r['vector_geometry']=getattr(M,'vector_diag',None)
 qp=fast(M.p).T;hp=qp[0];up=qp[1:].T;up-=np.sum(up*M.p,axis=1)[:,None]*M.p
 r['raw_mean_vs_point_height_relative']=float(b.rms(h-hp,A)/b.rms(hp-np.dot(A,hp)/A.sum(),A));r['raw_mean_vs_point_velocity_relative']=float(b.rms(u-up,A)/b.rms(up,A));r['reference_mean_vs_point_height_m']=float(b.rms(M.ref1[0]-hp,A));r['reference_mean_vs_point_velocity_m_s']=float(b.rms(M.ref1[1]-up,A));r['reference_mean_diag']=Mean.reference_diag
 if hasattr(M,'pv_stats'):r['pv_transport']=M.pv_stats
 if hasattr(M,'null_diag'):r['null_geometry']=dict(**M.null_diag,projection_max_residual=M.proj_max_residual,projection_max_change=M.proj_max_change,projection_calls=M.proj_calls,cache_hits=getattr(M,'cache_hits',0),solve_calls=getattr(M,'solve_calls',M.proj_calls))
r.update(candidate=candidate,radius_m=radius,level=lev,cells=len(m['A']),nmult=nmult,control=control,horizon=2,representation='cell-average h and projected Cartesian mean velocity; PV circulation / mean h; raw point comparator separate')
tag=f'{name}-{lev}-{radius}-{candidate}-{nmult}-{control or "normal"}';cost=dict(candidate=candidate,geometry_cpu_s=gtime,setup_cpu_s=Mean.setup,full_run_cpu_s=time.process_time()-start,wall_s=time.perf_counter()-wall,projection_solve_cpu_s=getattr(M,'solve_cpu',None) if r.get('completed') else None,geometry_cache=getattr(M,'geometry_cache',None) if r.get('completed') else None,local_circulation_cache=getattr(M,'local_circulation_cache',None) if r.get('completed') else None,local_face_cache=getattr(M,'local_face_cache',None) if r.get('completed') else None,rss_before_bytes=before,rss_setup_bytes=Mean.rss_setup,peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024)
(P/f'NUM-{tag}.json').write_text(json.dumps(r,indent=2)+'\n');(P/f'COST-{tag}.json').write_text(json.dumps(cost,indent=2)+'\n');print(tag,r.get('height_relative'),r.get('velocity_relative'),r.get('pv_relative'),r.get('raw_mean_vs_point_height_relative'),cost['full_run_cpu_s'],cost['peak_rss_bytes'],flush=True)
