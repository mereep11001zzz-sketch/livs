"""Independent algebraic identity, sign, and local tendency constraints on randomized states."""
import json,sys
from pathlib import Path
import numpy as np
from run import geometry
from krylov_pv import KrylovPV,KrylovToroidal
from precondition_pv import DiagonalPV,ThreeDirection
from exact_pv import ExactOne,ExactTwo
from gradient_augmented import GradientModes,GradientModes2
from rotational_reconstruction import RotationalModes,RotationalModes3
from gradient_replacement import GradientReplacement
from product_transport import ReducedPV,ProductPVStep
from geometry_cache import install
from local_geometry_cache import install as install_local
install();install_local()
import base_r04 as b
P=Path(__file__).parent;l=int(sys.argv[1]);R=1250000;cand=sys.argv[2] if len(sys.argv)>2 else "R19B";M={"R19B":ReducedPV,"R19A":ProductPVStep,"R21K":KrylovPV,"R21T":KrylovToroidal,"R22D":DiagonalPV,"R22T":ThreeDirection,"R23E":ExactOne,"R23K":ExactTwo,"R24G":GradientModes,"R24H":GradientModes2,"R25T":RotationalModes,"R25C":RotationalModes3,"R25P":GradientReplacement,"R26P":GradientReplacement}[cand](geometry(l,R),40/R);A=M.A;rng=np.random.default_rng(5428);p=M.p
u=rng.standard_normal(p.shape);u-=np.sum(u*p,axis=1)[:,None]*p;q=rng.standard_normal(len(p));v=rng.standard_normal(p.shape);v-=np.sum(v*p,axis=1)[:,None]*p
lhs=A*q*M.vert(u);adj=M.curl_adjoint_area(q);rhs=A*np.sum(adj*u,axis=1);scale=np.sum(abs(lhs)+abs(rhs));err=float(abs(lhs.sum()-rhs.sum())/scale);negative=float(abs(lhs.sum()+rhs.sum())/scale)
lin=M.vert(u+2*v)-M.vert(u)-2*M.vert(v);lin_rel=float(np.linalg.norm(lin)/(np.linalg.norm(M.vert(u))+2*np.linalg.norm(M.vert(v))))
h=3000+100*rng.standard_normal(len(p));u*=15;bot=45*rng.standard_normal(len(p));dh,du=M.rhs(h,u,bot)
z=M.vert(u);q=(z+M.f)/h;grad=M.curl_adjoint_area(q);dx=A*np.sum(grad*du,axis=1);dy=-.5*A*q*q*dh;energy1=A*(b.g*(h+bot)+.5*np.sum(u*u,axis=1))*dh;energy2=A*h*np.sum(u*du,axis=1)
# Independent actual flux tendency evaluation after the analytic one-step linear update.
flux=M.conservative_flux(h,u) if hasattr(M,"conservative_flux") else M.L*np.sum((M.F@(h[:,None]*u))*M.n,axis=1);target=-(M.B@M.target_flux(h,u,z,flux))/A;diff=M.vert(du)-target
measure=float(np.sqrt(np.sum(A*diff*diff))/np.sqrt(np.sum(A*target*target)));record=M.pv_stats['local_step_error_after_max']
r=dict(candidate=cand,level=l,cells=len(p),adjoint_relative=err,adjoint_sign_negative=negative,linear_projection_relative=lin_rel,energy_relative=float(abs(energy1.sum()+energy2.sum())/np.sum(abs(energy1)+abs(energy2))),enstrophy_relative=float(abs(dx.sum()+dy.sum())/np.sum(abs(dx)+abs(dy))),mass_relative=float(abs(np.dot(A,dh))/np.dot(A,abs(dh))),independent_flux_tendency_relative=measure,analytic_update_flux_tendency_relative=record,analytic_update_relative_difference=abs(measure-record)/max(measure,1e-30),pv_stats=M.pv_stats)
(P/f'PV-OPERATOR-{l}-{cand}.json').write_text(json.dumps(r,indent=2)+'\n');print(r,flush=True)
