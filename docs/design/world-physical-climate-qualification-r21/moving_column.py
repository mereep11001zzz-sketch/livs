"""R16 bounded multi-cohort extension of R15 moving-mean column.
within-interval variance discarded on mixing; explicit convergence tests.
Same R10/R12 fixture, pressure, dry-air mass, latent enthalpy & water PE.
All arrays [phase,cell,interval, (count,mass,rime mass,rime volume)] (m^-2,kg/m2,kg/m2,m3/m2).
"""
import json,math,numpy as np
from scipy.special import roots_genlaguerre,gamma,roots_legendre
from scipy.optimize import brentq
from numba import njit
from sectional import setup,MIN,MAX,MRAIN,MSNOW,P
from mixed_column import fixture,F,K,G,TR,CPD,CPV,CPL,CPI,IOFF,LOFF,LF,EPS,RD,RV,ent,temp,cp,sat,vapor_transfer
from pathlib import Path
from joint_vapor import solve
from collision_budget import budget,kadd
from sweep_budget import continuous_events
from representative import insert_two
from batch_moments import push,finish
from vapor_physics import growth_coefficient,evolved_mass,implicit_mass,saturation_ratio
TABLE=json.load(open('yang-geometry.json'))
@njit
def add(x,ov,n,m,r,vol,b,discard):
 if n<=0:return
 if m<=0:
  discard[0]+=n;return
 if m>MAX*(1+1e-14):
  ov[0]+=n;ov[1]+=n*m;ov[2]+=n*r;ov[3]+=n*vol
  return
 # Preserve machine-scale contributions rather than divide subnormal moments.
 if n<1e-200 and max(n*m,n*r,n*vol)<1e-200:
  ov[4]+=n;ov[5]+=n*m;ov[6]+=n*r;ov[7]+=n*vol
  return
 j=np.searchsorted(b,m)
 if j>=len(b):j=len(b)-1
 K=len(x)//len(b);start=j*K;end=start+K
 incoming=np.array([n,n*m,n*r,n*vol])
 if K==1:
  x[start]+=incoming;return
 if len(ov)>8 and K==2:
  if insert_two(x[start:end],incoming,ov):return
  # only invalid closure path: retain extensive state for failure audit via old merge
 # The population of each interval retains up to K independent actual means.
 # Choose closest positive-mass pair (in logarithmic mass), preserve all
 # four extensive budgets. Do not split a monodisperse cohort.
 empty=-1;lm=math.log(m);closest=-1;best=math.inf
 for i in range(start,end):
  if x[i,0]<=0:
   if empty<0:empty=i
   continue
  mm=x[i,1]/x[i,0]
  if mm<=0:continue
  dist=abs(math.log(mm)-lm)
  if dist<best:best=dist;closest=i
 if closest>=0 and best<1e-13:
  x[closest]+=incoming;return
 if empty>=0:x[empty]=incoming;return
 pi=-1;pj=-1
 for i in range(start,end):
  mi=x[i,1]/x[i,0]
  if mi<=0:continue
  li=math.log(mi)
  for jj in range(i+1,end):
   mj=x[jj,1]/x[jj,0]
   if mj<=0:continue
   dist=abs(li-math.log(mj))
   if dist<best:best=dist;pi=i;pj=jj
 if pi>=0:
  x[pi]+=x[pj];x[pj]=incoming
 elif closest>=0:x[closest]+=incoming
 else:
  # This must remain observable as invalid rather than silently overwritten.
  x[start]+=incoming

@njit
def deposit(x,ov,n,m,r,vol,b,discard,acc):
 if len(ov)!=55 or n<=0 or m<=0 or m>MAX*(1+1e-14) or (n<1e-200 and max(n*m,n*r,n*vol)<1e-200):
  add(x,ov,n,m,r,vol,b,discard);return
 j=np.searchsorted(b,m)
 if j>=len(b):j=len(b)-1
 push(acc[j],n,m,r,vol,b[j])

def edges(B):
 p,*_=setup(B)
 # Final upper endpoint MAX; add exact cloud/rain and ice/snow division edges.
 # Threshold inserts increase actual bin count by <=2, recorded in results.
 b=np.unique(np.r_[np.sqrt(p[:-1]*p[1:]),MRAIN,MSNOW,MAX])
 return b
def seed(f,B,shape,K=1,representation=0):
 p,*_=setup(B);b=edges(B);X=np.zeros((2,len(f['md']),len(b)*K,4));ov=np.zeros((2,len(f['md']),55 if representation==2 else 54 if representation else 8));discard=np.zeros(1)
 W,T,dz=f['w'],f['T'],f['dz'];u,aa=roots_legendre(48);u=(u+1)/2;aa=aa/2
 for j in range(1,5):
  phase=0 if j<3 else 1
  for k in range(len(T)):
   q=W[j,k]
   if q<=0:continue
   if j==1:count=P['activation_ccn_m3']*dz;alpha=12.
   elif j==3:count=P['seed_ice_m3']*dz;alpha=4.
   else:
    rho=1000. if j==2 else 100.;n0=8e6 if j==2 else 2e6*np.clip(np.exp(.12*(TR-T[k])),1,1e11/2e6)
    L=(q/(dz*np.pi*rho*n0))**.25;count=n0*L*dz;alpha=1.
   if shape=='bounded' and j in (2,4):
    rhoj=1000. if j==2 else 100.;dmin=(6*p[0]/(np.pi*rhoj))**(1/3);dmax=(6*p[-1]/(np.pi*rhoj))**(1/3);target=q/count
    if target<=p[0]:add(X[phase,k],ov[phase,k],count,target,0.,0.,b,discard)
    else:
     def samples(s):return dmin-s*np.log1p(-u*(-np.expm1(-(dmax-dmin)/s)))
     def mean(s):return np.dot(aa,np.pi/6*rhoj*samples(s)**3)
     lo=dmin*1e-8;hi=dmax*1e5
     if target>=mean(hi):ov[phase,k,0]+=count;ov[phase,k,1]+=q
     else:
      ss=brentq(lambda x:(mean(x)-target)/target,lo,hi,xtol=1e-16,rtol=1e-12)
      masses=np.pi/6*rhoj*samples(ss)**3
      assert abs(np.dot(aa,masses)-target)/target<1e-8
      for nn,mm in zip(count*aa,masses):add(X[phase,k],ov[phase,k],nn,mm,0.,0.,b,discard)
   else:
    a,ww=roots_genlaguerre(20,alpha-1);ww=ww/gamma(alpha);m=q/count*a**3/np.dot(ww,a**3)
    for nn,mm in zip(count*ww,m):add(X[phase,k],ov[phase,k],nn,mm,0.,0.,b,discard)
 return X,ov,b
