"""R12 fixed mass-pivot sectional microphysics. Two phases, exact mass+number
remapping. Liquid and ice size bins share mass pivots, not diameter. Candidate
collision/fragmentation/growth coefficients, not calibrated. Unresolved overflow
retained in a distinct mass/number reservoir; never silently clipped.
"""
import json,math,numpy as np
from scipy.special import roots_genlaguerre,gamma
from numba import njit
from mixed_column import fixture,F,K,G,TR,CPD,CPV,CPL,CPI,IOFF,LOFF,LF,EPS,RD,RV,ent,temp,cp,sat,vapor_transfer
P=json.load(open('GATES-FROZEN.json'))
MIN=np.pi/6*1000*P['min_liquid_diameter_m']**3
MAX=np.pi/6*100*P['max_snow_diameter_m']**3
MRAIN=np.pi/6*1000*P['cloud_rain_D_m']**3
MSNOW=np.pi/6*100*P['ice_snow_D_m_at_density100']**3
@njit
def deposit(out,ov,n,m,p):
 # mass interpolation preserves first two moments; below smallest pivot,
 # the zero-mass end represents disappearance, not untracked water.
 if n<=0 or m<=0:return n
 if m>p[-1]:
  ov[0]+=n*m;ov[1]+=n
  return 0.
 if m<p[0]:
  nn=n*m/p[0];out[0]+=nn;return n-nn
 j=np.searchsorted(p,m)
 if j==0:out[0]+=n;return 0.
 if j==len(p):out[-1]+=n;return 0.
 q=(m-p[j-1])/(p[j]-p[j-1]);out[j-1]+=n*(1-q);out[j]+=n*q
 return 0.
def setup(B):
 m=np.geomspace(MIN,MAX,B);D=np.zeros((2,B));D[0]=np.cbrt(6*m/(np.pi*1000))
 # Density varies continuously around snow cutoff; not a prognostic rime fraction.
 frac=1/(1+(m/MSNOW)**-2)
 ri=917*(1-frac)+100*frac;D[1]=np.cbrt(6*m/(np.pi*ri))
 V=np.zeros_like(D)
 V[0]=np.where(m<MRAIN,np.minimum(.25,1000*G*D[0]**2/(18*1.8e-5)),841.9*D[0]**.8)
 V[1]=(1-frac)*np.minimum(1.,200*D[1]**.7)+frac*11.72*D[1]**.41
 return m,D,V
@njit
def group_mass(N,m,ov,v):
 z=N.shape[1];B=len(m);w=np.zeros((5,z));w[0]=v
 for k in range(z):
  for j in range(B):
   w[1 if m[j]<MRAIN else 2,k]+=N[0,k,j]*m[j]
   w[3 if m[j]<MSNOW else 4,k]+=N[1,k,j]*m[j]
  w[2,k]+=ov[0,k,0];w[4,k]+=ov[1,k,0]
 return w
