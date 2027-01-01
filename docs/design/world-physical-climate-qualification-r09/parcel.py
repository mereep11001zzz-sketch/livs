"""Warm liquid-only parcel paths and reversible entropy / open first-law checks.
No entrainment, resolved vertical velocity or spatial convection in this module."""
import numpy as np
from scipy.optimize import brentq
from r08_hydrostatic import G,TR,PREF,CPD,CPV,CPL,RD,RV,LV0,LOFF,DLCP,saturation_pressure
EPS=RD/RV
def latent(T):return LOFF+DLCP*T
def rs(T,p):
 e=saturation_pressure(T)
 if np.any(e>=p):raise ValueError('gas pressure domain')
 return EPS*e/(p-e)
def r_from_RH(T,p,RH):
 e=RH*saturation_pressure(T);return EPS*e/(p-e)
def density_T(T,rv,rl=0):return T*(1+rv/EPS)/(1+rv+rl)
def H(T,rv,rl):return (CPD+CPV*rv+CPL*rl)*T+LOFF*rv
def entropy(T,p,rv,rl):
 e=p*rv/(EPS+rv);pd=p-e
 # same entropy reference as R08 independent saturation law
 return CPD*np.log(T/TR)-RD*np.log(pd/PREF)+rv*(CPL*np.log(T/TR)+latent(T)/T-RV*np.log(e/saturation_pressure(T)))+rl*CPL*np.log(T/TR)
def dry_k(r):return (RD+RV*r)/(CPD+CPV*r)
def lcl(p0,T0,r0):
 if r0<=0:return None
 f=lambda p:rs(T0*(p/p0)**dry_k(r0),p)-r0
 if f(p0)<-1e-11:raise ValueError('initial supersaturation')
 if abs(f(p0))<1e-12:return p0,T0,0.
 # Limit the analytic root search to thermodynamically positive gas temperatures.
 pc=brentq(f,p0*.08,p0,xtol=1e-9);tc=T0*(pc/p0)**dry_k(r0)
 return pc,tc,(CPD+CPV*r0)/(1+r0)*(T0-tc)/G
def saturated_rhs(p,T,r0,retain):
 e=saturation_pressure(T);s=rs(T,p);de=e*latent(T)/(RV*T*T)
 rt=EPS*p*de/(p-e)**2;rp=-EPS*e/(p-e)**2
 rl=r0-s if retain else 0.
 Tp=((RD+RV*s)*T/p-latent(T)*rp)/(CPD+CPV*s+CPL*rl+latent(T)*rt)
 dr=rp+rt*Tp
 vol=(RD+RV*s)*T/p
 # Open path exports liquid with its enthalpy at local T.
 exp=-CPL*T*dr if not retain else 0.
 return np.array([Tp,vol,exp])
def path(p0,T0,r0,p1,retain,n=512):
 if not 0<p1<=p0:raise ValueError('upward pressure path only')
 q=lcl(p0,T0,r0);dryT=T0*(p1/p0)**dry_k(r0)
 h0=H(T0,r0,0.)
 if q is None or p1>=q[0]:
  return {'p':p1,'T':dryT,'rv':r0,'rl':0.,'exported':0.,'work':H(dryT,r0,0.)-h0,'export_H':0.,'firstlaw_relative':0.,'water_residual':0.,'entropy_error':0.}
 pc,tc,zc=q
 if tc<250:raise ValueError('liquid-only limit')
 y=np.array([tc,H(tc,r0,0.)-h0,0.]);dp=(p1-pc)/n
 for i in range(n):
  pp=pc+i*dp
  def f(p,s):return saturated_rhs(p,s[0],r0,retain)
  k1=f(pp,y);k2=f(pp+dp/2,y+dp*k1/2);k3=f(pp+dp/2,y+dp*k2/2);k4=f(pp+dp,y+dp*k3)
  y+=dp*(k1+2*k2+2*k3+k4)/6
  if y[0]<250:raise ValueError('liquid-only limit')
 T,work,export_H=y;rv=float(rs(T,p1));rl=r0-rv if retain else 0.;export=r0-rv-rl
 err=(H(T,rv,rl)-h0-work+export_H)/h0
 se=0.
 if retain:
  s0=entropy(T0,p0,r0,0.)
  root=brentq(lambda temp:entropy(temp,p1,rs(temp,p1),r0-rs(temp,p1))-s0,250,tc,xtol=1e-11)
  se=abs(root-T)
 return {'p':p1,'T':float(T),'rv':rv,'rl':rl,'exported':export,'work':float(work),'export_H':float(export_H),'firstlaw_relative':float(err),'water_residual':r0-rv-rl-export,'entropy_error':float(se)}
