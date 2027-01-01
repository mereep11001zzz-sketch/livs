"""R15 Maxwell/Mason continuum thermal/diffusional resistance.
Frozen per-step geometry, ventilation and transport coefficients. Implicit
local end-state saturation; fixed mass-shape exponent 1/3 over one step.
Not particle habit evolution or measured attachment kinetics.
"""
import math
from numba import njit
from mixed_column import CPD,CPV,CPL,CPI,TR,LOFF,IOFF,RD,RV,EPS
@njit
def saturation(T,ice):
    off=LOFF-(IOFF if ice else 0.)
    dc=CPV-(CPI if ice else CPL)
    return 611.21*math.exp(off/RV*(1/TR-1/T)+dc/RV*math.log(T/TR))
@njit
def props(T,p,ev,ice):
    # WRF 4.5.2 P3 transport properties, exact scalar expressions
    mu=1.496e-6*T**1.5/(T+120.)
    dv=8.794e-5*T**1.81/p
    ka=1.414e3*mu
    rho=(p-ev)/(RD*T)+ev/(RV*T)
    L=LOFF-(IOFF if ice else 0.)+(CPV-(CPI if ice else CPL))*T
    es=saturation(T,ice)
    resistance=RV*T/(dv*es)+L/(ka*T)*(L/(RV*T)-1.)
    return mu,dv,ka,rho,L,es,resistance
@njit
def ventilation(D,V,mu,dv,rho):
    # Smooth low-Re and high-Re spherical proxy, no extrapolation claim
    x=(mu/(rho*dv))**(1/3)*math.sqrt(max(0.,rho*V*D/mu))
    return 1.+.108*x*x if x<1.4 else .78+.308*x
@njit
def growth_coefficient(m,D,V,T,p,ev,ice,choice):
    # choice 1: C=D/2, no ventilation; 2: ventilated sphere;
    # 3: ice C=.3D sensitivity, not a validated habit law.
    mu,dv,ka,rho,L,es,resistance=props(T,p,ev,ice)
    C=D*.5
    if ice and choice==3:C=D*.3
    f=ventilation(D,V,mu,dv,rho) if choice>=2 else 1.
    if ice and choice==4:
        # Westbrook aggregate capacitance range .25-.28 D,
        # Hall-Pruppacher ventilation with D substituted for L* (Field 2008).
        # This aggregate proxy is not validated for pristine/rimed ice.
        C=D*.26
        x=(mu/(rho*dv))**(1/3)*math.sqrt(max(0.,rho*V*D/mu))
        f=1.+.14*x*x if x<1. else .86+.28*x
    # dm/dt = 4*pi*C*f*S/resistance; integrate m^(2/3) with
    # fixed C/m^(1/3), holding environmental coefficients frozen.
    return (2./3)*4*math.pi*(C/m**(1/3))*f/resistance
@njit
def evolved_mass(m,a,dt,S):
    k=m**(2./3)+a*dt*S
    return max(0.,k)**1.5 if k>0 else 0.
@njit
def saturation_ratio(v,md,T,p,ice):
    ev=p*v/(EPS*md+v)
    return ev/saturation(T,ice)-1.
@njit
def implicit_mass(old,mask,ms,coef,dt,S0,v,md,H,wc,wi,p,ice):
    # Given S_eff, compute end mass, v and H; solve S_eff=S_end.
    # Bisection between zero and initial supersaturation retains correct sign.
    if abs(S0)<1e-14:return 0.,0.
    lo=min(0.,S0);hi=max(0.,S0)
    for _ in range(40):
        S=(lo+hi)*.5;delta=0.
        for j in range(len(ms)):
            if mask[j]:
                delta+=old[j,0]*(evolved_mass(ms[j],coef[j],dt,S)-ms[j])
        vp=v-delta
        if vp<0.:
            hi=S
            continue
        c=wc+(0. if ice else delta);i=wi+(delta if ice else 0.)
        cp=CPD*md+CPV*vp+CPL*c+CPI*i
        T=(H-LOFF*vp-IOFF*i)/cp
        residual=S-saturation_ratio(vp,md,T,p,ice)
        if residual>0:hi=S
        else:lo=S
    S=(lo+hi)*.5
    return S,hi-lo
