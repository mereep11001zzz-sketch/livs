"""Local alternative: Ward cost in normalized particle mass; same four conservation budgets."""
import math,numpy as np
from numba import njit
from sectional import MAX
@njit
def add_weighted(x,ov,n,m,r,vol,b,discard):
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
  if dist<1e-13:x[i]+=incoming;return
  # Ward merge criterion in normalized mass, minimizing lost M2.
  ni=x[i,0];cost=min(n,ni)*(max(n,ni)/(n+ni))*((mm-m)/b[j])**2
  if cost<best:best=cost;closest=i
 if empty>=0:x[empty]=incoming;return
 pi=-1;pj=-1
 for i in range(start,end):
  mi=x[i,1]/x[i,0]
  if mi<=0:continue
  li=math.log(mi)
  for jj in range(i+1,end):
   mj=x[jj,1]/x[jj,0]
   if mj<=0:continue
   ni=x[i,0];nj=x[jj,0]
   cost=min(ni,nj)*(max(ni,nj)/(ni+nj))*((mi-mj)/b[j])**2
   if cost<best:best=cost;pi=i;pj=jj
 if pi>=0:
  x[pi]+=x[pj];x[pj]=incoming
 elif closest>=0:x[closest]+=incoming
 else:
  # This must remain observable as invalid rather than silently overwritten.
  x[start]+=incoming