def seed(f,m,D,shape='gamma'):
 z=len(f['md']);N=np.zeros((2,z,len(m)));ov=np.zeros((2,z,2))
 W=f['w'];T=f['T'];dz=f['dz']
 for j in range(1,5):
  phase=0 if j<3 else 1
  for k in range(z):
   q=W[j,k]
   if q<=0:continue
   if j==1:count=P['activation_ccn_m3']*dz;alpha=12.
   elif j==3:count=P['seed_ice_m3']*dz;alpha=4.
   else:
    rho=1000. if j==2 else 100.;n0=8e6 if j==2 else 2e6*np.clip(np.exp(.12*(TR-T[k])),1,1e11/2e6)
    L=(q/(dz*np.pi*rho*n0))**.25;count=n0*L*dz;alpha=1.
   if shape=='bounded' and j in (2,4):
    # Finite-support exponential candidate: solve number-weighted mean
    # mass on [Dmin,Dmax] with the original q and N. No clipping or
    # deletion of the unbounded tail; explicitly changed spectrum.
    from scipy.special import roots_legendre
    from scipy.optimize import brentq
    u,aa=roots_legendre(48);u=(u+1)/2;aa=aa/2
    rhoj=1000. if j==2 else 100.
    dmin=(6*m[0]/(np.pi*rhoj))**(1/3);dmax=(6*m[-1]/(np.pi*rhoj))**(1/3)
    target=q/count
    # Thin trace with expected mass smaller than lower endpoint: the
    # zero-mass nuclei/lowest-bin closure is tracked, not a clipped particle.
    if target<=m[0]:
     deposit(N[phase,k],ov[phase,k],count,target,m)
    else:
     def samples(s):
      return dmin-s*np.log1p(-u*(-np.expm1(-(dmax-dmin)/s)))
     def mean(s):
      return np.dot(aa,np.pi/6*rhoj*samples(s)**3)
     lo=dmin*1e-8;hi=dmax*1e5
     if target>=mean(hi):
      # Cannot realize given mean in proposed bounded exponential.
      # Keep unsupported original mean in explicit overflow state.
      ov[phase,k,0]+=q;ov[phase,k,1]+=count
     else:
      ss=brentq(lambda x:(mean(x)-target)/target,lo,hi,xtol=1e-16,rtol=1e-12)
      masses=np.pi/6*rhoj*samples(ss)**3
      # numerical root mass residual must be tiny, never rescale D.
      assert abs(np.dot(aa,masses)-target)/target<1e-8
      for nn,mm in zip(count*aa,masses):deposit(N[phase,k],ov[phase,k],nn,mm,m)
   elif shape=='mono' and j in (1,3):
    deposit(N[phase,k],ov[phase,k],count,q/count,m)
   else:
    x,a=roots_genlaguerre(20,alpha-1);a=a/gamma(alpha)
    # preserve total phase mass exactly (quadrature of cubic moment)
    mass=q/count*x**3/np.dot(a,x**3)
    for nn,mm in zip(count*a,mass):deposit(N[phase,k],ov[phase,k],nn,mm,m)
 return N,ov
@njit
def growth_apply(N,ov,m,D,phase,mask,delta,ledger,cross_trace=None):
 # Delta is actual per-cell vapor transfer kg/m2. Weight by diffusional length D,
 # evaporation limits particle loss, fixed-pivot maps final mass to two bins.
 B=len(m)
 for k in range(N.shape[1]):
  a=delta[k]
  if a==0:continue
  xx=N[phase,k].copy();weight=0.;avail=0.
  for j in range(B):
   if mask[j]:
    weight+=xx[j]*D[phase,j];avail+=xx[j]*m[j]
  if weight<=0:continue
  scale=a/weight
  if a<0:
   # Piecewise-linear exact root of sum n min(m,lambda D). The
   # ordered pivots have strictly increasing m/D. No iterative 55x sweep.
   target=min(-a,avail);remaining=weight;spent=0.;prev=0.;alpha=0.
   for j in range(B):
    if not mask[j] or xx[j]<=0:continue
    limit=m[j]/D[phase,j]
    inc=(limit-prev)*remaining
    if target<=spent+inc or remaining<=0:
     alpha=prev+(target-spent)/remaining if remaining>0 else prev
     break
    spent+=inc;remaining-=xx[j]*D[phase,j];prev=limit;alpha=prev
   scale=-alpha
  for j in range(B):
   if mask[j] and xx[j]>0:
    N[phase,k,j]-=xx[j]
    mm=max(0.,m[j]+scale*D[phase,j])
    if cross_trace is not None and xx[j]>0 and mm>m[-1]:
     cross_trace[0]+=xx[j]*mm;cross_trace[1]+=xx[j]
     if cross_trace[2]==0:cross_trace[2:10]=np.array([1.,float(k),float(phase),float(phase),float(j),-1.,mm,xx[j]])
    ledger[1]+=deposit(N[phase,k],ov[phase,k],xx[j],mm,m)