@njit
def cleanup_zero(X,ov,L):
 # Machine trace reservoir; preserve all representable components.
 # Quantities are absolute per m² and tiny compared to all physical gates.
 # Never move a meaningful amount or change the upper physical mass limit.
 for q in range(2):
  for k in range(X.shape[1]):
   for j in range(X.shape[2]):
    n,m,r,v=X[q,k,j]
    if 0<max(n,m,r,v)<1e-200 and n>=0 and m>=0 and r>=0 and v>=0:
     ov[q,k,4:8]+=X[q,k,j];X[q,k,j]=0.
    elif (n<=0 and m>0) or (m==0 and (n>0 or r>0 or v>0)):
     # Inconsistent state cannot be used for dynamics. Record numerical
     # residual only if every component is already negligible absolutely.
     # This bound is NOT a dry-particle lower limit; valid states stay live.
     if n>=0 and m>=0 and r>=0 and v>=0 and max(n,m,r,v)<1e-30:
      ov[q,k,4:8]+=X[q,k,j];X[q,k,j]=0.
     else:return False
 return True
@njit
def group(X,ov,v):
 w=np.zeros((5,X.shape[1]));w[0]=v
 for q in range(2):
  for k in range(X.shape[1]):
   for j in range(X.shape[2]):
    n,m,_,_=X[q,k,j]
    if n<=0:continue
    c=MRAIN if q==0 else MSNOW
    w[1+2*q+(1 if m/n>=c else 0),k]+=m
   w[2+2*q,k]+=ov[q,k,1]+ov[q,k,5]
 return w
@njit
def proxy(m,q):
 if q==0:
  d=(6*m/(np.pi*1000))**(1/3)
  v=min(.25,1000*G*d*d/(18*1.8e-5)) if m<MRAIN else 841.9*d**.8
 else:
  ratio=m/MSNOW;f=ratio*ratio/(1+ratio*ratio);rho=917*(1-f)+100*f
  d=(6*m/(np.pi*rho))**(1/3);v=(1-f)*min(1.,200*d**.7)+f*11.72*d**.41
 return d,v
@njit
def shape_interp(m,tm,td,ta):
 i=np.searchsorted(tm,m)
 if i==0:return td[0],ta[0]
 if i==len(tm):return td[-1],ta[-1]
 f=(np.log(m)-np.log(tm[i-1]))/(np.log(tm[i])-np.log(tm[i-1]))
 return np.exp(np.log(td[i-1])+f*(np.log(td[i])-np.log(td[i-1]))),np.exp(np.log(ta[i-1])+f*(np.log(ta[i])-np.log(ta[i-1])))
@njit
def geo(n,m,r,vol,q,T,p,rhoair,mode,tm,td,ta):
 mm=m/n;rr=r/n;vv=vol/n;dry=mm-rr;d,v=proxy(mm,q)
 if mode==0 or q==0:return d,v*np.sqrt(1.225/rhoair),np.pi*d*d/4,False
 # dry ice geometric support; explicit fallback (not a reference qualification).
 outside=False
 if dry<=0:d0=0.;ar0=1.
 elif dry<tm[0] or dry>tm[-1]:
  d0,_=proxy(dry,1);ar0=1.;outside=True
 else:
  d0,a=shape_interp(dry,tm,td,ta);ar0=a/(np.pi*d0*d0/4)
 V0=np.pi/6*d0**3;envelope=max(V0,dry/917+vv)
 d=(6*envelope/np.pi)**(1/3);f=min(1.,vv/max(V0-dry/917,1e-60));ar=ar0+(1-ar0)*f
 # HW10 same reference relation, local density and viscosity.
 mu=1.72e-5*393/(T+120)*(T/273.)**1.5;rho=p/(287.05*T)
 best=8*rho*mm*G/(np.pi*mu**2*np.sqrt(ar));y=4*np.sqrt(best/.35)/64;z=y/(np.sqrt(1+y)+1)
 v=16*z*z*mu/(rho*d)
 return d,v,np.pi*d*d/4*ar,outside
@njit
def geometry(X,T,p,rho,mode,tm,td,ta):
 D=np.zeros(X.shape[:3]);V=D.copy();A=D.copy();outside=0.;low=0.;solid=0.
 for q in range(2):
  for k in range(X.shape[1]):
   for j in range(X.shape[2]):
    n,m,r,vol=X[q,k,j]
    if n<=0 or m<=0:continue
    d,v,a,u=geo(n,m,r,vol,q,T[k],p[k],rho[k],mode,tm,td,ta);D[q,k,j]=d;V[q,k,j]=v;A[q,k,j]=a
    if u:outside+=m
    if m/n<MIN:low+=m
    if q==1:solid+=m
 return D,V,A,outside,low,solid
