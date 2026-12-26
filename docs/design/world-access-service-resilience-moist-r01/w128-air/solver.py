"""W126 unchanged hydrostatic dynamics with optional bounded MUSCL water fraction.
Acceleration uses safeguarded warm Newton roots with original W126 fallback.
No artificial source or post-update correction to conserved state."""
import numpy as np
import flow as F
import moist125 as m
import air124_wall as b
orig_eq=F.eq_fast
orig_mix=F.face_mix
orig_faces=F.faces

def sat(T):
    dc=m.CPV-m.CL
    log=m.ET*np.exp((m.LV0-dc*m.T0)/m.RV*(1/m.T0-1/T)+dc/m.RV*np.log(T/m.T0))
    r=log/(m.RV*T)
    dr=r*((m.LV0-dc*m.T0)/(m.RV*T*T)+dc/(m.RV*T)-1/T)
    return r,dr

def warmroot(lo,hi,fn,x):
    for _ in range(10):
        y,dy=fn(x)
        lo=np.where(y<0,x,lo);hi=np.where(y>0,x,hi)
        xn=x-y/dy
        x=np.where((xn>=lo)&(xn<=hi),xn,(lo+hi)*.5)
    return x,fn(x)[0]

def eq(d,W,U):
    d,W,U=np.broadcast_arrays(d,W,U)
    if np.any(d<=0) or np.any(W<0) or not np.isfinite(np.stack([d,W,U])).all():return orig_eq(d,W,U)
    T=m.T0+(U-W*m.UV0)/(d*m.CVD+W*m.CVV)
    good=(T>=m.MIN_T)&(T<=m.MAX_T)
    unsat=good&(W<=m.rsat(np.where(good,T,m.T0)))
    T=T.copy();v=W.copy();l=np.zeros_like(v);i=np.zeros_like(v)
    warm=(~unsat)&(U>m.energies_at(m.T0,d,W,'liquid'))&(U<=m.energies_at(m.MAX_T,d,W,'liquid'))
    if warm.any():
        dd,ww,uu=d[warm],W[warm],U[warm]
        def fn(tt):
            s,ds=sat(tt); vv=np.minimum(s,ww);dv=np.where(s<ww,ds,0)
            de=tt-m.T0; e=dummy=dd*m.CVD*de+vv*(m.UV0+m.CVV*de)+(ww-vv)*m.CL*de
            return e-uu,dd*m.CVD+vv*m.CVV+(ww-vv)*m.CL+dv*(m.UV0+(m.CVV-m.CL)*de)
        x,res=warmroot(np.full_like(uu,m.T0),np.full_like(uu,m.MAX_T),fn,np.full_like(uu,300.))
        ok=np.abs(res)<1e-8
        idx=np.flatnonzero(warm)
        T.flat[idx[ok]]=x[ok];v.flat[idx[ok]]=np.minimum(ww[ok],sat(x[ok])[0]);l.flat[idx[ok]]=ww[ok]-v.flat[idx[ok]]
        warm.flat[idx[~ok]]=False
    fallback=(~unsat)&(~warm)
    if fallback.any():
        e=orig_eq(d[fallback],W[fallback],U[fallback])
        for z,zz in zip((T,v,l,i),e):z[fallback]=zz
    return T,v,l,i

def mix(M,p,f,liq_share=1.):
    d=M*(1-f);W=M*f
    if np.any(M<=0) or np.any(d<=0) or np.any(W<0) or np.any(p<=0):return orig_mix(M,p,f,liq_share)
    T=p/(d*m.RD+W*m.RV)
    good=(T>=m.MIN_T)&(T<=m.MAX_T)
    unsat=good&(W<=m.rsat(np.where(good,T,m.T0)))
    warm=(~unsat)&(p>(d*m.RD+np.minimum(W,m.rsat(m.T0))*m.RV)*m.T0)&(p<=(d*m.RD+np.minimum(W,m.rsat(m.MAX_T))*m.RV)*m.MAX_T)
    if warm.any():
        dd,ww,pp=d[warm],W[warm],p[warm]
        def fn(tt):
            s,ds=sat(tt);v=np.minimum(ww,s);dv=np.where(s<ww,ds,0.)
            return (dd*m.RD+v*m.RV)*tt-pp,dd*m.RD+v*m.RV+dv*m.RV*tt
        x,res=warmroot(np.full_like(pp,m.T0),np.full_like(pp,m.MAX_T),fn,np.full_like(pp,300.))
        idx=np.flatnonzero(warm);ok=abs(res)<1e-8
        T.flat[idx[ok]]=x[ok];warm.flat[idx[~ok]]=False
    v=np.minimum(W,m.rsat(np.where((unsat|warm),T,m.T0)));v=np.where(unsat,W,v);l=W-v;i=np.zeros_like(l)
    I=m.internal(T,d,v,l,i)+d*m.CVD*m.T0
    c=np.sqrt((1+(d*m.RD+v*m.RV)/(d*m.CVD+v*m.CVV+l*m.CL+i*m.CI))*p/M)
    ph=np.stack([d,v,l,i],-1)/M[...,None]
    dry=f==0;I=np.where(dry,p/(F.GAMMA-1),I);c=np.where(dry,np.sqrt(F.GAMMA*p/M),c)
    bad=~(unsat|warm)
    if bad.any():
        z=orig_mix(M[bad],p[bad],f[bad],np.broadcast_to(liq_share,M.shape)[bad])
        for xx,zz in zip((I,c,ph,T),z):xx[bad]=zz
    return I,c,ph,T

def highfaces(U,a,order=2):
    L,R,lo,hi,d=orig_faces(U,a,order)
    if order!=2:return L,R,lo,hi,d
    # Only fraction f changed; tag and plateau phase stay donor. Limit to
    # local extrema and physical range via MC slopes, no mass clipping.
    f=d['f'];sx=b.mc(f-np.roll(f,1,axis=1),np.roll(f,-1,axis=1)-f)
    tmp=np.pad(f,((1,1),(0,0)),mode='edge')
    sz=b.mc(f-tmp[:-2],tmp[2:]-f)
    L[5]=f+.5*sx;R[5]=np.roll(f-.5*sx,-1,1)
    lo[5,1:]=f+.5*sz;hi[5,:-1]=f-.5*sz
    lo[5,0]=hi[5,0];hi[5,-1]=lo[5,-1]
    for x in (L,R,lo,hi):
        if np.any(x[5]<0) or np.any(x[5]>=1):raise ValueError('fraction outside physical face')
    return L,R,lo,hi,d

def configure(high=False,fast=True):
    F.eq_fast=eq if fast else orig_eq
    F.face_mix=mix if fast else orig_mix
    F.faces=highfaces if high else orig_faces

def step(U,a,dt,high):
    try:return (*F.step(U,a,dt),False)
    except (ValueError,ArithmeticError):
        if not high:raise
        # Entire conservative stage is recomputed with donor-cell water. No blend
        # of state vectors, no clipping; fails if original flux also invalid.
        F.faces=orig_faces
        try:return (*F.step(U,a,dt),True)
        finally:F.faces=highfaces