@njit
def coag(N,ov,m,D,V,rhoair,T,md,w,dt,dz,mode,ledger,breakup=True,ice_breakup=False,constant_kernel=-1.,forced_fragment=-1.,cross_trace=None):
 # Snapshot rates evaluated simultaneously. Per-bin positivity limiter
 # reduces competing pair events together; diagnostics preserve discarded propensity.
 B=len(m);n=N.shape[1]
 for k in range(n):
  old=N[:,k,:].copy()
  if old.sum()==0:continue
  dr=np.zeros((2,B));ev=np.zeros((2,2,B,B));crossmass=0.
  rr=np.sqrt(1.225/rhoair[k])
  for q in range(2):
   for r in range(q,2):
    if q!=r and (T[k]>=TR or mode==1):continue
    if q==r and mode==2:continue
    for i in range(B):
     if old[q,i]<=0:continue
     start=i if q==r else 0
     for j in range(start,B):
      if old[r,j]<=0:continue
      vi=V[q,i]*rr;vj=V[r,j]*rr
      spread=.2*max(vi,vj) if q==r else 0.
      rel=np.sqrt((vi-vj)**2+spread**2)
      E=.5 if q==0 else .3
      if q!=r:E=.5
      C=np.pi/4*(D[q,i]+D[r,j])**2*rel*E
      if constant_kernel>=0:C=constant_kernel
      e=C*old[q,i]*old[r,j]*dt/dz
      if q==r and i==j:e*=.5
      ev[q,r,i,j]=e;dr[q,i]+=e;dr[r,j]+=e
      if q!=r:crossmass+=e*m[i]
  scale=np.ones((2,B))
  for q in range(2):
   for i in range(B):
    if dr[q,i]>0:scale[q,i]=min(1.,.2*old[q,i]/dr[q,i])
  # Cold thermal limit shared by every riming collision.
  Ctotal=CPD*md[k]+CPV*w[0,k]+CPL*(w[1,k]+w[2,k])+CPI*(w[3,k]+w[4,k])
  rimscale=1. if crossmass<=0 else min(1.,max(TR-T[k],0.)*Ctotal/(LF*crossmass))
  for q in range(2):
   for r in range(q,2):
    for i in range(B):
     for j in range(i if q==r else 0,B):
      raw=ev[q,r,i,j]
      if raw<=0:continue
      e=raw*min(scale[q,i],scale[r,j])
      if q!=r:e*=rimscale
      ledger[8]+=raw-e
      if e<=0:continue
      N[q,k,i]-=e;N[r,k,j]-=e
      phase=r;mm=m[i]+m[j];frag=0.
      if q==r:
       vrel=abs(V[q,i]-V[r,j])*rr
       if q==0 and breakup:
        we=1000*vrel*vrel*min(D[q,i],D[r,j])/.072
        frag=min(1.,max(0.,(we-12.)/24.))
       if q==1 and ice_breakup:frag=min(.2,max(0.,.2*(vrel-1.5)/1.5))
      if forced_fragment>=0 and q==r:frag=forced_fragment
      # Pair -> one collector OR pair -> three equal fragments (explicit sensitivity).
      ncol=e*(1-frag);nfrag=3*e*frag
      ledger[2]+=ncol;ledger[3]+=e*frag
      if cross_trace is not None and ncol>0 and mm>m[-1]:
       cross_trace[0]+=ncol*mm;cross_trace[1]+=ncol
       if cross_trace[2]==0:
        cross_trace[2:10]=np.array([1.,float(k),float(q),float(r),float(i),float(j),mm,ncol])
      ledger[1]+=deposit(N[phase,k],ov[phase,k],ncol,mm,m)
      ledger[1]+=deposit(N[phase,k],ov[phase,k],nfrag,mm/3,m)
      if q!=r:ledger[4]+=e*m[i]
      elif q==0: ledger[5]+=e
      else:ledger[6]+=e
      if q==r and frag>0:ledger[7]+=e*frag*mm
@njit
def phasechange(N,m,T,md,w,dt,ledger):
 for k in range(N.shape[1]):
  fr=(1-np.exp(-dt/10.)) if T[k]<235.15 else 0.
  if fr>0:
   for j in range(len(m)):
    a=N[0,k,j]*fr;N[0,k,j]-=a;N[1,k,j]+=a;ledger[9]+=a*m[j]
  elif T[k]>TR:
   cap=CPD*md[k]+CPV*w[0,k]+CPL*(w[1,k]+w[2,k])+CPI*(w[3,k]+w[4,k])
   solid=0.
   for j in range(len(m)):solid+=N[1,k,j]*m[j]
   frac=min(1-np.exp(-dt*(T[k]-TR)/180.),max(T[k]-TR,0)*cap/(LF*solid)) if solid>0 else 0.
   for j in range(len(m)):
    a=N[1,k,j]*frac;N[1,k,j]-=a;N[0,k,j]+=a;ledger[10]+=a*m[j]