@njit
def grow(X,ov,b,D,q,large,delta,ledger):
 B=X.shape[2];actual=np.zeros(X.shape[1])
 for k in range(X.shape[1]):
  a=delta[k]
  if a==0:continue
  old=X[q,k].copy();mask=np.zeros(B,np.bool_);wt=0.;avail=0.
  cut=MRAIN if q==0 else MSNOW
  for j in range(B):
   n,m,r,v=old[j]
   if n>0 and m>0 and D[q,k,j]>0 and (m/n>=cut)==large:mask[j]=True;wt+=n*D[q,k,j];avail+=m
  if wt<=0:continue
  scale=a/wt;complete=a<=-avail
  if a<0:
   target=min(-a,avail)
   # monotone root valid even if shape makes m/D nonmonotone; 55 binary steps.
   lo=0.;hi=0.
   for j in range(B):
    if mask[j]:hi=max(hi,(old[j,1]/old[j,0])/D[q,k,j])
   for it in range(55):
    mid=(lo+hi)/2;s=0.
    for j in range(B):
     if mask[j]:s+=min(old[j,1],old[j,0]*D[q,k,j]*mid)
    if s<target:lo=mid
    else:hi=mid
   scale=-(lo+hi)/2
  # Gather all source bins first. Interleaved add/remove loses tiny but
  # representable output when it lands in an occupied source bin which is
  # subsequently subtracted. It can leave count, mass or rime inconsistent.
  for j in range(B):
   if mask[j]:X[q,k,j]=0.
  for j in range(B):
   if not mask[j]:continue
   n,m,r,v=old[j]
   if complete:nm=0.
   else:
    # Per-particle update avoids forming a subnormal n*D intermediate
    # and avoids cancellation when m/n is the smaller-scale quantity.
    nm=n*max(0.,m/n+D[q,k,j]*scale)
   nr,nv=r,v
   if nm<m:
    frac=nm/m;nr*=frac;nv*=frac;ledger[8]+=r-nr;ledger[9]+=v-nv
   # vapor deposition is dry ice (no new rime)
   actual[k]+=nm-m
   add(X[q,k],ov[q,k],n,nm/n,nr/n,nv/n,b,ledger[1:2])
 return actual
@njit
def physical_grow(X,ov,b,D,V,q,large,dt,md,w,H,p,T,choice,L,diag):
 actual=np.zeros(X.shape[1]);B=X.shape[2];ice=q==1
 cut=MRAIN if q==0 else MSNOW
 for k in range(X.shape[1]):
  old=X[q,k].copy();mask=np.zeros(B,np.bool_);ms=np.zeros(B);coef=np.zeros(B)
  S0=saturation_ratio(w[0,k],md[k],T[k],p[k],ice)
  if abs(S0)<1e-14:continue
  ev=p[k]*w[0,k]/(EPS*md[k]+w[0,k])
  for j in range(B):
   n,m,r,vol=old[j]
   if n<=0 or m<=0 or D[q,k,j]<=0:continue
   mm=m/n
   if large>=0 and (mm>=cut)!=large:continue
   mask[j]=True;ms[j]=mm
   coef[j]=growth_coefficient(mm,D[q,k,j],V[q,k,j],T[k],p[k],ev,ice,choice)
  if not np.any(mask):continue
  S,width=implicit_mass(old,mask,ms,coef,dt,S0,w[0,k],md[k],H[k],w[1,k]+w[2,k],w[3,k]+w[4,k],p[k],ice)
  diag[0]+=1
  diag[1]=max(diag[1],width)
  for j in range(B):
   if mask[j]:X[q,k,j]=0.
  for j in range(B):
   if not mask[j]:continue
   n,m,r,vol=old[j];nm=n*evolved_mass(ms[j],coef[j],dt,S)
   nr=r;nv=vol
   if nm<m:
    frac=nm/m;nr*=frac;nv*=frac;L[8]+=r-nr;L[9]+=vol-nv
   actual[k]+=nm-m
   if nm==0:diag[2]+=n
   add(X[q,k],ov[q,k],n,nm/n,nr/n,nv/n,b,L[1:2])
  vp=w[0,k]-actual[k]
  c=w[1,k]+w[2,k]+(0. if ice else actual[k]);i=w[3,k]+w[4,k]+(actual[k] if ice else 0.)
  te=(H[k]-LOFF*vp-IOFF*i)/(CPD*md[k]+CPV*vp+CPL*c+CPI*i)
  se=saturation_ratio(vp,md[k],te,p[k],ice)
  if S0*se<0.:diag[3]=max(diag[3],abs(se))
  diag[4]=max(diag[4],abs(se-S))
 return actual
@njit
def joint_grow(X,ov,b,D,V,dt,md,w,H,p,T,choice,L,diagnostics,jointstats):
 actual=np.zeros(X.shape[1])
 for k in range(X.shape[1]):
  old=X[:,k].copy();a=np.zeros(old.shape[:2]);active=False
  ev=p[k]*w[0,k]/(EPS*md[k]+w[0,k])
  for q in range(2):
   for j in range(old.shape[1]):
    n,m,r,vol=old[q,j]
    if n>0 and m>0:
     active=True;a[q,j]=growth_coefficient(m/n,D[q,k,j],V[q,k,j],T[k],p[k],ev,q==1,choice)
  if not active:continue
  fixed=np.array([ov[0,k,1]+ov[0,k,5],ov[1,k,1]+ov[1,k,5]])
  v1,t1,ok,it,res=solve(old,a,dt,w[0,k],T[k],md[k],p[k],H[k],fixed)
  jointstats[0]+=1;jointstats[1]=max(jointstats[1],it);jointstats[2]=max(jointstats[2],res)
  if not ok:jointstats[3]+=1;return actual,False
  e=p[k]*v1/(EPS*md[k]+v1);X[:,k]=0.
  for q in range(2):
   S=saturation_ratio(v1,md[k],t1,p[k],q==1)
   for j in range(old.shape[1]):
    n,m,r,vol=old[q,j]
    if n<=0 or m<=0:continue
    nm=n*evolved_mass(m/n,a[q,j],dt,S);nr=r;nv=vol
    if nm<m:
     frac=nm/m;nr*=frac;nv*=frac;L[8]+=r-nr;L[9]+=vol-nv
    dm=nm-m;actual[k]+=dm
    diagnostics[1+2*q,7]+=max(dm,0.);diagnostics[1+2*q,8]+=max(-dm,0.)
    if nm==0:diagnostics[1+2*q,2]+=n
    add(X[q,k],ov[q,k],n,nm/n,nr/n,nv/n,b,L[1:2])
  jointstats[4]=max(jointstats[4],abs(w[0,k]-actual[k]-v1)/max(w[0,k]+old[:,:,1].sum(),1e-30))
 return actual,True
@njit
def drop_density(T,D,v):
 Ri=max(1.,min(12.,.5e6*D*v/max(.001,TR-T)))
 return 1000*(.051+.114*Ri-.0055*Ri*Ri) if Ri<=8 else 611+72.25*(Ri-8)
