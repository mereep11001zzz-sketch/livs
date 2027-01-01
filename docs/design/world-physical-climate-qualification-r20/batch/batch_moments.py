"""R20-B: accumulate all frozen-stage collision products before reconstructing.
Stable centered weighted covariance update. Same physical kernel, two nodes.
Diagnostic out-of-domain/trace controls unchanged. This is a separate candidate.
"""
import numpy as np,math
from numba import njit
from representative import reconstruct_summary,moments
# 0:4 extensive, 4:7 anchor,7:10 mean offset,10:13 lo,13:16 hi,
# 16:22 normalized central covariance (mm,rr,uu,mr,mu,ru),22:30 originals,
# 30 count (number of deposits, not particles).
@njit
def push(a,n,m,r,v,scale):
 old=a[0];new=old+n;Y=np.array([m/scale,r/scale,100*v/scale])
 if a[30]<2:
  i=22+4*int(a[30]);a[i]=n;a[i+1]=n*m;a[i+2]=n*r;a[i+3]=n*v
 a[30]+=1.
 if old<=0:
  a[4:7]=Y
 else:
  q=n/new;p=old/new;Z=Y-a[4:7];delta=Z-a[7:10]
  a[7:10]+=q*delta
  a[10:13]=np.minimum(a[10:13],Z);a[13:16]=np.maximum(a[13:16],Z)
  a[16]=p*(a[16]+q*delta[0]*delta[0]);a[17]=p*(a[17]+q*delta[1]*delta[1]);a[18]=p*(a[18]+q*delta[2]*delta[2])
  a[19]=p*(a[19]+q*delta[0]*delta[1]);a[20]=p*(a[20]+q*delta[0]*delta[2]);a[21]=p*(a[21]+q*delta[1]*delta[2])
 a[0]=new;a[1]+=n*m;a[2]+=n*r;a[3]+=n*v
@njit
def finish(a,scale,ov):
 out=np.zeros((2,4))
 if a[30]<=2:
  out[0]=a[22:26];out[1]=a[26:30];return out
 total=a[:4].copy();mu=a[4:7]+a[7:10];off=a[7:10].copy();var=a[16:19].copy()
 pri=0 if var[0]>1e-28 else 1 if var[1]>1e-28 else 2
 cov=np.array([var[0],a[19],a[20]]) if pri==0 else np.array([a[19],var[1],a[21]]) if pri==1 else np.array([a[20],a[21],var[2]])
 out,pri,alpha,ok,err=reconstruct_summary(total,scale,mu,off,var,cov,a[10+pri],a[13+pri],pri)
 # Compute raw original moments from weighted centered moments.
 before=np.zeros(6);N=total[0]
 before[0]=N*scale*scale*(var[0]+mu[0]*mu[0])
 before[1]=N*scale*scale*(a[19]+mu[0]*mu[1])
 before[2]=N*scale*scale/100*(a[20]+mu[0]*mu[2])
 before[3]=N*scale*scale*(var[1]+mu[1]*mu[1])
 before[4]=N*scale*scale/10000*(var[2]+mu[2]*mu[2])
 before[5]=N*scale*scale/100*(a[21]+mu[1]*mu[2])
 ov[8]+=1.;ov[10]+=total[1];ov[54]+=1.
 if not ok:
  # Explicit fallback to one mean of all products if two-node infeasible.
  # This keeps all 4 extents and records moment loss, distinct from stream fallback.
  ov[24]+=1.;ov[25]+=total[1];ov[31+min(10,max(0,int(-err)-1))]+=1.
  out[:]=0.;out[0]=total;alpha=0.;err=0.
 ov[9]+=(1. if alpha<1.-1e-10 else 0.);ov[11]+=total[1]*(1. if alpha<1.-1e-10 else 0.)
 after=moments(out)
 for j in range(6):
  ov[12+2*j]+=abs(after[4+j]-before[j]);ov[13+2*j]+=abs(before[j])
 ov[26]+=(1. if pri!=0 else 0.);ov[27]=max(ov[27],err)
 for i in range(2):
  n,m,r,v=out[i]
  if n>0 and (m<=0 or r<0 or v<0 or r>m*(1+1e-12) or v*917<r*(1-1e-12) or v*100>r*(1+1e-12)):ov[30]+=1.
 return out
