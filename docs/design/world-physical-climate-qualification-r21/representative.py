"""Bounded two-node multivariate closure; candidate R20.
Coordinates: particle mass m, rime mass r, rime volume u=100*volume.
Primary variance and conditional cross-covariances retained if feasible.
No protection of independent conditional r/u variance claimed.
"""
import math,numpy as np
from numba import njit
Q=100./917.
@njit
def interval(mu,sl,center,lo,hi):
 # m >= 0; r >= 0; m-r >=0; u-Q*r>=0; r-u>=0
 ys=np.array([mu[0],mu[1],mu[0]-mu[1],mu[2]-Q*mu[1],mu[1]-mu[2]])
 bs=np.array([sl[0],sl[1],sl[0]-sl[1],sl[2]-Q*sl[1],sl[1]-sl[2]])
 for k in range(5):
  y=ys[k];b=bs[k]
  if y< -2e-14:return lo,hi,False
  y=max(y,0.)
  if b>0:lo=max(lo,center-y/b)
  elif b<0:hi=min(hi,center-y/b)
 return lo,hi,hi>=center and lo<=center
@njit
def moments(A):
 # extensive state N,M,R,V; second/cross moments in dimensional units
 z=np.zeros(10)
 for j in range(A.shape[0]):
  n,m,r,v=A[j]
  if n<=0:continue
  z[:4]+=A[j]
  z[4]+=m*(m/n);z[5]+=r*(m/n);z[6]+=v*(m/n)
  z[7]+=r*(r/n);z[8]+=v*(v/n);z[9]+=v*(r/n)
 return z
@njit
def reduce_three(A):
 """Return two states, primary (0 mass,1 rime,2 scaled volume,3 point),
 covariance retention parameter, valid, normalized extensive mismatch.
 The inputs are 3 active extensive populations, not arbitrary PSD samples.
 """
 out=np.zeros((2,4));N=A[:,0].sum()
 if N<=0:return out,3,1.,True,0.
 # Local normalized mass and weights avoid products underflow.
 s=0.
 for i in range(3):
  if A[i,0]>0:s=max(s,A[i,1]/A[i,0])
 if s<=0 or not math.isfinite(s):return out,3,0.,False,-1.
 Y=np.zeros((3,3));p=A[:,0]/N
 for i in range(3):
  n=A[i,0]
  if n<=0:continue
  Y[i,0]=(A[i,1]/n)/s;Y[i,1]=(A[i,2]/n)/s;Y[i,2]=100.*(A[i,3]/n)/s
  a,r,u=Y[i]
  if a<=0 or r < -2e-13 or r>a+2e-13 or u<Q*r-2e-13 or u>r+2e-13:return out,3,0.,False,-2.
 # Center on the dominant input to retain offsets even below the ulp
 # of absolute particle mass; necessary with very unequal populations.
 base=Y[np.argmax(p)].copy();offset=np.zeros(3);Z=Y-base
 for i in range(3):offset+=p[i]*Z[i]
 mu=base+offset
 vars=np.zeros(3)
 for i in range(3):vars+=p[i]*(Z[i]-offset)**2
 primary=0
 if vars[0]<=1e-28:
  primary=1
  if vars[1]<=1e-28:primary=2
 if vars[primary]<=1e-28:
  out[0]=A.sum(0)
  return out,3,1.,True,0.
 c=offset[primary];var=vars[primary];lo=c;hi=c;cov=np.zeros(3)
 for i in range(3):
  if p[i]<=0:continue
  lo=min(lo,Z[i,primary]);hi=max(hi,Z[i,primary]);cov+=p[i]*(Z[i,primary]-c)*(Z[i]-offset)
 return reconstruct_summary(A.sum(0),s,mu,offset,vars,cov,lo,hi,primary)
