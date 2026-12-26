"""Quasi-static hydrostatic pressure-column endpoint thermodynamics; not weather dynamics."""
import numpy as np
from numpy.polynomial.legendre import leggauss
G=9.81; P0=100000.; CPD=1004.; CPV=1850.; RD=287.05; RV=461.5; EV=2.5e6

def state(m,theta,q=0,r=0):
    m=np.asarray(m,float)
    theta,q,r,_=np.broadcast_arrays(np.asarray(theta,float),np.asarray(q,float),np.asarray(r,float),m)
    a=np.stack((m,theta,q,r),axis=-1); return validate(a)

def validate(a):
    a=np.asarray(a,float)
    if a.ndim!=2 or a.shape[1]!=4 or len(a)==0 or not np.isfinite(a).all():raise ValueError('Nx4 finite')
    m,theta,q,r=a.T
    if np.any(m<=0) or np.any(theta<=0) or np.any(q<0) or np.any(q>1) or np.any(r<0) or np.any(r>1):raise ValueError('positive mass/theta, q/r in [0,1]')
    return a

def column(a,p_top):
    a=validate(a);m,theta,q,r=a.T
    if not np.isfinite(p_top) or p_top<=0:raise ValueError('positive top pressure')
    p=np.r_[p_top,p_top+G*np.cumsum(m)]
    dp=np.diff(p)
    if np.min(dp)<=0 or not np.isfinite(p).all():raise ValueError('unresolved pressure interfaces')
    cp=CPD+(CPV-CPD)*q;R=RD+(RV-RD)*q;cv=cp-R;k=R/cp
    pb=p[1:];pt=p[:-1]
    log_ratio=np.where(dp/pb<.5,np.log1p(-dp/pb),np.log(pt/pb))
    Tb=theta*(pb/P0)**k
    Tt=Tb*np.exp(k*log_ratio)
    Tbar=Tb*(-np.expm1((1+k)*log_ratio))/((1+k)*dp/pb)
    dz=cp/G*Tb*(-np.expm1(k*log_ratio))
    z=np.r_[np.cumsum(dz[::-1])[::-1],0.]
    eint=m*(cv*Tbar+EV*q)
    eg=m*(G*z[1:]+cp*(Tb-Tbar))
    H=m*(cp*Tbar+EV*q)
    rho_top=pt/(R*Tt);rho_bottom=pb/(R*Tb)
    if not np.isfinite(np.r_[Tt,Tb,Tbar,rho_top,rho_bottom,dz,eint,eg,H]).all() or np.any(np.r_[Tt,Tb,Tbar,rho_top,rho_bottom,dz,eint]<=0) or np.any(eg<0):raise ValueError('invalid hydrostatic state')
    return dict(p=p,z=z,Ttop=Tt,Tbottom=Tb,Tmean=Tbar,rho_top=rho_top,rho_bottom=rho_bottom,dz=dz,cp=cp,R=R,cv=cv,k=k,internal=eint,potential=eg,enthalpy=H,E=float(np.sum(eint+eg)),height=float(z[0]),mass=float(m.sum()),water=float(m@q),dry=float(m@(1-q)),tracer=float(m@r))

def piston(a,p_start,p_end,order=32,segments=1):
    A=column(a,p_start);B=column(a,p_end)
    # Independent work integration from derivative of layer heights.
    x,w=leggauss(order);bounds=np.linspace(p_start,p_end,segments+1)
    work=0.
    for lo,hi in zip(bounds[:-1],bounds[1:]):
        pp=(hi+lo)/2+(hi-lo)/2*x
        f=[]
        for p in pp:
            C=column(a,p)
            dHdp=np.sum(C['R']/G*(C['Tbottom']/C['p'][1:]-C['Ttop']/C['p'][:-1]))
            f.append(-p*dHdp)
        work+=float((hi-lo)/2*(w@f))
    return B,dict(work=work,delta_internal=float(np.sum(B['internal']-A['internal'])),delta_potential=float(np.sum(B['potential']-A['potential'])),delta_E=B['E']-A['E'],delta_height=B['height']-A['height'])

