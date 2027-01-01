"""R18 trial/rollback per-height collision subcycling; no changes to rates.
The two-half candidate is accepted without extrapolation. A rejected trial
cannot modify a stored particle, unresolved reservoir, or event ledger.
"""
import numpy as np
from numba import njit
from moving_column import (geometry,group,cleanup_zero,collisions,CPD,CPV,CPI,CPL,LOFF,IOFF,kadd)
@njit
def forward_trial(x,o,b,v,H,md,p,rho,dz,mode,tm,td,ta,cm,scheme,h):
 w=group(x,o,v)
 T=(H-LOFF*w[0]-IOFF*(w[3]+w[4]))/(CPD*md+CPV*w[0]+CPL*(w[1]+w[2])+CPI*(w[3]+w[4]))
 D,V,A,_,_,_=geometry(x,T,p,rho,mode,tm,td,ta)
 L=np.zeros(17);d=np.zeros((x.shape[1],3,9))
 vv,hh=collisions(x,o,b,D,V,T,md,w,h,dz,mode,L,cm,scheme,d)
 ok=cleanup_zero(x,o,L) and vv<=1e-12 and hh<=1e-12
 return L,d,vv,hh,ok
@njit
def trial(x,o,b,v,H,md,p,rho,dz,mode,tm,td,ta,cm,scheme,h):
 if scheme!=4:return forward_trial(x,o,b,v,H,md,p,rho,dz,mode,tm,td,ta,cm,scheme,h)
 # Conservative 2-stage SSPRK candidate. The raw Euler stage still uses
 # R17 scheme 1's count cap; high-rate limiting can reduce formal order.
 # Second stage includes first-stage products, and reevaluates geometry/heat.
 # For 1 cohort, matching bins are convex-combined, preserving all extensive moments.
 if x.shape[2]!=len(b):return np.zeros(17),np.zeros((x.shape[1],3,9)),0.,0.,False
 old=x.copy();oo=o.copy()
 l1,d1,v1,h1,ok1=forward_trial(x,o,b,v,H,md,p,rho,dz,mode,tm,td,ta,cm,1,h)
 l2,d2,v2,h2,ok2=forward_trial(x,o,b,v,H,md,p,rho,dz,mode,tm,td,ta,cm,1,h)
 x[:]=.5*old+.5*x;o[:]=.5*oo+.5*o
 L=.5*l1+.5*l2
 ok=ok1 and ok2 and cleanup_zero(x,o,L)
 return L,.5*d1+.5*d2,max(v1,v2),max(h1,h2),ok
@njit
def state_error(xa,oa,xb,ob,K):
 # Compare bin-integrated number/mass/rime/volume, not cohort slot ordering.
 # Phase-specific normalized L1; absolute numerical floors per m².
 err=np.zeros(6)
 for q in range(2):
  ma=xa[q,0,:,1].sum()+oa[q,0,1]+oa[q,0,5]
  mb=xb[q,0,:,1].sum()+ob[q,0,1]+ob[q,0,5]
  floors=np.array([1.,1e-10,1e-10,1e-13])
  for j in range(4):
   scale=max(xa[q,0,:,j].sum()+oa[q,0,j]+oa[q,0,j+4],xb[q,0,:,j].sum()+ob[q,0,j]+ob[q,0,j+4],floors[j])
   diff=abs(oa[q,0,j]-ob[q,0,j])+abs(oa[q,0,j+4]-ob[q,0,j+4])
   for k in range(0,xa.shape[2],K):
    diff+=abs(xa[q,0,k:k+K,j].sum()-xb[q,0,k:k+K,j].sum())
   err[j]=max(err[j],diff/scale)
  # M2 weights the rare large particles that dominate precipitation.
  aa=0.;bb=0.;delta=0.
  for k in range(0,xa.shape[2],K):
   ca=0.;cb=0.
   for j in range(k,k+K):
    na,mm=xa[q,0,j,:2];nb,mn=xb[q,0,j,:2]
    if na>0:ca+=mm*(mm/na)
    if nb>0:cb+=mn*(mn/nb)
   aa+=ca;bb+=cb;delta+=abs(ca-cb)
  err[4]=max(err[4],delta/max(aa,bb,1e-16))
  err[5]=max(err[5],abs(ma-mb)/max(ma,mb,1e-10))
 return err
@njit
def advance(X,ov,b,v,H,md,p,rho,dz,mode,tm,td,ta,cm,scheme,dt,tol,cap,hmin,L,C,diag,stats,next_h,errmax):
 # stats per cell: trials/accepted/rejected/min_step/max_step/max_accepted_err
 # /max_rejected_err/physical_reject/actual integrated seconds/limited
 for k in range(X.shape[1]):
  x=X[:,k:k+1].copy();o=ov[:,k:k+1].copy()
  if x[:,:,:,0].sum()==0:
   stats[k,8]+=dt;continue
  vv=v[k:k+1];hh=H[k:k+1];mm=md[k:k+1];pp=p[k:k+1];rr=rho[k:k+1]
  left=dt; h=min(cap,dt,next_h[k]);K=X.shape[2]//len(b)
  while left>1e-11:
   h=min(h,left)
   a=x.copy();ao=o.copy();z=x.copy();zo=o.copy()
   la,da,va,ha,oka=trial(a,ao,b,vv,hh,mm,pp,rr,dz,mode,tm,td,ta,cm,scheme,h)
   l1,d1,v1,h1,ok1=trial(z,zo,b,vv,hh,mm,pp,rr,dz,mode,tm,td,ta,cm,scheme,h*.5)
   l2,d2,v2,h2,ok2=trial(z,zo,b,vv,hh,mm,pp,rr,dz,mode,tm,td,ta,cm,scheme,h*.5)
   errs=state_error(a,ao,z,zo,K);e=errs.max()
   stats[k,0]+=1
   ok=oka and ok1 and ok2 and np.isfinite(e)
   if e<=tol and ok:
    x=z;o=zo
    for j in range(17):kadd(L,C,j,l1[j]);kadd(L,C,j,l2[j])
    diag[k]+=d1[0]+d2[0]
    stats[k,1]+=1;stats[k,3]=min(stats[k,3],h);stats[k,4]=max(stats[k,4],h)
    stats[k,5]=max(stats[k,5],e);stats[k,8]+=h
    for j in range(6):errmax[k,j]=max(errmax[k,j],errs[j])
    left-=h
    next_h[k]=min(cap,max(hmin,h*min(2.,max(.5,.9*(tol/max(e,1e-30))**(1./3. if scheme==4 else .5)))))
    h=next_h[k]
   else:
    stats[k,2]+=1;stats[k,6]=max(stats[k,6],e)
    if not ok:stats[k,7]+=1
    if h<=hmin*(1+1e-10) or stats[k,0]>1e7:
     stats[k,9]+=1;return False
    h=max(hmin,h*max(.1,min(.5,.8*(tol/max(e,tol))**(1./3. if scheme==4 else .5)))) if np.isfinite(e) else max(hmin,.25*h)
  X[:,k:k+1]=x;ov[:,k:k+1]=o
 return True
