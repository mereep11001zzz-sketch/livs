"""Two dry hydrostatic compartments + massive vertical piston; not fluid vertical dynamics."""
import math
import numpy as np
from scipy.optimize import brentq
from numpy.polynomial.legendre import leggauss
import thermo119 as t
MIN_H=100.;G=t.G;CP=t.CPD;R=t.RD;CV=CP-R;KAPPA=R/CP;P0=t.P0
X4,W4=leggauss(4)

def _depth(m,theta,p):
    pb=p+G*m;Tb=theta*(pb/P0)**KAPPA
    return CP/G*Tb*(-math.expm1(KAPPA*math.log(p/pb)))
def _p_for_depth(m,theta,h):
    if not np.isfinite([m,theta,h]).all() or min(m,theta)<=0 or h<=MIN_H:raise ValueError('positive mass/theta and compartment depth >100m')
    f=lambda p:_depth(m,theta,p)-h
    if f(1.)*f(1e8)>0:raise ValueError('no positive hydrostatic root')
    return brentq(f,1.,1e8,xtol=1e-8,rtol=1e-14,maxiter=100)

def layer(m,theta,base,depth):
    p=_p_for_depth(m,theta,depth)
    C=t.column(t.state([m],[theta],0.,0.),p)
    internal=float(C['internal'][0]);localG=float(C['potential'][0]);absoluteG=localG+m*G*base
    if abs(C['height']-depth)>1e-7:raise ValueError('height closure')
    return dict(m=m,theta=theta,p_top=p,p_bottom=p+G*m,z_bottom=base,z_top=base+depth,U=internal,G=absoluteG,E=internal+absoluteG,Tmean=float(C['Tmean'][0]),Ttop=float(C['Ttop'][0]),Tbottom=float(C['Tbottom'][0]),rho_top=float(C['rho_top'][0]),rho_bottom=float(C['rho_bottom'][0]),height_error_m=abs(C['height']-depth))

def read(s):
    x=s['x'];H=s['H'];B=s['B'];m=s['m'];theta=s['theta'];M=s['M']
    L=layer(m[0],theta[0],B,x);U=layer(m[1],theta[1],B+x,H-x)
    Gp=M*G*(B+x);K=.5*M*s['v']**2
    F=L['p_top']-U['p_bottom']-M*G
    return dict(lower=L,upper=U,gas_U=L['U']+U['U'],gas_G=L['G']+U['G'],piston_G=Gp,piston_K=K,total=L['E']+U['E']+Gp+K,force=F)

def force_at(m,theta,H,M,x):
    pl=_p_for_depth(m[0],theta[0],x);pu=_p_for_depth(m[1],theta[1],H-x)+G*m[1]
    return pl-pu-M*G

def equilibrium(m,theta,H,M):
    return brentq(lambda x:force_at(m,theta,H,M,x),MIN_H+1e-3,H-MIN_H-1e-3,xtol=1e-9,rtol=1e-14,maxiter=100)

def make(m=(3500.,2500.),theta=(300.,325.),H=7000.,M=100.,B=0.,x=None,v=0.):
    m=np.asarray(m,float);theta=np.asarray(theta,float)
    if m.shape!=(2,) or theta.shape!=(2,) or not np.isfinite(np.r_[m,theta,H,M,B,v]).all() or min(m)<=0 or min(theta)<=0 or M<=0 or H<=2*MIN_H:raise ValueError('finite positive m,theta,M,H')
    if x is None:x=equilibrium(m,theta,H,M)
    s=dict(m=m.copy(),theta=theta.copy(),H=float(H),M=float(M),B=float(B),x=float(x),v=float(v));read(s)
    return s

def copy(s):return {k:v.copy() if isinstance(v,np.ndarray) else v for k,v in s.items()}

def pressure_integral(s,x0,x1,order=4):
    # return average pressure each side of physical interface, independently of E differences
    X,W=(X4,W4) if order==4 else leggauss(order)
    if min(x0,x1)<=MIN_H or max(x0,x1)>=s['H']-MIN_H:raise ValueError('compartment width/depth bound')
    vals=[]
    for y in ((x0+x1)/2+(x1-x0)/2*X):
        pl=_p_for_depth(s['m'][0],s['theta'][0],y)
        pu=_p_for_depth(s['m'][1],s['theta'][1],s['H']-y)+G*s['m'][1]
        vals.append([pl,pu])
    return .5*W@np.array(vals)

