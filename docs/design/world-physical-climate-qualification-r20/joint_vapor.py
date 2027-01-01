"""Coupled implicit two-phase exchange under the same R15 continuum closure.
Unknowns final vapor mass and T. Damped Newton with analytic Jacobian.
Failure is explicit; no saturation adjustment or arbitrary clipping.
"""
import math,numpy as np
from numba import njit
from vapor_physics import props,saturation,growth_coefficient,evolved_mass
from mixed_column import CPD,CPV,CPL,CPI,LOFF,IOFF,EPS,RV
@njit
def evaluate(old,a,dt,v,T,md,p,H,total,fixed):
    ev=p*v/(EPS*md+v);dedv=p*EPS*md/(EPS*md+v)**2
    masses=fixed.copy();Mv=np.zeros(2);Mt=np.zeros(2)
    for q in range(2):
        es=saturation(T,q==1);S=ev/es-1.;L=LOFF-(IOFF if q==1 else 0.)+(CPV-(CPI if q==1 else CPL))*T
        Sv=dedv/es;St=-(S+1.)*L/(RV*T*T)
        for j in range(old.shape[1]):
            n,m,r,vol=old[q,j]
            if n<=0 or m<=0:continue
            z=(m/n)**(2/3)+a[q,j]*dt*S
            if z>0:
                rt=math.sqrt(z);masses[q]+=n*z*rt
                deriv=n*1.5*a[q,j]*dt*rt
                Mv[q]+=deriv*Sv;Mt[q]+=deriv*St
    cap=CPD*md+CPV*v+CPL*masses[0]+CPI*masses[1]
    f1=v+masses.sum()-total
    f2=T*cap+LOFF*v+IOFF*masses[1]-H
    j11=1+Mv.sum();j12=Mt.sum()
    j21=T*(CPV+CPL*Mv[0]+CPI*Mv[1])+LOFF+IOFF*Mv[1]
    j22=cap+T*(CPL*Mt[0]+CPI*Mt[1])+IOFF*Mt[1]
    return f1,f2,j11,j12,j21,j22
@njit
def solve(old,a,dt,v0,T0,md,p,H,fixed):
    total=v0+old[:,:,1].sum()+fixed.sum()
    v=v0;T=T0
    # use relative water and relative enthalpy residuals, no absolute drift
    sw=max(total,1e-30);se=max(abs(H),CPD*md)
    for it in range(32):
        f1,f2,j11,j12,j21,j22=evaluate(old,a,dt,v,T,md,p,H,total,fixed)
        norm=max(abs(f1)/sw,abs(f2)/se)
        if norm<2e-13:return v,T,True,it,norm
        det=j11*j22-j12*j21
        if not np.isfinite(det) or det<=0:break
        dv=(-f1*j22+j12*f2)/det;dT=(j21*f1-j11*f2)/det
        step=1.;accepted=False
        for _ in range(25):
            vn=v+step*dv;tn=T+step*dT
            if 0<=vn<=total and 160<tn<360:
                g1,g2,_,_,_,_=evaluate(old,a,dt,vn,tn,md,p,H,total,fixed)
                norm2=max(abs(g1)/sw,abs(g2)/se)
                if norm2<norm:v=vn;T=tn;accepted=True;break
            step*=.5
        if not accepted:break
    return v,T,False,32,1.