@njit
def phase(X,ov,b,T,md,w,dt,L):
 for k in range(X.shape[1]):
  fr=1-np.exp(-dt/10) if T[k]<235.15 else 0.
  if fr>0:
   old=X[0,k].copy()
   for j in range(X.shape[2]):
    n,m,r,v=old[j]
    if n<=0:continue
    X[0,k,j]-=old[j]*fr
    # frozen water is dry compact ice as material; no observed habit. 
    add(X[1,k],ov[1,k],n*fr,m/n,0.,0.,b,L[1:2]);L[10]+=m*fr
  elif T[k]>TR:
   cap=CPD*md[k]+CPV*w[0,k]+CPL*(w[1,k]+w[2,k])+CPI*(w[3,k]+w[4,k]);solid=X[1,k,:,1].sum()
   f=min(1-np.exp(-dt*(T[k]-TR)/180.),max(T[k]-TR,0)*cap/(LF*solid)) if solid>0 else 0.
   old=X[1,k].copy()
   for j in range(X.shape[2]):
    n,m,r,v=old[j]
    if n<=0:continue
    X[1,k,j]-=old[j]*f;add(X[0,k],ov[0,k],n*f,m/n,0.,0.,b,L[1:2])
    L[11]+=m*f;L[8]+=r*f;L[9]+=v*f
@njit
def collisions_legacy(X,ov,b,D,V,T,md,w,dt,dz,mode,L,collision_mode=0):
 B=X.shape[2]
 for k in range(X.shape[1]):
  old=X[:,k].copy()
  dr=np.zeros((2,B));ev=np.zeros((2,2,B,B));cross=0.
  for q in range(2):
   for r in range(q,2):
    if q!=r and (T[k]>=TR or collision_mode==1):continue
    if q==r and collision_mode==2:continue
    for i in range(B):
     ni=old[q,i,0]
     if ni<=0 or old[q,i,1]<=0:continue
     for j in range(i if q==r else 0,B):
      nj=old[r,j,0]
      if nj<=0 or old[r,j,1]<=0:continue
      vi=V[q,k,i];vj=V[r,k,j];spread=.2*max(vi,vj) if q==r else 0.
      rel=np.sqrt((vi-vj)**2+spread*spread);E=.5 if q==0 else .3
      if q!=r:E=.5
      rate=np.pi/4*(D[q,k,i]+D[r,k,j])**2*rel*E
      e=rate*ni*nj*dt/dz
      if q==r and i==j:e*=.5
      ev[q,r,i,j]=e;dr[q,i]+=e;dr[r,j]+=e
      if q!=r:cross+=e*old[q,i,1]/ni
  sc=np.ones((2,B))
  for q in range(2):
   for i in range(B):
    if dr[q,i]>0:sc[q,i]=min(1.,.2*old[q,i,0]/dr[q,i])
  ct=CPD*md[k]+CPV*w[0,k]+CPL*(w[1,k]+w[2,k])+CPI*(w[3,k]+w[4,k])
  rimscale=1. if cross<=0 else min(1.,max(TR-T[k],0)*ct/(LF*cross))
  # Gather parent depletion before any product can re-enter its interval.
  consumed=np.zeros((2,B))
  for q in range(2):
   for r in range(q,2):
    for i in range(B):
     for j in range(i if q==r else 0,B):
      raw=ev[q,r,i,j]
      if raw<=0:continue
      e=raw*min(sc[q,i],sc[r,j])
      if q!=r:e*=rimscale
      consumed[q,i]+=e;consumed[r,j]+=e
  for q in range(2):
   for i in range(B):
    if old[q,i,0]>0:X[q,k,i]=old[q,i]*(1-consumed[q,i]/old[q,i,0])
  for q in range(2):
   for r in range(q,2):
    for i in range(B):
     for j in range(i if q==r else 0,B):
      raw=ev[q,r,i,j]
      if raw<=0:continue
      e=raw*min(sc[q,i],sc[r,j])
      if q!=r:e*=rimscale
      L[12]+=raw-e
      if e<=0:continue
      a=old[q,i]/old[q,i,0];c=old[r,j]/old[r,j,0]
      m=a[1]+c[1];mr=a[2]+c[2];vr=a[3]+c[3]
      vrel=abs(V[q,k,i]-V[r,k,j]);dsmall=min(D[q,k,i],D[r,k,j])
      if q!=r:
       rho=drop_density(T[k],D[q,k,i],vrel);mr+=a[1];vr+=a[1]/rho;L[4]+=e*a[1];L[5]+=e*a[1]/rho
       add(X[1,k],ov[1,k],e,m,mr,vr,b,L[1:2]);L[2]-=e
      elif q==0:
       we=1000*vrel*vrel*dsmall/.072;f=min(1.,max(0.,(we-12)/24))
       add(X[0,k],ov[0,k],e*(1-f),m,0.,0.,b,L[1:2]);add(X[0,k],ov[0,k],3*e*f,m/3,0.,0.,b,L[1:2])
       L[2]+=e*(-1+2*f);L[13]+=e*f
      elif mode==2 and vrel>0:
       # R13 candidate chipping branch; no arbitrary 2->3 snow equal split.
       small=a if a[1]<=c[1] else c
       big=c if a[1]<=c[1] else a
       ds=D[q,k,i] if a[1]<=c[1] else D[r,k,j]
       energy=.5*a[1]*c[1]/m*vrel*vrel;cap=np.pi*ds*ds*1e6
       gamma=.5-.25*small[2]/small[1]
       expected=-cap*np.expm1(-(38600*energy/cap)**gamma)
       fm=.001*small[1];deq=(6*fm/(np.pi*917))**(1/3);work=.05*np.pi*deq*deq/2
       count=min(expected,.5*small[1]/fm,.1*energy/work)
       frac=1-count*.001
       # Uncalibrated 20% branch fraction for sensitivity; remainder aggregates.
       ec=.2*e;ea=e-ec
       add(X[1,k],ov[1,k],ea,m,mr,vr,b,L[1:2]);L[2]-=ea;L[6]+=ea
       add(X[1,k],ov[1,k],ec,small[1]*frac,small[2]*frac,small[3]*frac,b,L[1:2])
       add(X[1,k],ov[1,k],ec,big[1],big[2],big[3],b,L[1:2])
       add(X[1,k],ov[1,k],ec*count,fm,small[2]*.001,small[3]*.001,b,L[1:2])
       L[2]+=ec*count;L[14]+=ec*count;L[15]+=ec*count*work;L[16]+=ec*energy
      else:
       add(X[1,k],ov[1,k],e,m,mr,vr,b,L[1:2]);L[2]-=e;L[6]+=e
      L[3]+=e
