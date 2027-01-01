"""Warm-cloud/rain finite-volume candidate (fixed geometry and background pressure).
Liquid-only saturation, conversion, accretion, evaporation, sedimentation,
conservative transfer of water and liquid enthalpy + potential at every face.
Not a full hydrodynamic atmospheric model."""
import numpy as np
from r08_hydrostatic import G,CPD,CPV,CPL,RD,RV,LOFF,saturation_pressure
EPS=RD/RV
def sat(T,p):
 e=saturation_pressure(T);return EPS*e/(p-e)
def temperature(md,V,C,R,H):
 return (H-LOFF*V)/(CPD*md+CPV*V+CPL*(C+R))
def h_from_T(md,V,C,R,T):
 return (CPD*md+CPV*V+CPL*(C+R))*T+LOFF*V
def equilibrium(md,W,R,H,p):
 """V+C equilibrium, R separate. Fixed H. Array solve, no water loss."""
 lo=np.full_like(md,250.);hi=np.full_like(md,340.)
 def evalT(t):
  vv=np.minimum(W,md*sat(t,p));return h_from_T(md,vv,W-vv,R,t),vv
 hl,_=evalT(lo);hh,_=evalT(hi)
 if np.any((H<hl)|(H>hh)):raise ValueError('warm bracket')
 for _ in range(44):
  mid=(lo+hi)/2;h,_=evalT(mid);a=h<H;lo=np.where(a,mid,lo);hi=np.where(a,hi,mid)
 t=(lo+hi)/2;h,v=evalT(t)
 return v,W-v,t
def fixture(n,case):
 dz=2400/n;z=(np.arange(n)+.5)*dz;T=300-.006*z;p=100000*np.exp(-z/8500)
 shape=np.exp(-.5*((z-1600)/220)**2);env=.92 if 'humid' in case else .25 if 'dry' in case else .5
 if case.startswith('cloud'):
  # vapor saturates in common seed-cloud region; below cloud varies, matched water seed.
  rh=env+(1-env)*np.minimum(1,shape*12);qv=rh*sat(T,p);qc=.003*shape;qr=np.zeros(n)
 elif case.startswith('rain'):
  qv=env*sat(T,p);qc=np.zeros(n);qr=.0025*shape
 elif case=='supersat':
  qv=(.6+.75*shape)*sat(T,p);qc=qr=np.zeros(n)
 else:
  qv=.5*sat(T,p);qc=qr=np.zeros(n)
 e=p*qv/(EPS+qv);rho=(p-e)/(RD*T);md=rho*dz
 V=md*qv;C=md*qc;R=md*qr;H=h_from_T(md,V,C,R,T)
 return dict(z=z,dz=dz,p=p,rho=rho,md=md,V=V.copy(),C=C.copy(),R=R.copy(),H=H.copy(),T=T.copy())
def terminal(rho,qr,base):
 return 36.34*np.maximum(.001*rho*qr,0.)**.1364*np.sqrt(base/rho)
def rain_evap_rate(rho,qr,qv,qs,p):
 rcgs=.001*rho;x=rcgs*qr
 return ((1.6+124.9*x**.2046)*x**.525)/(2.55e8/(p*qs)+5.4e5)*np.maximum(qs-qv,0.)/(rcgs*qs)