def vapor_step(N,ov,m,D,f,v,H,dt,ledger,diffusion=True,cross_trace=None):
 md,p,dz=f['md'],f['p'],f['dz']
 # Activation only when liquid supersaturates and there are no cloud droplets.
 w=group_mass(N,m,ov,v);T=temp(md,w,H);target=v-md*sat(T,p,False)
 active=(N[0][:,m<MRAIN].sum(1)<=0)&(target>0)
 embryo=np.pi/6*1000*1e-6**3
 for k in np.nonzero(active)[0]:
  a=min(target[k],P['activation_ccn_m3']*dz*embryo)
  if a>0:
   count=a/embryo;ledger[0]+=count;ledger[1]+=deposit(N[0,k],ov[0,k],count,embryo,m);v[k]-=a
 for j,phase,mask,tau in [(1,0,m<MRAIN,20.),(3,1,m<MSNOW,90.),(4,1,m>=MSNOW,240.),(2,0,m>=MRAIN,120.)]:
  w=group_mass(N,m,ov,v);T=temp(md,w,H);pre=w.copy()
  proposed=vapor_transfer(md,w,H,p,j,tau,dt,False)
  pop=N[phase][:,mask];amount=(pop*m[mask]).sum(1)
  proposed=np.clip(proposed,-amount,v)
  if diffusion:
   # Diffusion-limited envelope, 4πr Dv Δrho * thermal factor. Uses
   # background pressure/density from R10, no fitted global relaxation.
   delta_rho=f['rho']*(v/md-sat(T,p,phase==1))
   bound=2*np.pi*P['diffusivity_m2_s']*P['diffusional_thermal_factor']*delta_rho*dt*(pop*D[phase,mask]).sum(1)
   proposed=np.where(proposed>0,np.minimum(proposed,np.maximum(bound,0.)),np.maximum(proposed,np.minimum(bound,0.)))
  proposed=np.where(pop.sum(1)>0,proposed,0.)
  growth_apply(N,ov,m,D,phase,mask,proposed,ledger,cross_trace)
  v-=proposed;ledger[11]+=np.maximum(proposed,0).sum();ledger[12]+=np.maximum(-proposed,0).sum()