@njit
def collisions(X,ov,b,D,V,T,md,w,dt,dz,mode,L,collision_mode=0,scheme=1,diagnostics=None):
 B=X.shape[2];comp=np.zeros(len(L));maxviol=0.;maxheat=0.
 for k in range(X.shape[1]):
  old=X[:,k].copy();acc=np.zeros((2,len(b),31)) if ov.shape[2]==55 else np.zeros((2,1,31))
  ev=np.zeros((2,2,B,B));rates=np.zeros_like(ev);sweep=np.zeros((B,B))
  for q in range(2):
   for r in range(q,2):
    if q!=r and (T[k]>=TR or collision_mode==1):continue
    if q==r and collision_mode==2:continue
    for i in range(B):
     ni=old[q,i,0]
     if ni<=0 or old[q,i,1]<=0:continue
     for j in range(i if q==r else 0,B):
      nj=old[r,j,0]
      if nj<=0 or old[r,j,1]<=0:continue
      vi=V[q,k,i];vj=V[r,k,j];spread=.2*max(vi,vj) if q==r else 0.
      rel=np.sqrt((vi-vj)**2+spread*spread);E=.5 if q==0 else .3
      if q!=r:E=.5
      rate=np.pi/4*(D[q,k,i]+D[r,k,j])**2*rel*E
      rates[q,r,i,j]=rate*dt/dz
      e=rates[q,r,i,j]*ni*nj
      if q==r and i==j:e*=.5
      if scheme in (8,9,10) and q!=r and old[q,i,1]/ni<=(.01 if scheme==8 else .001 if scheme==9 else .0001)*(old[r,j,1]/nj):
       sweep[i,j]=rates[q,r,i,j]
      else:ev[q,r,i,j]=e
  ct=CPD*md[k]+CPV*w[0,k]+CPL*(w[1,k]+w[2,k])+CPI*(w[3,k]+w[4,k])
  heat=max(TR-T[k],0)*ct/LF
  final,consumed,d,violation=budget(ev,rates,old,heat,5 if scheme in (8,9,10) else scheme)
  for q in range(2):
   for i in range(B):
    if old[q,i,0]>0:X[q,k,i]=old[q,i]*max(0.,1-consumed[q,i]/old[q,i,0])
  if scheme in (8,9,10):
   # Ordinary events have claimed their parents and heat. Frozen collector
   # geometry from stage start; surviving ice can collect many droplets.
   nl=X[0,k,:,0].copy();ni=X[1,k,:,0].copy();ml=np.zeros(B)
   for i in range(B):
    if nl[i]>0:ml[i]=X[0,k,i,1]/nl[i]
   se,rawsmall,avail,heatraw,heatused=continuous_events(nl,ni,sweep,ml,max(0.,heat-d[1,5]))
   for i in range(B):
    if nl[i]<=0:continue
    e=se[i].sum()
    if e<=0:continue
    violation=max(violation,e/nl[i]-1.)
    X[0,k,i]*=max(0.,1.-e/nl[i])
    kadd(L,comp,2,-e);kadd(L,comp,3,e)
    for j in range(B):
     if se[i,j]<=0:continue
     dm=se[i,j]*ml[i];vr=dm/drop_density(T[k],D[0,k,i],abs(V[0,k,i]-V[1,k,j]))
     X[1,k,j,1]+=dm;X[1,k,j,2]+=dm;X[1,k,j,3]+=vr
     kadd(L,comp,4,dm);kadd(L,comp,5,vr)
   finalsmall=se.sum()
   d[1,0]+=rawsmall;d[1,1]+=avail;d[1,2]+=finalsmall
   d[1,4]+=heatraw;d[1,5]+=heatused;d[1,7]=max(0.,heat-d[1,5]);d[1,8]=max(0.,d[1,5]-heat)
   # unused same-phase heat diagnostic slots keep continuous event ledger
   d[2,3]+=rawsmall;d[2,4]+=avail;d[2,5]+=finalsmall
   kadd(L,comp,12,rawsmall-finalsmall)
  if diagnostics is not None:diagnostics[k]+=d
  maxviol=max(maxviol,violation);maxheat=max(maxheat,d[1,8])
  if ov.shape[2]==55:
   for q in range(2):
    for j in range(B):
     n,m,r,vv=X[q,k,j]
     if n>0:deposit(X[q,k],ov[q,k],n,m/n,r/n,vv/n,b,L[1:2],acc[q])
   X[:,k]=0.
  for q in range(2):
   for r in range(q,2):
    for i in range(B):
     for j in range(i if q==r else 0,B):
      raw=ev[q,r,i,j]
      if raw<=0:continue
      e=final[q,r,i,j]
      kadd(L,comp,12,raw-e)
      if e<=0:continue
      a=old[q,i]/old[q,i,0];c=old[r,j]/old[r,j,0]
      m=a[1]+c[1];mr=a[2]+c[2];vr=a[3]+c[3]
      vrel=abs(V[q,k,i]-V[r,k,j]);dsmall=min(D[q,k,i],D[r,k,j])
      if q!=r:
       rho=drop_density(T[k],D[q,k,i],vrel);mr+=a[1];vr+=a[1]/rho;kadd(L,comp,4,e*a[1]);kadd(L,comp,5,e*a[1]/rho)
       deposit(X[1,k],ov[1,k],e,m,mr,vr,b,L[1:2],acc[1]);kadd(L,comp,2,(-(e)))
      elif q==0:
       we=1000*vrel*vrel*dsmall/.072;f=min(1.,max(0.,(we-12)/24))
       deposit(X[0,k],ov[0,k],e*(1-f),m,0.,0.,b,L[1:2],acc[0]);deposit(X[0,k],ov[0,k],3*e*f,m/3,0.,0.,b,L[1:2],acc[0])
       kadd(L,comp,2,e*(-1+2*f));kadd(L,comp,13,e*f)
      elif mode==2 and vrel>0:
       # R13 candidate chipping branch; no arbitrary 2->3 snow equal split.
       small=a if a[1]<=c[1] else c
       big=c if a[1]<=c[1] else a
       ds=D[q,k,i] if a[1]<=c[1] else D[r,k,j]
       energy=.5*a[1]*c[1]/m*vrel*vrel;cap=np.pi*ds*ds*1e6
       gamma=.5-.25*small[2]/small[1]
       expected=-cap*np.expm1(-(38600*energy/cap)**gamma)
       fm=.001*small[1];deq=(6*fm/(np.pi*917))**(1/3);work=.05*np.pi*deq*deq/2
       count=min(expected,.5*small[1]/fm,.1*energy/work)
       frac=1-count*.001
       # Uncalibrated 20% branch fraction for sensitivity; remainder aggregates.
       ec=.2*e;ea=e-ec
       deposit(X[1,k],ov[1,k],ea,m,mr,vr,b,L[1:2],acc[1]);kadd(L,comp,2,(-(ea)));kadd(L,comp,6,ea)
       deposit(X[1,k],ov[1,k],ec,small[1]*frac,small[2]*frac,small[3]*frac,b,L[1:2],acc[1])
       deposit(X[1,k],ov[1,k],ec,big[1],big[2],big[3],b,L[1:2],acc[1])
       deposit(X[1,k],ov[1,k],ec*count,fm,small[2]*.001,small[3]*.001,b,L[1:2],acc[1])
       kadd(L,comp,2,ec*count);kadd(L,comp,14,ec*count);kadd(L,comp,15,ec*count*work);kadd(L,comp,16,ec*energy)
      else:
       deposit(X[1,k],ov[1,k],e,m,mr,vr,b,L[1:2],acc[1]);kadd(L,comp,2,(-(e)));kadd(L,comp,6,e)
      kadd(L,comp,3,e)
  if ov.shape[2]==55:
   for q in range(2):
    for j in range(len(b)):X[q,k,j*2:j*2+2]=finish(acc[q,j],b[j],ov[q,k])
 return maxviol,maxheat