@njit
def reconstruct_summary(total,s,mu,offset,vars,cov,lo,hi,primary):
 out=np.zeros((2,4));N=total[0];c=offset[primary];var=vars[primary]
 if var<=1e-28:
  out[0]=total;return out,3,1.,True,0.
 sl=cov/var;sl[primary]=1.
 baseline=np.zeros(3);baseline[primary]=1.
 if primary==0:
  baseline[1]=mu[1]/mu[0];baseline[2]=mu[2]/mu[0]
 elif primary==1 and mu[1]>0:baseline[2]=mu[2]/mu[1]
 # Allowed interval from actual input support; all inequalities affine.
 L,H,valid=interval(mu,sl,c,lo,hi)
 def capacity(l,h):
  return max(0.,c-l)*max(0.,h-c)
 alpha=1.
 # If tolerance is the only difference, use exact source interval, and
 # validate reconstruction after generating the nodes.
 if not valid or capacity(L,H)<var*(1-2e-12):
  L0,H0,v0=interval(mu,baseline,c,lo,hi)
  if not v0 or capacity(L0,H0)<var*(1-2e-12):return out,primary,0.,False,-3.
  a=0.;b=1.
  for _ in range(24):
   mid=(a+b)*.5;z=baseline+mid*(sl-baseline);ll,hh,ok=interval(mu,z,c,lo,hi)
   if ok and capacity(ll,hh)>=var*(1-2e-12):a=mid
   else:b=mid
  alpha=a;sl=baseline+alpha*(sl-baseline);L,H,valid=interval(mu,sl,c,lo,hi)
 dl=c-L;dr=H-c
 if not valid or dl<=0 or dr<=0:return out,primary,alpha,False,-4.
 u=min(dl,max(var/dr,math.sqrt(var)));v=var/u
 if u<=0 or v<=0:return out,primary,alpha,False,-5.
 # use complementary weights for exact N; compute second extensive
 # by subtraction to preserve the original conserved total.
 y1=mu-u*sl;y2=mu+v*sl;f=v/(u+v);g=u/(u+v)
 # Calculate the small node directly, and the dominant one as residual.
 # Avoid losing an exceedingly small but representable second population.
 small=0 if f<=g else 1;big=1-small
 y=y1 if small==0 else y2
 out[small,0]=N*(f if small==0 else g);out[big,0]=N-out[small,0]
 if out[small,0]<=0 or out[big,0]<=0:return out,primary,alpha,False,-6.
 for j in range(3):
  fac=s if j<2 else s/100.
  out[small,j+1]=out[small,0]*(y[j]*fac)
  out[big,j+1]=total[j+1]-out[small,j+1]
  if out[0,j+1]<0 and abs(out[0,j+1])<=2e-13*max(total[j+1],1e-300):
   out[0,j+1]=0.;out[1,j+1]=total[j+1]
  elif out[1,j+1]<0 and abs(out[1,j+1])<=2e-13*max(total[j+1],1e-300):
   out[1,j+1]=0.;out[0,j+1]=total[j+1]
  if j==0 and (out[0,j+1]<0 or out[1,j+1]<0):return out,primary,alpha,False,-7.
 # Extensive physical projection for rime/volume in the two nodes.
 # Especially important when a trace node is dry, fully rimed or one
 # component is many orders smaller. Preserve total R and V by residual.
 if out[0,1]<=0 or out[1,1]<=0:return out,primary,alpha,False,-8.
 R=total[2];V=total[3];m0=out[0,1];m1=out[1,1]
 rl=max(0.,R-m1);rh=min(R,m0)
 if rh<rl-1e-12*max(R,1e-300):return out,primary,alpha,False,-9.
 r0=min(rh,max(rl,out[0,2]));r1=R-r0
 vl=max(r0/917.,V-r1/100.);vh=min(r0/100.,V-r1/917.)
 if vh<vl-1e-12*max(V,1e-300):return out,primary,alpha,False,-10.
 v0=min(vh,max(vl,out[0,3]));v1=V-v0
 if abs(r0-out[0,2])>1e-12*max(R,1e-300) or abs(v0-out[0,3])>1e-12*max(V,1e-300):alpha=0.
 out[0,2]=r0;out[1,2]=r1;out[0,3]=v0;out[1,3]=v1
 for i in range(2):
  nn,mm,rr,vv=out[i]
  if mm<=0 or rr<0 or vv<0 or rr>mm*(1+1e-12) or vv*917<rr*(1-1e-12) or vv*100>rr*(1+1e-12):return out,primary,alpha,False,-11.
 err=0.
 for j in range(4):err=max(err,abs(out[:,j].sum()-total[j])/max(total[j],1e-300))
 return out,primary,alpha,True,err
@njit
def fallback_merge(A):
 # Conservative alternative: merge the pair that minimizes the lost
 # within-bin mass variance, retaining the third node unmodified.
 # All four extensive sums conserved; never label fallback exact.
 N=A[:,0].sum();masses=A[:,1]/A[:,0];scale=masses.max()
 best=np.inf;i0=0;j0=1
 for i in range(3):
  for j in range(i+1,3):
   a=A[i,0]/N;b=A[j,0]/N
   loss=(a/(a+b))*b*((masses[i]-masses[j])/scale)**2
   if loss<best:best=loss;i0=i;j0=j
 out=np.zeros((2,4));out[0]=A[i0]+A[j0];out[1]=A[3-i0-j0]
 return out
@njit
def insert_two(x,incoming,ov):
 if x[0,0]<=0:x[0]=incoming;return True
 if x[1,0]<=0:x[1]=incoming;return True
 A=np.empty((3,4));A[:2]=x;A[2]=incoming
 before=moments(A)
 out,pri,alpha,ok,err=reduce_three(A)
 ov[8]+=1.;ov[10]+=before[1]
 if not ok:
  # Preserve every attempted infeasibility, measured loss, first witness.
  index=min(10,max(0,int(-err)-1))
  ov[31+index]+=1.
  if ov[24]==0:ov[42:54]=A.flatten()
  ov[24]+=1.;ov[25]+=before[1]
  out=fallback_merge(A)
  alpha=0.;err=0.
  for j in range(4):err=max(err,abs(out[:,j].sum()-before[j])/max(before[j],1e-300))
  for i in range(2):
   n,m,r,v=out[i]
   if n<=0 or m<=0 or r<0 or v<0 or r>m*(1+1e-12) or v*917<r*(1-1e-12) or v*100>r*(1+1e-12):
    ov[30]+=1.;return False
 ov[9]+=(1. if alpha<1.-1e-10 else 0.);ov[11]+=before[1]*(1. if alpha<1.-1e-10 else 0.)
 after=moments(out)
 for j in range(6):
  ov[12+2*j]+=abs(after[4+j]-before[4+j]);ov[13+2*j]+=abs(before[4+j])
 ov[26]+=(1. if pri!=0 else 0.);ov[27]=max(ov[27],err)
 x[:]=out;return True
