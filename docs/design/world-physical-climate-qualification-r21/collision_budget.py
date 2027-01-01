"""R17 collision-budget and numerical integration research.
Schemes 0/1 hard 20% parent limit with old/ordered heat denominator.
Scheme 2 exponential survival from frozen total parent demand.
Scheme 3 exact pair consumption within forward/reverse half sweeps;
products delayed until the stage end, hence not exact multi-pair evolution.
R21 scheme 5: integral of frozen aggregate parent hazards (pair survival).
R21 scheme 6: positivity-only Euler limiter (no arbitrary 20% floor).
No physical kernel calibration."""
import math,numpy as np
from numba import njit
@njit
def exact_pair(a,b,kdt,identical):
 if a<=0 or b<=0 or kdt<=0:return 0.
 if identical:
  x=kdt*a
  return .5*a*(x/(1+x) if x<1e300 else 1.)
 s=min(a,b);large=max(a,b);delta=large-s
 if delta<=1e-10*large:
  x=kdt*large
  return s*(x/(1+x) if x<1e300 else 1.)
 # d(large-small)/dt=0, exact isolated two-reactant consumption.
 u=-math.expm1(-min(745.,kdt*delta))
 return min(s,s*(large/(delta+s*u))*u)
@njit
def kadd(L,C,j,v):
 y=v-C[j];t=L[j]+y;C[j]=(t-L[j])-y;L[j]=t
@njit
def budget(raw,rates,old,heat,scheme):
 B=old.shape[1];available=np.zeros_like(raw);final=np.zeros_like(raw);d=np.zeros((3,9));N=old[:,:,0];dr=np.zeros_like(N)
 active0=np.flatnonzero(N[0]>0);active1=np.flatnonzero(N[1]>0)
 for q in range(2):
  for r in range(q,2):
   aq=active0 if q==0 else active1;ar=active0 if r==0 else active1
   kind=q+r
   for i in aq:
    for j in ar:
     if q==r and j<i:continue
     e=raw[q,r,i,j]
     if e<=0:continue
     dr[q,i]+=e;dr[r,j]+=e;d[kind,0]+=e
     if q!=r:d[kind,3]+=e*(old[q,i,1]/N[q,i])
 if scheme<=2 or scheme==6:
  sc=np.ones_like(N)
  for q in range(2):
   for i in range(B):
    if dr[q,i]>0 and N[q,i]>0:
     x=dr[q,i]/N[q,i]
     if scheme<=1:sc[q,i]=min(1.,.2/x)
     elif scheme==6:sc[q,i]=min(1.,1./x)
     elif x>1e-14:sc[q,i]=-math.expm1(-x)/x
  for q in range(2):
   for r in range(q,2):
    aq=active0 if q==0 else active1;ar=active0 if r==0 else active1
    for i in aq:
     for j in ar:
      if q==r and j<i:continue
      available[q,r,i,j]=raw[q,r,i,j]*min(sc[q,i],sc[r,j])
 elif scheme==5:
  # dN/dt = -N lambda with lambda frozen at stage start.
  # Integral of N_i(t) N_j(t) gives phi(x_i+x_j).
  # Sum demand <= N_i*(1-exp(-x_i)) because phi decreases.
  # Exact in the dilute rare-parent / constant-partner limit. The
  # stage still delays newly created particles; not exact multi-pair evolution.
  hazard=np.zeros_like(N)
  for q in range(2):
   for i in range(B):
    if N[q,i]>0:hazard[q,i]=dr[q,i]/N[q,i]
  for q in range(2):
   for r in range(q,2):
    aq=active0 if q==0 else active1;ar=active0 if r==0 else active1
    for i in aq:
     for j in ar:
      if q==r and j<i:continue
      x=hazard[q,i]+hazard[r,j]
      phi=-math.expm1(-x)/x if x>1e-12 else 1.-.5*x
      available[q,r,i,j]=raw[q,r,i,j]*phi
 else:
  # exact pairwise reaction on residual parents, products deferred.
  left=N.copy()
  for direction in range(2):
   for qq in range(2):
    q=qq if direction==0 else 1-qq
    for rr in range(q,2):
     r=rr if direction==0 else 1+q-rr
     aq=active0 if q==0 else active1;ar=active0 if r==0 else active1
     for ii in range(len(aq)):
      i=aq[ii] if direction==0 else aq[len(aq)-1-ii]
      for jj in range(len(ar)):
       j=ar[jj] if direction==0 else ar[len(ar)-1-jj]
       if q==r and j<i:continue
       if raw[q,r,i,j]<=0:continue
       same=q==r and i==j
       e=exact_pair(left[q,i],left[r,j],.5*rates[q,r,i,j],same)
       e=min(e,max(0.,raw[q,r,i,j]-available[q,r,i,j]))
       available[q,r,i,j]+=e
       if same:left[q,i]=max(0.,left[q,i]-2*e)
       else:
        left[q,i]=max(0.,left[q,i]-e);left[r,j]=max(0.,left[r,j]-e)
 # Compute heat demand AFTER count availability, except R16 replay.
 for q in range(2):
  for r in range(q,2):
   aq=active0 if q==0 else active1;ar=active0 if r==0 else active1
   kind=q+r
   for i in aq:
    for j in ar:
     if q==r and j<i:continue
     e=available[q,r,i,j]
     if e<=0:continue
     d[kind,1]+=e
     if q!=r:d[kind,4]+=e*(old[q,i,1]/N[q,i])
 denominator=d[1,3] if scheme==0 else d[1,4]
 hscale=1. if denominator<=0 else min(1.,heat/denominator)
 d[1,6]=heat
 consumed=np.zeros_like(N)
 for q in range(2):
  for r in range(q,2):
   aq=active0 if q==0 else active1;ar=active0 if r==0 else active1
   kind=q+r
   for i in aq:
    for j in ar:
     if q==r and j<i:continue
     e=available[q,r,i,j]
     if q!=r:e*=hscale
     final[q,r,i,j]=e;consumed[q,i]+=e;consumed[r,j]+=e
     d[kind,2]+=e
     if q!=r:d[kind,5]+=e*(old[q,i,1]/N[q,i])
 d[1,7]=max(0.,heat-d[1,5])
 # Peak parent fraction and heat constraint residual separate from cumulative totals.
 violation=0.
 for q in range(2):
  for i in range(B):
   if N[q,i]>0:violation=max(violation,consumed[q,i]/N[q,i]-1.)
 d[1,8]=max(d[1,5]-heat,0.)
 return final,consumed,d,violation
