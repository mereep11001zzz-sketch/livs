"""Closed periodic movable-partition hydrostatic gas experiment, not atmospheric momentum."""
import math
import numpy as np
from scipy.optimize import brentq
from numpy.polynomial.legendre import leggauss
import thermo119 as t
MIN_W=100.; H0=7000.; GX,GW=leggauss(4)

def parcels(M,theta,q=0.,r=0.):
    a=t.state(M,theta,q,r)
    if len(a)!=2:raise ValueError('two layers per air column')
    return a

def _fast(Mtheta,width,p):
    # Same analytic W119 temperature integral and layer depth, scalar evaluation;
    # independent endpoint readback to W119 verified by tests.
    m0,theta0,q0,_=Mtheta[0];m1,theta1,q1,_=Mtheta[1]
    pt=float(p);height=0.;I=0.
    for M,theta,q in [(m0,theta0,q0),(m1,theta1,q1)]:
        m=M/width; dp=t.G*m;pb=pt+dp
        cp=t.CPD+(t.CPV-t.CPD)*q;R=t.RD+(t.RV-t.RD)*q;k=R/cp
        lr=math.log(pt/pb);Tb=theta*(pb/t.P0)**k
        dz=cp/t.G*Tb*(-math.expm1(k*lr))
        mean=Tb*(-math.expm1((k+1)*lr))/((k+1)*dp/pb)
        height+=dz;I+=R*m*mean;pt=pb
    return height,I

def _p_for_height(a,w,H):
    if not np.isfinite([w,H]).all() or w<=MIN_W or H<=0:raise ValueError('positive width > minimum and height')
    f=lambda p:_fast(a,w,p)[0]-H
    lo,hi=1.,1e8
    if f(lo)*f(hi)>0:raise ValueError('no finite positive pressure solution')
    return brentq(f,lo,hi,xtol=1e-8,rtol=1e-14,maxiter=100)

def read_column(a,w,H):
    a=t.validate(a);p=_p_for_height(a,w,H)
    col=a.copy();col[:,0]/=w
    C=t.column(col,p)
    I=float(C['R']@(col[:,0]*C['Tmean']))
    if abs(C['height']-H)>1e-7:raise ValueError('lid closure')
    return dict(p=p,I=I,air_energy=w*C['E'],internal=w*C['internal'].sum(),potential=w*C['potential'].sum(),height=C['height'],C=C)

def I_at(a,w,H):
    p=_p_for_height(a,w,H)
    return _fast(a,w,p)[1]

def avg_I(a,w0,w1,H,order=4):
    if w0==w1:return I_at(a,w0,H)
    if order==4:X,W=GX,GW
    else:X,W=leggauss(order)
    return float(.5*sum(w*I_at(a,(w0+w1)/2+(w1-w0)/2*x,H) for x,w in zip(X,W)))

def widths(s):
    d=s['d']
    return s['base']+np.roll(d,-1)-d

def make(air,base=1000.,v=0.,Mwall=2.e7,H=H0,d=0.):
    a=np.array([t.validate(x) for x in air]);n=len(a)
    if a.shape!=(n,2,4) or n<3:raise ValueError('>=3 two-layer columns')
    s=dict(air=a.copy(),base=np.broadcast_to(np.array(base,float),(n,)).copy(),v=np.broadcast_to(np.array(v,float),(n,)).copy(),wall_mass=np.broadcast_to(np.array(Mwall,float),(n,)).copy(),d=np.broadcast_to(np.array(d,float),(n,)).copy(),H=float(H))
    if not np.isfinite(np.r_[s['base'],s['v'],s['wall_mass'],s['d'],H]).all() or np.any(s['wall_mass']<=0):raise ValueError('finite positive mass')
    for a,w in zip(s['air'],widths(s)):read_column(a,w,H)
    return s

def totals(s):
    C=[read_column(a,w,s['H']) for a,w in zip(s['air'],widths(s))]
    air=np.sum([c['air_energy'] for c in C]);K=.5*np.sum(s['wall_mass']*s['v']**2)
    m=s['air'][...,0];q=s['air'][...,2];r=s['air'][...,3]
    return dict(air=float(air),K=float(K),total=float(air+K),mass=float(m.sum()),water=float(np.sum(m*q)),dry=float(np.sum(m*(1-q))),tracer=float(np.sum(m*r)),momentum=float(s['wall_mass']@s['v']),width=float(widths(s).sum()),columns=C)