def heat_const_pressure(a,p_top,heat):
    a=validate(a);A=column(a,p_top)
    heat=np.broadcast_to(np.asarray(heat,float),(len(a),))
    if not np.isfinite(heat).all():raise ValueError('invalid heat')
    b=a.copy()
    # Integrated heat = change of pressure-layer enthalpy; cp, dp and q fixed.
    sensible=A['enthalpy']-EV*a[:,0]*a[:,2]
    b[:,1]=a[:,1]*(1+heat/sensible)
    B=column(b,p_top)
    return b,B,dict(heat=float(heat.sum()),work=-p_top*(B['height']-A['height']),delta_E=B['E']-A['E'],layer_heat=heat.copy())

def _bisect(fn,lo,hi):
    flo=fn(lo);fhi=fn(hi)
    if flo==0:return lo
    if fhi==0:return hi
    if not np.isfinite([flo,fhi]).all() or np.signbit(flo)==np.signbit(fhi):raise ValueError('unbracketed physical solution')
    for i in range(100):
        mid=(lo+hi)/2;f=fn(mid)
        if f==0 or hi-lo<=2e-14*max(1.,mid):return mid
        if np.signbit(f)==np.signbit(flo):lo=mid;flo=f
        else:hi=mid
    return (lo+hi)/2

def pressure_for_height(a,height):
    if not np.isfinite(height) or height<=0:raise ValueError('positive fixed height')
    # finite validated bracket, ideal-gas hydrostatic test domain; not vacuum or high-pressure valid atmosphere
    return _bisect(lambda p:column(a,p)['height']-height,1.,1e8)

def swap_at_fixed_lid(a,p_top,i,j,reservoir):
    a=validate(a);A=column(a,p_top)
    if not np.isfinite(reservoir) or reservoir<0 or i==j or not(0<=i<len(a) and 0<=j<len(a)):raise ValueError('invalid swap/reservoir')
    b=a.copy();b[[i,j]]=b[[j,i]]
    p=pressure_for_height(b,A['height']); B=column(b,p)
    # Prescribed reversible parcel displacement, no mechanical solver. Endpoint energy
    # difference is exact required internal mechanical work; reservoir must supply it.
    work=B['E']-A['E'];remaining=reservoir-work
    if remaining<0:raise ValueError('insufficient mechanical reservoir')
    return b,p,B,dict(initial_reservoir=float(reservoir),final_reservoir=float(remaining),work_to_atmosphere=float(work),delta_E=float(work),external_work=0.,heat=0.)

def mix_unstable_rigid(a,p_top):
    a=validate(a);A=column(a,p_top);m,theta,q,r=a.T
    if not np.all(q==q[0]):raise ValueError('constant frozen composition required for entropy test')
    if not np.any(np.diff(theta)>0):raise ValueError('not convectively unstable')
    # Fully mixed dry/moist fixed-q endpoint (uniform theta), closed rigid lid, energy target.
    b=state(m,np.ones_like(theta),q,np.full_like(r,m@r/m.sum()))
    def candidate(p):
        unit=column(b,p)
        c=b.copy();c[:,1]*=A['height']/unit['height']
        return c,column(c,p)
    p=_bisect(lambda p:candidate(p)[1]['E']-A['E'],1.,1e8)
    c,B=candidate(p)
    # Entropy difference at same composition; arbitrary entropy reference cancels.
    dS=float(np.sum(m*A['cp']*np.log(c[:,1]/theta)))
    if dS<0:raise ValueError('closed convective equilibrium decreases entropy')
    return c,p,B,dict(delta_E=B['E']-A['E'],delta_entropy_J_m2_K=dS,external_heat=0.,external_work=0.)

def from_w118(U,p_top):
    """Bridge W118 extensive m,Q,R,H (cp=1004 fixed) to mean T, θ, q,r.
    Preserve m,Q,R and mean temperature, NOT the approximate W118 enthalpy value.
    """
    U=np.asarray(U,float)
    if U.ndim!=2 or U.shape[1]!=4 or not np.isfinite(U).all() or np.any(U[:,0]<=0):raise ValueError('invalid W118 layer state')
    m,Q,R,H=U.T;q=Q/m;r=R/m
    T=(H-EV*Q)/(CPD*m)
    a=state(m,np.ones_like(m),q,r)
    mean=column(a,p_top)['Tmean'];a[:,1]=T/mean
    return validate(a)