@njit
def fallout(X,V,H,T,z,dz,dt,ground,b,ov,L):
 a=X*(V*dt/dz)[:,:,:,None];dm=a[:,:,:,1];en=np.zeros(len(T))
 for k in range(len(T)):
  en[k]=dm[0,k].sum()*CPL*T[k]+dm[1,k].sum()*(CPI*T[k]+IOFF)
 H-=en;H[:-1]+=en[1:]+G*dz*dm[:,1:,:].sum(0).sum(1)
 ground+=a[:,0].sum(1)
 eground=en[0]+G*z[0]*dm[:,0].sum()
 X-=a
 if len(b)==X.shape[2]:X[:,:-1]+=a[:,1:]
 else:
  for q in range(2):
   for k in range(1,X.shape[1]):
    for j in range(X.shape[2]):
     n,m,r,vol=a[q,k,j]
     if n>0:add(X[q,k-1],ov[q,k-1],n,m/n,r/n,vol/n,b,L[1:2])
     elif m>0 or r>0 or vol>0:
      # Preserve machine orphan; meaningful orphan caught by audit separately.
      ov[q,k-1,4:8]+=a[q,k,j]

 return eground
def table(h):
 a=TABLE[h];tm=np.array(a['V_um3'])*1e-18*917;td=np.array(a['D_um'])*1e-6;ta=np.array(a['A_um2'])*1e-12
 assert np.all(np.diff(tm)>0)
 return tm,td,ta
