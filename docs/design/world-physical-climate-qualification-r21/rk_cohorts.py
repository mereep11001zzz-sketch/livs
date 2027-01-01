"""R21: two-stage conservative SSPRK with physical cohort convex combination.
Stage count uses positivity-only (100% parent cap) instead of 20%:
second order only when limiter/projection dormant. Diagnostics count both
stage evaluations (even if weighted physical events). No claim of stiff order.
"""
import numpy as np
from numba import njit
from moving_column import group,geometry,collisions,cleanup_zero,deposit,finish,CPD,CPV,CPL,CPI,LOFF,IOFF
@njit
def mix(x,o,a,ao,b,L):
 # Physical overflow and traces convex-combine, diagnostic tallies from
 # actual computations remain cumulative (max or cumulative event count).
 o[:,:,:8]=.5*o[:,:,:8]+.5*ao[:,:,:8]
 for q in range(2):
  for k in range(x.shape[1]):
   acc=np.zeros((len(b),31));z=np.zeros_like(x[q,k])
   for j in range(x.shape[2]):
    for stage in range(2):
     n,m,r,v=x[q,k,j] if stage==0 else a[q,k,j]
     if n>0:deposit(z,o[q,k],.5*n,m/n,r/n,v/n,b,L[1:2],acc)
   for j in range(len(b)):z[j*2:j*2+2]+=finish(acc[j],b[j],o[q,k])
   x[q,k]=z
@njit
def ssp(x,o,b,v,H,md,p,rho,dz,mode,tm,td,ta,cm,h):
 assert o.shape[2]==55
 a=x.copy();ao=o.copy()
 l1=np.zeros(17); l2=np.zeros(17)
 d1=np.zeros((x.shape[1],3,9));d2=np.zeros_like(d1)
 w=group(x,o,v);T=(H-LOFF*w[0]-IOFF*(w[3]+w[4]))/(CPD*md+CPV*w[0]+CPL*(w[1]+w[2])+CPI*(w[3]+w[4]));D,V,A,_,_,_=geometry(x,T,p,rho,mode,tm,td,ta)
 v1,h1=collisions(x,o,b,D,V,T,md,w,h,dz,mode,l1,cm,6,d1)
 ok1=cleanup_zero(x,o,l1)
 w=group(x,o,v);T=(H-LOFF*w[0]-IOFF*(w[3]+w[4]))/(CPD*md+CPV*w[0]+CPL*(w[1]+w[2])+CPI*(w[3]+w[4]));D,V,A,_,_,_=geometry(x,T,p,rho,mode,tm,td,ta)
 v2,h2=collisions(x,o,b,D,V,T,md,w,h,dz,mode,l2,cm,6,d2)
 ok2=cleanup_zero(x,o,l2)
 L=.5*(l1+l2);mix(x,o,a,ao,b,L)
 return L,.5*(d1+d2),max(v1,v2),max(h1,h2),ok1 and ok2 and cleanup_zero(x,o,L)