def simulate(n,case,dtcap=5.,duration=1800.,disable_evap=False,disable_sed=False,sed_scheme="donor"):
 f=fixture(n,case);z,dz,p,rho,md=[f[k] for k in ['z','dz','p','rho','md']]
 V,C,R,H=[f[k].copy() for k in ['V','C','R','H']]
 initial_water=float(np.sum(V+C+R));initial_energy=float(np.sum(H+G*z*(V+C+R)))
 gt=0.;ge=0.;t=0.;maxw=0.;maxe=0.;minmass=1e99;maxcfl=0.;steps=0
 ledger=dict(cond=0.,cloud_evap=0.,auto=0.,accr=0.,rain_evap=0.,fall_heat=0.)
 history=[];nextout=0.
 profile=[]
 def record():
  temp=temperature(md,V,C,R,H);history.append([t,float(V.sum()),float(C.sum()),float(R.sum()),gt,float(ledger['rain_evap']),float(temp[0]),float(maxcfl)])
  profile.append(np.stack([V/md,C/md,R/md,temp]))
 record();nextout=60.
 while t<duration-1e-10:
  # Saturation at fixed total water and enthalpy, retaining cloud.
  T=temperature(md,V,C,R,H);qs=sat(T,p)
  need=(V/md>qs+1e-12)|((C>1e-12)&(V/md<qs-1e-12))
  if np.any(need):
   old=V[need].copy();v,c,_=equilibrium(md[need],V[need]+C[need],R[need],H[need],p[need]);V[need]=v;C[need]=c
   ledger['cond']+=float(np.maximum(old-v,0).sum());ledger['cloud_evap']+=float(np.maximum(v-old,0).sum())
  # Bound dt initially by velocity estimate including conversion potential.
  # All cloud could in principle convert; this is a safe upper bound.
  vtmax=0. if disable_sed else float(np.max(terminal(rho,(R+C)/md*(2. if sed_scheme=="TVD" else 1.),rho[0])))
  dt=min(dtcap,duration-t,.45*dz/max(vtmax,1e-12),nextout-t if nextout>t+1e-9 else dtcap)
  if dt<=1e-12:raise RuntimeError('zero dt')
  auto=np.maximum(C-md*.001,0.)*(-np.expm1(-.001*dt));C-=auto;R+=auto;ledger['auto']+=float(auto.sum())
  accr=C*(-np.expm1(-2.2*(R/md)**.875*dt));C-=accr;R+=accr;ledger['accr']+=float(accr.sum())
  T=temperature(md,V,C,R,H);qs=sat(T,p)
  if not disable_evap:
   mask=(R>1e-12)&(V/md<qs-1e-12)&(C<1e-10)
   if np.any(mask):
    # Equilibrium cap includes all available rain while cloud is absent.
    target,_,_=equilibrium(md[mask],V[mask]+R[mask],np.zeros(np.sum(mask)),H[mask],p[mask])
    raw=rain_evap_rate(rho[mask],R[mask]/md[mask],V[mask]/md[mask],qs[mask],p[mask])*md[mask]*dt
    amt=np.minimum(np.minimum(raw,R[mask]),np.maximum(target-V[mask],0.))
    V[mask]+=amt;R[mask]-=amt;ledger['rain_evap']+=float(amt.sum())
  if not disable_sed:
   if sed_scheme=="donor":
    T=temperature(md,V,C,R,H);v=terminal(rho,R/md,rho[0]);cf=v*dt/dz
    maxcfl=max(maxcfl,float(np.max(cf)));out=cf*R
    if np.max(cf)>.450000001:raise RuntimeError('rain CFL')
    # Transfer by donor rain enthalpy: gravitational drop thermalizes in lower receiving cell.
    en=CPL*T*out;R-=out;H-=en
    R[:-1]+=out[1:];H[:-1]+=en[1:]+G*dz*out[1:]
    ledger['fall_heat']+=float(G*dz*out[1:].sum()+G*z[0]*out[0])
    gt+=float(out[0]);ge+=float(en[0]+G*z[0]*out[0])
   elif sed_scheme=="TVD":
    def stage(Ri,Hi):
     q=Ri/md;past=np.r_[q[0],q[:-1]];future=np.r_[q[1:],0.];dl=q-past;dr=future-q
     slope=np.where(dl*dr>0,np.sign(dl)*np.minimum(np.minimum(2*abs(dl),2*abs(dr)),.5*abs(dl+dr)),0.)
     qface=np.maximum(q-.5*slope,0.);vel=terminal(rho,qface,rho[0]);cf=vel*dt/dz
     if np.max(cf)>.450000001:raise RuntimeError('TVD sedimentation CFL')
     massout=np.minimum(Ri,cf*md*qface)
     temp=temperature(md,V,C,Ri,Hi);en=CPL*temp*massout
     rn=Ri-massout;hn=Hi-en;rn[:-1]+=massout[1:];hn[:-1]+=en[1:]+G*dz*massout[1:]
     return rn,hn,float(massout[0]),float(en[0]+G*z[0]*massout[0]),float(G*dz*massout[1:].sum()+G*z[0]*massout[0]),float(np.max(cf))
    a=stage(R,H);b=stage(a[0],a[1]);R=.5*(R+b[0]);H=.5*(H+b[1]);gt+=.5*(a[2]+b[2]);ge+=.5*(a[3]+b[3]);ledger['fall_heat']+=.5*(a[4]+b[4]);maxcfl=max(maxcfl,a[5],b[5])
   else:raise ValueError('unknown sedimentation scheme')
  W=float(np.sum(V+C+R)+gt);E=float(np.sum(H+G*z*(V+C+R))+ge)
  maxw=max(maxw,abs(W-initial_water)/max(initial_water,1e-30));maxe=max(maxe,abs(E-initial_energy)/initial_energy)
  minmass=min(minmass,float(min(V.min(),C.min(),R.min())))
  if minmass<-1e-10 or not np.all(np.isfinite(H)):raise RuntimeError('negative or nonfinite')
  t+=dt;steps+=1
  if t>=nextout-1e-8:record();nextout+=60.
 if history[-1][0]<duration-1e-8:record()
 T=temperature(md,V,C,R,H)
 out=dict(case=case,n=n,dtcap=dtcap,steps=steps,initial_water=initial_water,ground_rain_kgm2=gt,ground_energy_Jm2=ge,final_vapor_kgm2=float(V.sum()),final_cloud_kgm2=float(C.sum()),final_rain_kgm2=float(R.sum()),water_relmax=maxw,energy_relmax=maxe,min_mass=minmass,max_cfl=maxcfl,lower_temp_change_K=float(T[0]-f['T'][0]),**ledger,disable_evap=disable_evap,disable_sed=disable_sed,sed_scheme=sed_scheme)
 return out,np.array(history),np.array(profile)
