"""Local pressure-balanced, reversible, adiabatic parcel (per kg total mass).
No entrainment/fallout or evolving ambient pressure; no imposed acceleration or heating.
"""
import math
import numpy as np
G=9.81; T0=273.16; ET=611.657; RD=287.05; RV=461.5
CPD=1004.; CPV=1850.; CL=4186.; CI=2106.; LV0=2.5008e6; LF0=333550.

def es(T,phase):
 c,L=(CL,LV0) if phase=='l' else (CI,LV0+LF0)
 dc=CPV-c
 return ET*math.exp((L-dc*T0)/RV*(1/T0-1/T)+dc/RV*math.log(T/T0))

def phase_at(T,p,q,phase):
 e=es(T,phase)
 v=min(q,(1-q)*RD/RV*e/(p-e)) if e<p else q
 c=q-v
 return v,c if phase=='l' else 0.,c if phase=='i' else 0.

def h_at(T,q,v,l,i):
 dt=T-T0
 return (1-q)*CPD*dt+v*(LV0+CPV*dt)+l*CL*dt+i*(-LF0+CI*dt)

def thermodynamic(T,p,q,v,l,i):
 a=T*((1-q)*RD+v*RV)/p
 return T,v,l,i,a,h_at(T,q,v,l,i),v*RV*T/a/es(T,'l' if T>=T0 else 'i')

def equil(p,q,H):
 if not (p>0 and 0<=q<1):raise ValueError('invalid composition/pressure')
 Tv=T0+(H-q*LV0)/((1-q)*CPD+q*CPV)
 if not 200<=Tv<=350 and not q:raise ValueError('dry range')
 if 200<=Tv<=350 and phase_at(Tv,p,q,'l' if Tv>=T0 else 'i')[0]==q:
  return thermodynamic(Tv,p,q,q,0.,0.)
 v,l,i=phase_at(T0,p,q,'i'); hi=h_at(T0,q,v,l,i); hl=hi+i*LF0
 if hi<=H<=hl:
  l=(H-hi)/LF0;i=q-v-l
  return thermodynamic(T0,p,q,v,l,i)
 phase='i' if H<hi else 'l'; lo,up=(200.,T0) if phase=='i' else (T0,350.)
 for _ in range(45):
  T=(lo+up)*.5; masses=phase_at(T,p,q,phase)
  if h_at(T,q,*masses)<H:lo=T
  else:up=T
 T=(lo+up)*.5; masses=phase_at(T,p,q,phase)
 s=thermodynamic(T,p,q,*masses)
 if abs(s[5]-H)>1e-6:raise ArithmeticError('enthalpy root')
 return s

def env(z,Tbase,L,pbase=100000.):
 T=Tbase-L*z
 p=pbase*(T/Tbase)**(G/(RD*L)) if L!=0 else pbase*math.exp(-G*z/(RD*Tbase))
 return T,p,p/(RD*T)

def inicial(Tenv,RH,p=100000.):
 # Match parcel total density AND p to dry environment. Temperatures must differ.
 lo,hi=Tenv-15,Tenv
 for _ in range(60):
  T=(lo+hi)/2;e=RH*es(T,'l' if T>=T0 else 'i')
  dv=e/(RV*T);dd=(p-e)/(RD*T);rho=dd+dv
  if rho>p/(RD*Tenv):lo=T
  else:hi=T
 return T,dv/(dd+dv),h_at(T,dv/(dd+dv),dv/(dd+dv),0,0)

def rhs(y,q,Tenv,L):
 z,w,H=y; Te,p,rhoe=env(z,Tenv,L); T,v,l,i,a,_,RH=equil(p,q,H)
 b=G*(a*rhoe-1)
 return np.array([w,b,-a*G*rhoe*w])

def rk(y,dt,fn):
 k1=fn(y);k2=fn(y+dt*k1*.5);k3=fn(y+dt*k2*.5);k4=fn(y+dt*k3)
 return y+dt/6*(k1+2*k2+2*k3+k4)

def sample(t,y,q,Tenv,L):
 z,w,H=y; Te,p,rhoe=env(z,Tenv,L);T,v,l,i,a,H2,RH=equil(p,q,H)
 return [t,z,w,H,Te,p,rhoe,T,v,l,i,a,RH,G*(a*rhoe-1),H+.5*w*w+G*z,H2-H]

def motion(Tenv,L,RH,dt=1.,w0=8.,zmax=4500.,seconds=1000.):
 T,q,H=inicial(Tenv,RH);y=np.array([0.,w0,H]); rows=[sample(0,y,q,Tenv,L)]
 fn=lambda y:rhs(y,q,Tenv,L)
 reason='time'
 for n in range(round(seconds/dt)):
  yn=rk(y,dt,fn); frac=1.
  if yn[0]>=zmax or yn[0]<0:
   target=zmax if yn[0]>=zmax else 0.
   lo,hi=0.,1.
   for _ in range(24):
    f=(lo+hi)/2; yy=rk(y,dt*f,fn)
    if (yy[0]<target)==(target==zmax):lo=f
    else:hi=f
   frac=(lo+hi)/2;yn=rk(y,dt*frac,fn)
   reason='upper_bound' if target else 'return'
  y=yn;rows.append(sample((n+frac)*dt,y,q,Tenv,L))
  if reason!='time':break
 return q,np.array(rows),reason

def path(Tenv,L,RH,dz):
 T,q,H=inicial(Tenv,RH); y=np.array([H]);rows=[]
 def dh(z,y):
  Te,p,rhoe=env(z,Tenv,L);a=equil(p,q,y[0])[4]
  return np.array([-a*G*rhoe])
 zz=np.r_[np.arange(0,4500+dz,dz),np.arange(4500-dz,-dz,-dz)]
 rows.append(sample(0,[0,0,H],q,Tenv,L))
 for n,(z,zn) in enumerate(zip(zz[:-1],zz[1:])):
  step=zn-z;k1=dh(z,y);k2=dh(z+step/2,y+step/2*k1);k3=dh(z+step/2,y+step/2*k2);k4=dh(zn,y+step*k3)
  y+=step/6*(k1+2*k2+2*k3+k4)
  rows.append(sample(n+1,[zn,0,y[0]],q,Tenv,L))
 return q,np.array(rows)