def simulate(case,n,B,dtcap,mode=0,breakup=True,ice_breakup=False,shape='gamma',diffusion=True):
 traces=[];f=fixture(n,case);m,D,V=setup(B);N,ov=seed(f,m,D,shape)
 md,z,dz=f['md'],f['z'],f['dz'];v=f['w'][0].copy();H=f['H'].copy()
 initialW=f['w'].sum();w=group_mass(N,m,ov,v);initialN=N.sum()+ov[:,:,1].sum();initialE=(H+G*z*w.sum(0)).sum()
 assert abs(w.sum()-initialW)<1e-10,(case,B,w.sum(),initialW)
 ground=np.zeros((2,B));eg=0.;t=0.;out=[];hist=[];ledger=np.zeros(13)
 maxW=maxE=maxN=0.;completed=True;reason=None;nextout=60.;steps=0
 vfall=V[:,None,:]*np.sqrt(1.225/f['rho'])[None,:,None]
 def record():
  out.append(N.copy());hist.append([t,*group_mass(N,m,ov,v).sum(1),*(ground*m).sum(1),ground.sum(),ov[:,:,0].sum(),temp(md,group_mass(N,m,ov,v),H)[0],*ledger])
 record()
 while t<1800-1e-9:
  # Only occupied bins determine time step; after growth/aggregation substep fall.
  dt=min(dtcap,1800-t,nextout-t)
  oldov=ov[:,:,0].copy()
  beforeN=N.copy()
  ct=np.zeros(10);vapor_step(N,ov,m,D,f,v,H,dt,ledger,diffusion,ct)
  if ov[:,:,0].sum()>oldov.sum() and not any(x['operator']=='vapor' for x in traces):
   traces.append(dict(trace('vapor',t,oldov,ov,beforeN,m),parents=ct.tolist()))
  w=group_mass(N,m,ov,v);T=temp(md,w,H);phasechange(N,m,T,md,w,dt,ledger)
  w=group_mass(N,m,ov,v);T=temp(md,w,H)
  oldov=ov[:,:,0].copy()
  beforeN=N.copy()
  ct=np.zeros(10)
  if mode!=3:coag(N,ov,m,D,V,f['rho'],T,md,w,dt,dz,mode,ledger,breakup,ice_breakup,cross_trace=ct)
  if ov[:,:,0].sum()>oldov.sum() and not any(x['operator']=='collision' for x in traces):
   traces.append(dict(trace('collision',t,oldov,ov,beforeN,m),parents=ct.tolist()))
  sub=max(1,int(np.ceil(np.max(np.where(N>0,vfall,0.))*dt/dz/.4)))
  for _ in range(sub):
   w=group_mass(N,m,ov,v);T=temp(md,w,H);a=N*vfall*(dt/sub/dz);dm=a*m[None,None,:]
   en=(dm[0].sum(1)*CPL*T+dm[1].sum(1)*(CPI*T+IOFF));H-=en
   H[:-1]+=en[1:]+G*dz*dm[:,1:,:].sum((0,2))
   ground+=a[:,0,:];eg+=en[0]+G*z[0]*dm[:,0,:].sum()
   N-=a;N[:,:-1,:]+=a[:,1:,:]
  t+=dt;steps+=1;w=group_mass(N,m,ov,v)
  totalw=w.sum()+(ground*m).sum();E=(H+G*z*w.sum(0)).sum()+eg
  # 2->1 coalescence subtracts one; 2->3 break adds one per collision;
  # activation, dissolution and unresolved counts are tracked.
  actualN=N.sum()+ov[:,:,1].sum()+ground.sum();expect=initialN+ledger[0]-ledger[1]-ledger[2]+ledger[3]
  maxW=max(maxW,abs(totalw-initialW)/initialW);maxE=max(maxE,abs(E-initialE)/abs(initialE));maxN=max(maxN,abs(actualN-expect)/max(initialN+ledger[0],1.))
  if N.min()<-1e-8 or v.min()<-1e-12 or not np.isfinite(N).all():raise RuntimeError((case,n,B,t,N.min(),v.min()))
  if ov[:,:,0].sum()>P['overflow_mass_relative_max']*initialW:
   completed=False;reason='out-of-domain unresolved mass above threshold';record();break
  if t>=nextout-1e-9:record();nextout+=60
 row=dict(case=case,n=n,B=B,dtcap=dtcap,mode=mode,breakup=breakup,ice_breakup=ice_breakup,shape=shape,diffusion=diffusion,completed=completed,reason=reason,time_s=t,steps=steps,ground_total=float((ground*m).sum()),ground_liquid=float((ground[0]*m).sum()),ground_ice=float((ground[1]*m).sum()),ground_number=float(ground.sum()),initial_water=float(initialW),initial_number=float(initialN),water_relative=float(maxW),energy_relative=float(maxE),number_relative=float(maxN),overflow_kg=float(ov[:,:,0].sum()),overflow_number=float(ov[:,:,1].sum()),ledger=ledger.tolist())
 row['trace']=traces
 return row,np.array(out),np.array(hist),ground,m,D,N,ov

def trace(operator,t,oldov,ov,beforeN,m):
 d=ov[:,:,0]-oldov
 ph,k=np.unravel_index(d.argmax(),d.shape)
 return dict(operator=operator,start_s=t,phase=int(ph),cell=int(k),excess_kg=float(d.sum()),cell_excess_kg=float(d[ph,k]),pre_top_number=float(beforeN[ph,k,-1]),pre_top_mass=float(beforeN[ph,k,-1]*m[-1]),pre_occupied_bins=np.flatnonzero(beforeN[ph,k]).tolist())