def _copy(s):return {k:v.copy() if isinstance(v,np.ndarray) else v for k,v in s.items()}

def pressure_step(s,dt,external_force=0.,quadrature_order=4):
    if not np.isfinite(dt) or dt<=0:raise ValueError('positive dt')
    n=len(s['air']);fext=np.broadcast_to(np.asarray(external_force,float),(n,))
    if not np.isfinite(fext).all():raise ValueError('finite external force')
    w0=widths(s);v0=s['v'];M=s['wall_mass'];H=s['H'];d=dt*v0
    def evaluate(delta):
        w1=w0+np.roll(delta,-1)-delta
        if np.any(w1<=MIN_W):raise ValueError('width limit')
        I=np.array([avg_I(a,x0,x1,H,quadrature_order) for a,x0,x1 in zip(s['air'],w0,w1)])
        F=np.roll(I,1)-I;v1=v0+dt*(F+fext)/M
        return w1,I,F,v1,dt*(v0+v1)/2
    for it in range(100):
        w1,I,F,v1,next_d=evaluate(d)
        err=np.max(abs(next_d-d))
        if err<1e-12:break
        d=next_d
    else:raise ValueError('implicit pressure step non-convergent')
    w1,I,F,v1,next_d=evaluate(d)
    out=_copy(s);out['d']+=d;out['v']=v1
    if np.max(abs(widths(out)-w1))>1e-8:raise ValueError('width closure')
    return out,dict(displacement=d,pressure=I,force=F,external_force=fext.copy(),gas_work=-I*(w1-w0),wall_pressure_work=F*d,external_work=fext*d,midpoint_error_m=float(np.max(abs(next_d-d))),iterations=it+1)

def heat_column(a,w,H,Q):
    """Prescribed heat deposited by common positive θ scaling at fixed width/lid."""
    A=read_column(a,w,H);target=A['air_energy']+Q
    if not np.isfinite(Q) or target<=0:raise ValueError('invalid heat')
    if Q==0:return a.copy()
    # For each trial pressure depth scales linearly in theta; choose scale to
    # satisfy rigid lid, then root-find energy. No external piston work.
    col=a.copy();col[:,0]/=w
    def candidate(p):
        h,_=_fast(a,w,p);scaled=col.copy();scaled[:,1]*=H/h
        C=t.column(scaled,p)
        return scaled,w*C['E']
    p=brentq(lambda p:candidate(p)[1]-target,1.,1e8,xtol=1e-8,rtol=1e-14,maxiter=100)
    b,E=candidate(p);b[:,0]*=w
    # Preserve the exact original parcel masses rather than round-trip multiplication.
    b[:,0]=a[:,0];t.validate(b)
    C=read_column(b,w,H)
    if abs(C['air_energy']-target)/max(1.,abs(target))>1e-11:raise ValueError('heat target residual')
    return b

def step(s,dt,drag=0.,external_force=0.,external_heat=0.):
    n=len(s['air']);drag=np.broadcast_to(np.asarray(drag,float),(n,));Qext=np.broadcast_to(np.asarray(external_heat,float),(n,))
    if not np.isfinite(np.r_[drag,Qext]).all() or np.any(drag<0):raise ValueError('nonnegative finite drag and finite heat')
    P,L=pressure_step(s,dt,external_force)
    # Edge j between walls j, j+1. Force on j = drag_j*(v_j+1-v_j).
    Lap=np.zeros((n,n))
    for j,c in enumerate(drag):
        k=(j+1)%n;Lap[j,j]+=c;Lap[k,k]+=c;Lap[j,k]-=c;Lap[k,j]-=c
    M=np.diag(s['wall_mass']);v0=P['v']
    v1=np.linalg.solve(M+dt/2*Lap,(M-dt/2*Lap)@v0) if np.any(drag) else v0.copy()
    vm=(v0+v1)/2
    Qdrag=dt*drag*(np.roll(vm,-1)-vm)**2
    out=_copy(P);out['v']=v1
    w=widths(P)
    for i in range(n):
        out['air'][i]=heat_column(P['air'][i],w[i],P['H'],Qdrag[i]+dt*Qext[i])
    L.update(drag_heat=Qdrag,external_heat=dt*Qext,velocity_predrag=v0,velocity_postdrag=v1,drag_force_mid=-Lap@vm,postpressure=P)
    return out,L
