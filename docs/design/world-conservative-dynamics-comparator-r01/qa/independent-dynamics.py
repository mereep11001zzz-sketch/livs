#!/usr/bin/env python3
"""Independent tests of root solver. Separate small planar dynamics and prescribed spherical mass only."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--solver',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
spec=importlib.util.spec_from_file_location('w117root',a.solver);S=importlib.util.module_from_spec(spec);spec.loader.exec_module(S)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
G=S.G;C=S.C;C2=S.C2;dx=25000.;dy=25000.;H,W=24,48;yy,xx=np.mgrid[0:H,0:W];p0=S.P0
def stats(U,V):
 vals=[]
 for z0,z1 in [(U[0],V[0]),(U[3],V[3]),(U[0]-U[3],V[0]-V[3])]:
  vals.append(float(abs(z1.sum()-z0.sum())/max(abs(z0.sum()),1e-30)))
 return vals
def dflux(U,phi,j):
 # reconstruct independent local mass and vapor Rusanov flux from formula, no solver face_flux call
 B=np.roll(U,-1,axis=j+1);ph=np.roll(phi,-1,axis=j);phf=np.maximum(phi,ph)
 A=U*np.exp(-(phf-phi)/C2)[None];B=B*np.exp(-(phf-ph)/C2)[None]
 u=A[j+1]/A[0] if j==1 else A[2]/A[0] # j is spatial grid axis; x =1, y=0
 un=1 if j==1 else 2
 ua=A[un]/A[0];ub=B[un]/B[0];speed=np.maximum(abs(ua),abs(ub))+C
 return tuple(.5*(A[k]*ua+B[k]*ub)-.5*speed*(B[k]-A[k]) for k in [0,3])
def advance(U,phi,n=None,end=None,factor=1.,force=0.):
 V=U.copy();t=0.;nstep=0;mr=qr=0.;mins=float(V[0].min());minq=float(V[3].min());maxq=float((V[3]/V[0]).max());dr=stats(U,V);maxCFL=0.;max_step_res=0.;min_dry=float((V[0]-V[3]).min())
 while (n is not None and nstep<n) or (end is not None and t<end-1e-9):
  dt=S.max_dt(V,dx,dy)*factor
  if end is not None:dt=min(dt,end-t)
  if dt<1e-10:break
  # Rotation half-step independently: mass unchanged, rotate momentum for flux ledger.
  A=V.copy();c=np.cos(force*dt/2);s=np.sin(force*dt/2);A[1]=c*V[1]+s*V[2];A[2]=-s*V[1]+c*V[2]
  fx=dflux(A,phi,1);fy=dflux(A,phi,0)
  N,r=S.step(V,phi,dx,dy,dt,f=force)
  for k,kk in [(0,0),(3,1)]:
   pred=V[k]-dt/dx*(fx[kk]-np.roll(fx[kk],1,axis=1))-dt/dy*(fy[kk]-np.roll(fy[kk],1,axis=0))
   max_step_res=max(max_step_res,float(np.max(abs(N[k]-pred))))
  maxCFL=max(maxCFL,float(dt*((np.max(abs(V[1]/V[0]))+C)/dx+(np.max(abs(V[2]/V[0]))+C)/dy)))
  dr=[max(a,b) for a,b in zip(dr,stats(U,N))]
  mins=min(mins,float(N[0].min()));minq=min(minq,float(N[3].min()));min_dry=min(min_dry,float((N[0]-N[3]).min()));maxq=max(maxq,float((N[3]/N[0]).max()))
  V=N;t+=dt;nstep+=1
 return V,{'steps':nstep,'seconds':t,'max_rel_air_vapor_dry':dr,'max_independent_face_balance_residual_kg_m2':max_step_res,'min_air_kg_m2':mins,'min_vapor_kg_m2':minq,'min_dry_kg_m2':min_dry,'max_q':maxq,'CFL_max':maxCFL}
tests={};flat=np.zeros((H,W));m0=np.full((H,W),p0/G)
for k,phi in [('flat_rest',flat),('terrain_hydrostatic_rest',G*(4250+4250*np.sin(xx*2*np.pi/W)*np.cos(yy*2*np.pi/H)))]:
 m=m0 if k=='flat_rest' else m0*np.exp(-phi/C2);U=S.state(m,q=.009);V,r=advance(U,phi,n=80)
 r.update(relative_mass_field_change=float(np.max(abs(V[0]-U[0])/U[0])),velocity_max_m_s=float(np.hypot(V[1]/V[0],V[2]/V[0]).max()),pressure_change_max_Pa=float(np.abs(G*(V[0]-U[0])).max()))
 tests[k]=dict(pass_=r['relative_mass_field_change']<=1e-12 and r['velocity_max_m_s']<=1e-9 and r['pressure_change_max_Pa']<1e-7,metrics=r)
# pressure-gradient first step analytical gradient from initial zero velocity, opposite perturbation.
base=.01*np.sin(2*np.pi*xx/W);grad_reports=[]
for sign in [-1,1]:
 U=S.state(m0*(1+sign*base),q=.004);dt=S.max_dt(U,dx,dy)*.2;V,r=S.step(U,flat,dx,dy,dt)
 pred=-C2*(np.roll(U[0],-1,axis=1)-np.roll(U[0],1,axis=1))/(2*dx);actual=V[1]/dt
 err=float(np.max(abs(pred-actual)));norm=max(float(np.max(abs(pred))),1e-30)
 nonzero=float(np.max(abs(actual)));grad_reports.append(dict(sign=sign,analytical_momentum_acceleration_error=err,relative=err/norm,max_acceleration_nonzero=nonzero,sign_match=bool(np.all(np.sign(pred[abs(pred)>1e-8])==np.sign(actual[abs(pred)>1e-8]))),momentum_tendency=actual))
sym=float(np.max(abs(grad_reports[0]['momentum_tendency']+grad_reports[1]['momentum_tendency'])))
for t in grad_reports:t.pop('momentum_tendency')
tests['signed_pressure_gradient']=dict(pass_=all(q['relative']<1e-11 and q['max_acceleration_nonzero']>0 and q['sign_match'] for q in grad_reports) and sym<1e-8,metrics=grad_reports,reversal_error=sym)
# variable mass/velocity + variable q pulse.
U=S.state(m0*(1+.016*np.sin(xx*2*np.pi/W)*np.cos(yy*2*np.pi/H)),u=7*np.sin(yy*2*np.pi/H),v=4*np.cos(xx*2*np.pi/W),q=.003+.009*(xx>=W//2));V,r=advance(U,flat,n=160)
r.update(q_min_final=float((V[3]/V[0]).min()),q_max_final=float((V[3]/V[0]).max()),momentum_rel_change=[float(abs(V[i].sum()-U[i].sum())/(m0.sum()*C)) for i in [1,2]])
tests['variable_air_vapor_conservation']=dict(pass_=max(r['max_rel_air_vapor_dry'])<=1e-12 and r['max_independent_face_balance_residual_kg_m2']<=1e-8 and min(r['min_air_kg_m2'],r['min_vapor_kg_m2'],r['min_dry_kg_m2'])>=0 and r['CFL_max']<=.4*(1+1e-12) and r['q_min_final']>=.003-1e-12 and r['q_max_final']<=.012+1e-12 and max(r['momentum_rel_change'])<1e-11,metrics=r)
U=S.state(m0*(1+.016*np.sin(xx*2*np.pi/W)*np.cos(yy*2*np.pi/H)),u=7.,v=3.,q=.017);V,r=advance(U,flat,n=80);qerr=float(np.max(abs(V[3]/V[0]-.017)))
tests['constant_q_nonuniform_mass']=dict(pass_=qerr<=1e-12,metrics=r,max_q_error=qerr,mass_evolved=float(np.max(abs(V[0]-U[0]))))
# Dry zero vapor no artificial vapor introduced.
U=S.state(m0*(1+.01*np.sin(xx*2*np.pi/W)),u=4.,q=0.);V,r=advance(U,flat,n=40);tests['zero_water']=dict(pass_=np.count_nonzero(V[3])==0 and r['min_vapor_kg_m2']==0,metrics=r)
# Planar seam cyclic equivariance; pulse near last column.
U=S.state(m0*(1+.012*np.cos(xx*2*np.pi/W)),u=9.,q=.002+.01*(xx==W-1));V,r=advance(U,flat,n=40);Us=np.roll(U,7,axis=2);Vs,_=advance(Us,flat,n=40);diff=float(np.max(abs(Vs-np.roll(V,7,axis=2))));tests['planar_periodic_seam']=dict(pass_=diff<=1e-8,cyclic_shift_error=diff)
# excessive CFL rejection / normal step.
cfl=False
try:S.step(U,flat,dx,dy,S.max_dt(U,dx,dy)*1.01)
except ValueError:cfl=True
tests['CFL_reject']=dict(pass_=cfl,excess_1p01_rejected=cfl)
# Smooth pressure disturbance, same grid / same physical end, compare normalized fields not only vapor.
U=S.state(m0*(1+.001*np.sin(xx*2*np.pi/W)*np.cos(yy*2*np.pi/H)),u=.3*np.sin(xx*2*np.pi/W),v=.2*np.sin(yy*2*np.pi/H),q=.004+.001*np.cos(xx*2*np.pi/W))
vs=[];rs=[]
for f in [.8,.4,.2]:
 V,r=advance(U,flat,end=1000.,factor=f);vs.append(V);rs.append(r)
sc=np.array([m0[0,0],m0[0,0]*C,m0[0,0]*C,m0[0,0]*.005])[:,None,None]
errs=[float(np.mean(abs((vs[i]-vs[i+1])/sc))) for i in [0,1]]
tests['temporal_convergence']=dict(pass_=errs[1]<errs[0] or max(errs)<1e-13,dt_factor=[.8,.4,.2],L1_normalized_error_between_adjacent_solutions=errs,observed_order=float(np.log2(errs[0]/errs[1])) if min(errs)>0 else None,metrics=rs)
# Spherical finite volume mass and tracer on actual equal-area cell lengths, poles closed.
h,w=26,52;lat=np.arcsin(np.linspace(-1,1,h+1));el=S.R*np.diff(lat)[:,None];nl=S.R*np.cos(lat)[:,None]*2*np.pi/w;nl[[0,-1]]=0.;area=4*np.pi*S.R**2/(h*w)
def ss_advance(m,vap,u,v,steps):
 oldm=m.copy();oldq=vap.copy();aerr=verr=0.;cflmax=0.;pfluxmax=0.;total_div=0.;massmin=float(m.min());vapmin=float(vap.min());drymin=float((m-vap).min());totrel=np.zeros(3)
 for k in range(steps):
  ue=u*el;vn=v*nl;vn[[0,-1]]=0.;md=np.where(ue>=0,m,np.roll(m,-1,1));qd=np.where(ue>=0,vap/m,np.roll(vap/m,-1,1));fe=ue*md;te=fe*qd
  fn=np.zeros((h+1,w));tn=fn.copy();fn[1:-1]=vn[1:-1]*np.where(vn[1:-1]>=0,m[:-1],m[1:]);qv=vap/m;tn[1:-1]=fn[1:-1]*np.where(vn[1:-1]>=0,qv[:-1],qv[1:])
  out=(np.maximum(ue,0)+np.maximum(-np.roll(ue,1,1),0)+np.maximum(vn[1:],0)+np.maximum(-vn[:-1],0))/area
  dt=.31/max(out.max(),1e-15);N,Z,r=S.sphere_step(m,vap,u,v,dt)
  dm=dt/area*(fe-np.roll(fe,1,1)+fn[1:]-fn[:-1]);dw=dt/area*(te-np.roll(te,1,1)+tn[1:]-tn[:-1]);aerr=max(aerr,float(np.max(abs(N-m+dm))));verr=max(verr,float(np.max(abs(Z-vap+dw))));total_div=max(total_div,float(abs((fe-np.roll(fe,1,1)+fn[1:]-fn[:-1]).sum())));pfluxmax=max(pfluxmax,float(r['north_south_pole_flux']));cflmax=max(cflmax,float(dt*out.max()));massmin=min(massmin,float(N.min()));vapmin=min(vapmin,float(Z.min()));drymin=min(drymin,float((N-Z).min()))
  for i,(old,new) in enumerate([(oldm,N),(oldq,Z),(oldm-oldq,N-Z)]):totrel[i]=max(totrel[i],abs((new.sum()-old.sum())/old.sum()))
  m,vap=N,Z
 return m,vap,{'max_relative_air_vapor_dry_delta':totrel.tolist(),'max_local_mass_residual_kg_m2':aerr,'max_local_vapor_residual_kg_m2':verr,'CFL_max':cflmax,'pole_flux_kg_s':pfluxmax,'global_flux_divergence_kg_s_abs':total_div,'min_air':massmin,'min_vapor':vapmin,'min_dry':drymin}
for cv in [False,True]:
 u,v=S.sphere_flow(h,w,convergent=cv);v=v.copy();v[0]=123.;v[-1]=-456. # polar boundary face is physically closed even with synthetic face velocity
 m=np.full((h,w),m0[0,0]);q0=.011;vap=m*q0;N,Z,r=ss_advance(m,vap,u,v,60);qerr=float(np.max(abs(Z/N-q0)));ev=float(np.max(abs(N-m)/m))
 tests['sphere_convergent' if cv else 'sphere_divergence_free']=dict(pass_=max(r['max_relative_air_vapor_dry_delta'])<=1e-12 and qerr<=1e-12 and r['pole_flux_kg_s']==0 and r['CFL_max']<=.4 and (ev>1e-3 if cv else ev<=1e-12),metrics=r,max_uniform_q_error=qerr,max_relative_mass_evolution=ev)
# sphere seam cyclic shift of flow and tracer pulse, compare equal area physically identical rotation in longitude.
u,v=S.sphere_flow(h,w,convergent=True);m=np.full((h,w),m0[0,0]);vap=m*(.002+.012*(np.arange(w)[None,:]==w-1))
N,Z,r=ss_advance(m,vap,u,v,30);Nr,Zr,rr=ss_advance(np.roll(m,5,1),np.roll(vap,5,1),np.roll(u,5,1),np.roll(v,5,1),30)
errm=float(np.max(abs(Nr-np.roll(N,5,1))));errq=float(np.max(abs(Zr-np.roll(Z,5,1))))
tests['sphere_seam']=dict(pass_=errm<1e-8 and errq<1e-10,max_mass_shift_error=errm,max_vapor_shift_error=errq,metrics=r)
reject=False
try:S.sphere_step(m,vap,u,v,1e9)
except ValueError:reject=True
tests['sphere_CFL_reject']=dict(pass_=reject)
# Local Coriolis separately, not global momentum.
C0=S.state(m0,u=12.,v=-7.,q=.009);f=.0001;R0=S.rotate(C0,2*np.pi/f,f);ce=float(np.max(abs(R0-C0)));tests['local_coriolis_period']=dict(pass_=ce<1e-8,period_abs_error=ce)
rep={'solver_sha256':sha(a.solver),'contract_sha256':sha(a.out.parent/'dynamics-acceptance.md'),'scope':'Independent planar finite-volume integrated column checks and spherical prescribed flow mass/tracer only. No spherical momentum, vertical air layers, prognostic energy, cloud phase changes, pressure/temperature observations. Global physical dynamics and climate not accepted. Independent direct formula reconstructs flux for per-step mass and vapor check.','tests':tests,'tests_passed':sum(t['pass_'] for t in tests.values()),'test_count':len(tests),'all_pass':all(t['pass_'] for t in tests.values())}
a.out.write_text(json.dumps(rep,indent=2)+'\n')
for k,v in tests.items():print(k,v['pass_'],str(v)[:450])
