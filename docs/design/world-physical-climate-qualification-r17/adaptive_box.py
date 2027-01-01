"""Embedded step doubling using R17 exact same collision budget.
Constant-kernel box only (products on integer mass lattice).
No physical fit or claim of full-column adaptive integration."""
import json,math,numpy as np
from numba import njit
from collision_budget import budget
@njit
def step(N,dt,scheme):
 B=len(N);old=np.zeros((2,B,4));old[0,:,0]=N;old[0,:,1]=N*np.arange(1,B+1)
 raw=np.zeros((2,2,B,B));rates=np.zeros_like(raw)
 for i in range(B):
  if N[i]<=0:continue
  for j in range(i,B):
   if N[j]<=0:continue
   rates[0,0,i,j]=dt;raw[0,0,i,j]=dt*N[i]*N[j]*(.5 if i==j else 1.)
 f,consumed,diag,violation=budget(raw,rates,old,0.,scheme)
 nxt=N-consumed[0];overflow=0.
 for i in range(B):
  for j in range(i,B):
   e=f[0,0,i,j]
   if i+j+1<B:nxt[i+j+1]+=e
   else:overflow+=e*(i+j+2)
 return nxt,overflow
rows=[]
for scheme in (1,2,3):
 for tol in (1e-2,1e-3,1e-4):
  N=np.zeros(128);N[0]=1.;k=np.arange(1,129);t=0.;dt=2.;end=10.;accept=reject=0;over=0.;worst=0.;mint=2.
  while t<end-1e-12:
   h=min(dt,end-t);full,of=step(N,h,scheme);half,o1=step(N,h/2,scheme);fine,o2=step(half,h/2,scheme)
   err=max(abs(full.sum()-fine.sum())/max(fine.sum(),1e-30),abs(np.dot(full-fine,k*k))/max(np.dot(fine,k*k),1e-30),np.abs(full-fine).sum()/max(fine.sum(),1e-30))
   if err<=tol:
    N=fine;over+=o1+o2;t+=h;accept+=1;worst=max(worst,err);mint=min(mint,h)
   else:reject+=1
   dt=min(2.,h*max(.2,min(2.,.8*math.sqrt(tol/max(err,1e-30)))))
   if dt<1e-7 or accept+reject>10000:break
  tau=end/2;ref=tau**(k-1)/(1+tau)**(k+1)
  rows.append(dict(scheme=scheme,tolerance=tol,completed=t>=end-1e-12,time=t,accepted=accept,rejected=reject,min_step=mint,max_accepted_indicator=worst,N_error=abs(N.sum()-1/(1+tau))/(1/(1+tau)),M2_error=abs(np.dot(N,k*k)-(1+2*tau))/(1+2*tau),PSD_L1=float(np.abs(N-ref).sum()),mass_error=abs(np.dot(N,k)+over-1),overflow=over))
json.dump(rows,open('adaptive-box-results.json','w'),indent=2)
for r in rows:print(r)