def pressure_step(s,dt,external_force=0.):
    if not np.isfinite([dt,external_force]).all() or dt<=0:raise ValueError('positive finite dt and force')
    d=dt*s['v']
    def calc(d):
        x1=s['x']+d
        pl,pu=pressure_integral(s,s['x'],x1)
        F=pl-pu-s['M']*G
        v1=s['v']+dt*(F+external_force)/s['M']
        return pl,pu,F,v1,dt*(s['v']+v1)/2
    for it in range(120):
        pl,pu,F,v1,d1=calc(d)
        if abs(d-d1)<1e-11:break
        d=d1
    else:raise ValueError('implicit vertical step non-converged')
    pl,pu,F,v1,d1=calc(d)
    S=copy(s);S['x']+=d;S['v']=float(v1)
    return S,dict(dx=d,p_lower=pl,p_upper=pu,force=F,external_force=float(external_force),gas_work=np.array([-pl*d,pu*d]),piston_pressure_work=(pl-pu)*d,piston_gravity_work=-s['M']*G*d,external_work=external_force*d,midpoint_error_m=abs(d-d1),iterations=it+1)

def heat_theta(m,theta,base,h,Q):
    A=layer(m,theta,base,h)
    if Q==0:return theta
    target=A['E']+Q
    if not np.isfinite(Q) or target<=m*G*base:raise ValueError('nonpositive thermal target')
    # Positive theta solves E at fixed geometry; scale T profile so mass/height hold.
    def candidate(p):
        th=theta*h/_depth(m,theta,p)
        C=t.column(t.state([m],[th],0.,0.),p)
        return th,float(C['E']+m*G*base)
    p=brentq(lambda p:candidate(p)[1]-target,1.,1e8,xtol=1e-8,rtol=1e-14,maxiter=100)
    th,E=candidate(p)
    if th<=0 or abs(layer(m,th,base,h)['E']-target)/max(1.,abs(target))>1e-11:raise ValueError('heat solve residual')
    return th

def step(s,dt,drag=0.,external_force=0.,external_heat=(0.,0.),deposit_fraction=.5):
    Qext=np.asarray(external_heat,float)
    if Qext.shape!=(2,) or not np.isfinite(np.r_[drag,Qext,deposit_fraction]).all() or drag<0 or not 0<=deposit_fraction<=1:raise ValueError('invalid drag/heat')
    P,L=pressure_step(s,dt,external_force);v0=P['v'];M=P['M']
    v1=(M-dt*drag/2)/(M+dt*drag/2)*v0
    vm=.5*(v0+v1);Qdrag=dt*drag*vm**2
    Q=Qdrag*np.array([deposit_fraction,1-deposit_fraction])+dt*Qext
    S=copy(P);S['v']=float(v1)
    for i,(base,h) in enumerate([(S['B'],S['x']),(S['B']+S['x'],S['H']-S['x'])]):
        S['theta'][i]=heat_theta(S['m'][i],S['theta'][i],base,h,Q[i])
    L.update(postpressure=P,drag_heat=Qdrag,heat_each=Q,external_heat=dt*Qext,drag_force_mid=-drag*vm,velocity_predrag=v0,velocity_postdrag=v1)
    return S,L

def parcel_buoyancy(theta_lower,theta_upper,p_common=70000.):
    """Dry atmospheric parcel diagnostic at common gas pressure, no piston."""
    if min(theta_lower,theta_upper,p_common)<=0 or not np.isfinite([theta_lower,theta_upper,p_common]).all():raise ValueError('positive theta/p')
    Tl=theta_lower*(p_common/P0)**KAPPA;Tu=theta_upper*(p_common/P0)**KAPPA
    rl=p_common/(R*Tl);ru=p_common/(R*Tu)
    # Upward acceleration of lower parcel placed at upper environment and vice versa.
    return dict(lower_up_accel=G*(ru/rl-1),upper_down_accel=G*(rl/ru-1),density_lower=rl,density_upper=ru,theta_delta=theta_upper-theta_lower)