def simulate(case,n,B,dtcap,mode=0,shape='bounded',habit='column_8elements',collision_mode=0,duration=1800.,vapor_mode=5,settle_mode=-1,cohorts=1,temporal_mode=2,collision_scheme=0,collision_dt=0.,adaptive_tol=0.,adaptive_cap=1.25,adaptive_hmin=1e-5,representation=0,progress=False):
 f=fixture(n,case);X,ov,b=seed(f,B,shape,cohorts,representation);md,z,dz,p,rho=f['md'],f['z'],f['dz'],f['p'],f['rho'];v=f['w'][0].copy();H=f['H'].copy()
 tm,td,ta=table(habit);ini=f['w'].sum();w=group(X,ov,v);initialN=X[:,:,:,0].sum()+ov[:,:,0].sum()+ov[:,:,4].sum();initialE=(H+G*z*w.sum(0)).sum();initialov=ov[:,:,1].sum()
 assert abs(w.sum()-ini)/ini<1e-10
 ground=np.zeros((2,4));L=np.zeros(17);diagnostics=np.zeros((5,9));jointstats=np.zeros(5);collision_diagnostics=np.zeros((n,3,9));collision_comp=np.zeros(17);collision_viol=np.zeros(3);collision_hist=[];eg=0.;t=0.;nextout=60.;hist=[];profs=[];maxerr=np.zeros(5);outmax=lowmax=0.;steps=0;stop=None
 closure_hist=[]
 adaptive_stats=np.zeros((n,10));adaptive_stats[:,3]=np.inf;adaptive_err=np.zeros((n,6));adaptive_next=np.full(n,adaptive_cap);adaptive_hist=[]
 def record():
  nonlocal outmax,lowmax
  w=group(X,ov,v);T=temp(md,w,H);_,_,_,out,low,solid=geometry(X,T,p,rho,mode,tm,td,ta)
  outmax=max(outmax,out/max(solid,1e-30));lowmax=max(lowmax,low/max(ini,1e-30))
  hist.append([t,*w.sum(1),*ground[:,1],ground[:,0].sum(),X[1,:,:,2].sum(),X[1,:,:,3].sum(),ov[:,:,1].sum(),out,low,solid,*L])
  profs.append(np.vstack((T,w/md,X[1,:,:,2].sum(1)/md,X[1,:,:,3].sum(1)/md)))
  collision_hist.append(collision_diagnostics.copy())
  adaptive_hist.append(adaptive_stats.copy())
  closure_hist.append(ov[:,:,8:].copy())
  if progress:print("PROGRESS",case,n,B,collision_scheme,collision_dt,t,ground[:,1].sum(),flush=True)
 record()
 if initialov>P['overflow_mass_relative_max']*ini:stop='initial unresolved mass'
 if representation and ov[:,:,30].sum()>0:stop='initial invalid closure state'
 while stop is None and t<duration-1e-9:
  dt=min(dtcap,duration-t,nextout-t)
  w=group(X,ov,v);T=temp(md,w,H)
  target=v-md*sat(T,p,False)
  for k in np.flatnonzero((w[1]<=0)&(target>0)):
   em=np.pi/6*1000*1e-18;a=min(target[k],P['activation_ccn_m3']*dz*em)
   if a>0:add(X[0,k],ov[0,k],a/em,em,0.,0.,b,L[1:2]);v[k]-=a;L[0]+=a/em
  # Phase-wide vapor solve candidate: each particle gets exactly one step
  # for vapor exchange. Liquid/ice are still sequential, not simultaneous.
  vapor_groups=[(1,0,-1,20.,1.),(3,1,-1,90.,1.)] if vapor_mode==5 else [(1,0,False,20.,1.),(3,1,False,90.,1.),(4,1,True,240.,1.),(2,0,True,120.,1.)]
  if temporal_mode==1:
   assert vapor_mode==5
   vapor_groups=[(1,0,-1,20.,.5),(3,1,-1,90.,1.),(1,0,-1,20.,.5)]
  if temporal_mode==2:
   w=group(X,ov,v);T=temp(md,w,H);D,V,A,_,_,_=geometry(X,T,p,rho,mode,tm,td,ta)
   actual,ok=joint_grow(X,ov,b,D,V,dt,md,w,H,p,T,4,L,diagnostics,jointstats)
   v-=actual;L[7]+=actual.sum();vapor_groups=[]
   if not ok:stop="joint vapor Newton failed"
   elif not cleanup_zero(X,ov,L):stop="invalid joint vapor state"
  for j,q,large,tau,fdt in vapor_groups:
   w=group(X,ov,v);T=temp(md,w,H);D,V,A,_,_,_=geometry(X,T,p,rho,mode,tm,td,ta)
   if vapor_mode==0:
    proposed=vapor_transfer(md,w.copy(),H,p,j,tau,dt,False)
    ns=X[q,:,:,0];ms=X[q,:,:,1];means=np.divide(ms,ns,out=np.zeros_like(ms),where=ns>0);mask=(means>=(MRAIN if q==0 else MSNOW))==large
    pop=ns*mask;amt=(ms*mask).sum(1);proposed=np.clip(proposed,-amt,v)
    bound=2*np.pi*P['diffusivity_m2_s']*P['diffusional_thermal_factor']*rho*(v/md-sat(T,p,q==1))*dt*(pop*D[q]).sum(1)
    proposed=np.where(proposed>0,np.minimum(proposed,np.maximum(bound,0)),np.maximum(proposed,np.minimum(bound,0)))
    proposed=np.where(pop.sum(1)>0,proposed,0)
    actual=grow(X,ov,b,D,q,large,proposed,L)
    active=(pop.sum(1)>0)&(np.abs(proposed)>0)
    diagnostics[j,5]+=np.sum(active&(np.abs(proposed)>=np.abs(bound)*(1-1e-12)))
    diagnostics[j,6]+=np.sum(active&(np.abs(proposed)<np.abs(bound)*(1-1e-12)))
   else:
    # Physical ventilation uses mode geometry/velocity; independent settling
    # sensitivity changes only transport velocity, not vapor exchange.
    actual=physical_grow(X,ov,b,D,V,q,large,dt*fdt,md,w,H,p,T,4 if vapor_mode==5 else vapor_mode,L,diagnostics[j,:5])
   v-=actual;L[7]+=actual.sum()
   diagnostics[j,7]+=np.maximum(actual,0).sum()
   diagnostics[j,8]+=np.maximum(-actual,0).sum()
   if not cleanup_zero(X,ov,L):stop="unrepresentable zero-count or zero-mass state";break
  if representation and ov[:,:,30].sum()>0:stop="invalid closure state during growth"
  if stop:record();break
  w=group(X,ov,v);T=temp(md,w,H);phase(X,ov,b,T,md,w,dt,L)
  if not cleanup_zero(X,ov,L):stop="invalid phase state";record();break
  if representation and ov[:,:,30].sum()>0:stop="invalid closure state during phase";record();break
  w=group(X,ov,v);T=temp(md,w,H);D,V,A,out,low,solid=geometry(X,T,p,rho,mode,tm,td,ta)
  if collision_mode!=3 and adaptive_tol>0:
   from adaptive_column import advance
   # Whole collision stage commits atomically; failed stage is diagnostic only.
   cand=X.copy();cov=ov.copy();cl=L.copy();cc=collision_comp.copy();cd=collision_diagnostics.copy()
   ok=advance(cand,cov,b,v,H,md,p,rho,dz,mode,tm,td,ta,collision_mode,collision_scheme-1,dt,adaptive_tol,adaptive_cap,adaptive_hmin,cl,cc,cd,adaptive_stats,adaptive_next,adaptive_err)
   if not ok:stop='adaptive collision failure at minimum step'
   elif cov[:,:,1].sum()>P['overflow_mass_relative_max']*ini:stop='collision domain overflow'
   else:X,ov,L,collision_comp,collision_diagnostics=cand,cov,cl,cc,cd
  elif collision_mode!=3:
   cs=1 if collision_dt<=0 else max(1,int(np.ceil(dt/collision_dt-1e-12)))
   for _ in range(cs):
    if _>0:
     w=group(X,ov,v);T=temp(md,w,H);D,V,A,_,_,_=geometry(X,T,p,rho,mode,tm,td,ta)
    if collision_scheme==0:
     # legacy control unchanged, diagnostics separately not recorded
     collisions_legacy(X,ov,b,D,V,T,md,w,dt/cs,dz,mode,L,collision_mode)
    elif collision_scheme==5 or collision_scheme==8:
     from adaptive_column import trial
     if collision_scheme==8:
      from rk_cohorts import ssp
      inc,dd,vv,hh,ok=ssp(X,ov,b,v,H,md,p,rho,dz,mode,tm,td,ta,collision_mode,dt/cs)
     else:inc,dd,vv,hh,ok=trial(X,ov,b,v,H,md,p,rho,dz,mode,tm,td,ta,collision_mode,4,dt/cs)
     collision_diagnostics+=dd;collision_viol[0]=max(collision_viol[0],vv);collision_viol[1]=max(collision_viol[1],hh);collision_viol[2]+=1
     for j in range(17):kadd(L,collision_comp,j,inc[j])
     if not ok:stop="invalid RK collision stage";break
    else:
     inc=np.zeros(17)
     vv,hh=collisions(X,ov,b,D,V,T,md,w,dt/cs,dz,mode,inc,collision_mode,collision_scheme-1,collision_diagnostics)
     collision_viol[0]=max(collision_viol[0],vv);collision_viol[1]=max(collision_viol[1],hh);collision_viol[2]+=1
     for j in (2,3,4,5,6,12,13,14,15,16):kadd(L,collision_comp,j,inc[j])
     L[1]+=inc[1]
     if vv>1e-12 or hh>1e-12:stop="collision budget violation";break
    if not cleanup_zero(X,ov,L):stop="invalid collision substep";break
    if representation and ov[:,:,30].sum()>0:stop="invalid closure state during collision";break
    if ov[:,:,1].sum()>P['overflow_mass_relative_max']*ini:stop="collision domain overflow";break
  if stop:record();break
  if not cleanup_zero(X,ov,L):stop="invalid collision state";record();break
  w=group(X,ov,v);T=temp(md,w,H);D,V,A,out,low,solid=geometry(X,T,p,rho,mode,tm,td,ta)
  outmax=max(outmax,out/max(solid,1e-30));lowmax=max(lowmax,low/max(ini,1e-30))
  if settle_mode>=0:_,V,_,_,_,_=geometry(X,T,p,rho,settle_mode,tm,td,ta)
  sub=max(1,int(np.ceil(V.max()*dt/dz/.4)))
  for _ in range(sub):
   w=group(X,ov,v);T=temp(md,w,H);D,V,A,out,low,solid=geometry(X,T,p,rho,mode,tm,td,ta)
   if settle_mode>=0:_,V,_,_,_,_=geometry(X,T,p,rho,settle_mode,tm,td,ta)
   eg+=fallout(X,V,H,T,z,dz,dt/sub,ground,b,ov,L)
   if not cleanup_zero(X,ov,L):stop="unrepresentable zero-count or zero-mass state";break
  if representation and ov[:,:,30].sum()>0:stop="invalid closure state during fallout"
  t+=dt;steps+=1;w=group(X,ov,v)
  W=w.sum()+ground[:,1].sum();E=(H+G*z*w.sum(0)).sum()+eg
  N=X[:,:,:,0].sum()+ov[:,:,0].sum()+ov[:,:,4].sum()+ground[:,0].sum()
  rime=X[:,:,:,2].sum()+ov[:,:,2].sum()+ov[:,:,6].sum()+ground[:,2].sum();vol=X[:,:,:,3].sum()+ov[:,:,3].sum()+ov[:,:,7].sum()+ground[:,3].sum()
  errs=[abs(W-ini)/ini,abs(E-initialE)/abs(initialE),abs(N-(initialN+L[0]-L[1]+L[2]))/max(initialN+L[0],1.),abs(rime-(L[4]-L[8]))/max(L[4],1e-30),abs(vol-(L[5]-L[9]))/max(L[5],1e-30)]
  maxerr=np.maximum(maxerr,errs)
  if not np.isfinite(X).all() or X.min()<-1e-10 or v.min()<-1e-10 or np.any(X[:,:,:,2]>X[:,:,:,1]+1e-13):stop='invalid state'
  if ov[:,:,1].sum()>P['overflow_mass_relative_max']*ini:stop='out-of-domain unresolved mass above frozen threshold'
  if stop:record()
  elif t>=nextout-1e-9 or t>=duration-1e-9:record();nextout+=60
 adaptive_stats[np.isinf(adaptive_stats)]=0.
 row=dict(representation=representation,closure_diagnostics=ov[:,:,8:26].sum((0,1)).tolist() if representation else [],closure_aux=[float(ov[:,:,26].sum()),float(ov[:,:,27].max()),float(ov[:,:,30].sum())] if representation else [],closure_failure_reasons=ov[:,:,31:42].sum((0,1)).tolist() if representation else [],adaptive_tol=adaptive_tol,adaptive_cap=adaptive_cap,adaptive_hmin=adaptive_hmin,adaptive_stats=adaptive_stats.tolist(),adaptive_err=adaptive_err.tolist(),collision_scheme=collision_scheme,collision_dt=collision_dt,collision_viol=collision_viol.tolist(),collision_diagnostics=collision_diagnostics.sum(0).tolist(),jointstats=jointstats.tolist(),cohorts=cohorts,temporal_mode=temporal_mode,actual_slots=X.shape[2],vapor_mode=vapor_mode,settle_mode=settle_mode,vapor_diagnostics=diagnostics.tolist(),case=case,n=n,B=B,actual_intervals=len(b),dtcap=dtcap,mode=mode,shape=shape,habit=habit,collision_mode=collision_mode,completed=stop is None,reason=stop,time_s=t,steps=steps,initial_water=float(ini),initial_number=float(initialN),initial_overflow=float(initialov),ground_total=float(ground[:,1].sum()),ground_liquid=float(ground[0,1]),ground_ice=float(ground[1,1]),ground_rime=float(ground[:,2].sum()),ground_rime_volume=float(ground[:,3].sum()),ground_number=float(ground[:,0].sum()),overflow_kg=float(ov[:,:,1].sum()),overflow_number=float(ov[:,:,0].sum()),machine_trace_number=float(ov[:,:,4].sum()),machine_trace_mass=float(ov[:,:,5].sum()),machine_trace_rime=float(ov[:,:,6].sum()),machine_trace_rime_volume=float(ov[:,:,7].sum()),max_unsupported_ice_mass_fraction=float(outmax),max_below_min_mass_fraction=float(lowmax),water_relative=float(maxerr[0]),energy_relative=float(maxerr[1]),number_relative=float(maxerr[2]),rime_relative=float(maxerr[3]),rime_volume_relative=float(maxerr[4]),ledger=L.tolist())
 return row,np.array(hist),np.array(profs),X,ov,b,np.array(collision_hist),np.array(adaptive_hist),np.array(closure_hist)
