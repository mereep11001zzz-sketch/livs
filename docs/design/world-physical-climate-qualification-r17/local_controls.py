"""Compiled one-pair old/ordered witnesses; constant-kernel exact spectrum.
The same budget() used by the column is exercised, with collision products
placed in exact integer mass bins in the box, no R16 compression effects."""
import math,json,numpy as np
from numba import njit
from moving_column import add,edges,collisions,group
from mixed_column import CPD,CPV,CPL,CPI,LF,TR
from collision_budget import budget,exact_pair
b=edges(48);N=1e6;m=math.pi/6*1000*1e-9;mi=.5*m;dz=1.;D0=.001;pairs=[]
for raw,heat in [(.8,.3),(.4,.3),(.2,.3),(.8,.1),(.8,1.),(.1,.3)]:
 for scheme in (0,1,2,3):
  X=np.zeros((2,1,len(b)*2,4));ov=np.zeros((2,1,8));L=np.zeros(17);diag=np.zeros((1,3,9))
  add(X[0,0],ov[0,0],N,m,0.,0.,b,L[1:2]);add(X[1,0],ov[1,0],N,mi,0.,0.,b,L[1:2])
  w=group(X,ov,np.array([.01]));md=np.array([100.]);ct=CPD*md[0]+CPV*w[0,0]+CPL*(w[1,0]+w[2,0])+CPI*(w[3,0]+w[4,0]);T=np.array([TR-heat*N*m*LF/ct])
  D=np.zeros(X.shape[:3]);V=D.copy();D[X[:,:,:,0]>0]=D0
  vel=raw/N/(.5*math.pi/4*(2*D0)**2);V[1,0,X[1,0,:,0]>0]=vel
  initial=X.sum((0,1,2));vv,hh=collisions(X,ov,b,D,V,T,md,w,1.,dz,1,L,2,scheme,diag)
  actual=L[3]/N
  old=min(raw,.2)*min(1.,heat/raw);ordered=min(min(raw,.2),heat)
  ex= -math.expm1(-raw);pair=raw/(1+raw)
  expected=[old,ordered,min(ex,heat),min(pair,heat)][scheme]
  fin=X.sum((0,1,2))+ov[:,:,:4].sum((0,1))+ov[:,:,4:].sum((0,1))
  pairs.append(dict(test='compiled_one_pair',scheme=scheme,raw=raw,heat=heat,actual=actual,expected=expected,water_rel=abs(fin[1]-initial[1])/initial[1],diagnostics=diag[0,1].tolist(),passed=bool(abs(actual-expected)<1e-12 and abs(fin[1]-initial[1])/initial[1]<1e-12 and vv<1e-12 and hh<1e-12)))
# exact isolated pair ODE reference (unequal and equal populations, self)
from scipy.integrate import solve_ivp
for a,b0 in [(1.,1.),(.01,100.),(2.,5.),(1e-5,1.)]:
 for k in (.001,.1,1.,10.):
  ref=solve_ivp(lambda t,x:[-k*x[0]*x[1],-k*x[0]*x[1]],(0,1),[a,b0],rtol=1e-10,atol=1e-14,max_step=.01).y[:,-1]
  ex=exact_pair(a,b0,k,False);target=a-ref[0]
  e=abs(ex-target)/max(min(a,b0),1e-30)
  pairs.append(dict(test='exact_pair_ODE',a=a,b=b0,kdt=k,actual=ex,expected=target,error=e,passed=bool(e<1e-8)))
@njit
def box(nbin,scheme,dt,ends):
 N=np.zeros(nbin);N[0]=1.;t=0.;overflow=0.;steps=0
 for _ in range(int(round(ends/dt))):
  old=np.zeros((2,nbin,4));old[0,:,0]=N;old[0,:,1]=N*np.arange(1,nbin+1)
  raw=np.zeros((2,2,nbin,nbin));rates=np.zeros_like(raw)
  for i in range(nbin):
   if N[i]<=0:continue
   for j in range(i,nbin):
    if N[j]<=0:continue
    rates[0,0,i,j]=dt;raw[0,0,i,j]=dt*N[i]*N[j]*(.5 if i==j else 1.)
  f,consumed,diag,violation=budget(raw,rates,old,0.,scheme)
  N-=consumed[0]
  for i in range(nbin):
   for j in range(i,nbin):
    e=f[0,0,i,j]
    if i+j+1<nbin:N[i+j+1]+=e
    else:overflow+=e*(i+j+2)
  steps+=1
 return N,overflow
boxrows=[]
for scheme in (1,2,3):
 for dt in (2.,1.,.5,.25,.125):
  for end in (2.,10.):
   a,ov=box(128,scheme,dt,end);k=np.arange(1,len(a)+1);tau=end/2;ref=tau**(k-1)/(1+tau)**(k+1)
   # reference Ntot and M2 analytic, no tuning
   num=abs(a.sum()-1/(1+tau))/(1/(1+tau));m2=abs(np.dot(a,k*k)-(1+2*tau))/(1+2*tau);mass=abs(np.dot(a,k)+ov-1)
   boxrows.append(dict(scheme=scheme,dt=dt,end=end,N_error=num,M2_error=m2,mass_error=mass,PSD_L1=float(np.abs(a-ref).sum()),overflow=ov,reference_N=float(1/(1+tau)),calculated_N=float(a.sum()),PSD=a.tolist(),PSD_reference=ref.tolist(),pass_mass=bool(mass<1e-10),pass_N_M2=bool(max(num,m2)<.03)))
json.dump(pairs,open('local-controls.json','w'),indent=2);json.dump(boxrows,open('constant-box-results.json','w'),indent=2)
print('one pair and exact pair',len(pairs),sum(r['passed'] for r in pairs),[r for r in pairs if not r['passed']])
for r in boxrows:
 if r['end']==10.:print('box',r['scheme'],r['dt'],r['N_error'],r['M2_error'],r['mass_error'],r['overflow'])
