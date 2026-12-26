"""Independent exploratory pressure-layer donor-cell exchange, no production model."""
import numpy as np
G=9.81; CP=1004.; LV=2.5e6; CFL=.9

def state(m,T,q,r=0):
    m=np.asarray(m,dtype=np.float64)
    T,q,r=np.broadcast_arrays(np.asarray(T,float), np.asarray(q,float),np.asarray(r,float),m)[:3]
    U=np.stack((m,m*q,m*r,CP*m*T+LV*m*q),axis=-1)
    validate(U); return U

def intensive(U):
    m,Q,R,H=U.T
    return np.stack((np.ones_like(m),Q/m,R/m,(H-LV*Q)/(CP*m)),axis=-1)

def validate(U):
    a=np.asarray(U)
    if a.ndim!=2 or a.shape[1]!=4 or len(a)<1 or not np.isfinite(a).all(): raise ValueError("finite layer Nx4")
    m,Q,R,H=a.T
    if np.any(m<=0) or np.any(Q<0) or np.any(Q>m) or np.any(R<0) or np.any(R>m) or np.any(H-LV*Q<=0): raise ValueError("positive mass, bounded fractions, positive T")
    return a

def pressure(U,p_top=10000.):
    validate(U)
    if not np.isfinite(p_top) or p_top<0: raise ValueError("invalid top pressure")
    p=np.r_[p_top,p_top+G*np.cumsum(U[:,0])]
    if np.any(np.diff(p)<=0) or not np.isfinite(p).all(): raise ValueError("unresolved pressure interfaces")
    return p

def _v(a,n,nonnegative=False):
    a=np.broadcast_to(np.asarray(a,float),(n,))
    if not np.isfinite(a).all() or (nonnegative and np.any(a<0)):raise ValueError("invalid forcing vector")
    return a

def _inflow(mdot,composition):
    if composition is None: raise ValueError("inflow T,q,r required")
    T,q,r=composition
    return state(np.array([mdot]),T,q,r)[0]

def step(U,dt,down=0.,up=0.,conductance=0.,heat=0.,top=0.,bottom=0.,top_in=None,bottom_in=None):
    """Down/up: nonnegative kg m-2 s-1 crossing adjacent faces.
    conductance: W m-2 K-1. heat: externally imposed W m-2 per layer.
    top,bottom signed mass INTO domain. Return new state + exact face/boundary ledgers.
    """
    U=validate(np.asarray(U,dtype=np.float64)); n=len(U)
    if not np.isfinite(dt) or dt<=0 or not np.isfinite([top,bottom]).all(): raise ValueError("invalid dt/edge forcing")
    down,up,K=_v(down,n-1,True),_v(up,n-1,True),_v(conductance,n-1,True)
    heat=_v(heat,n)
    outgoing=np.r_[down,0.]+np.r_[0.,up]
    outgoing[0]+=max(-top,0); outgoing[-1]+=max(-bottom,0)
    f=dt*outgoing/U[:,0]
    if np.any(f>CFL): raise ValueError("mass CFL")
    ratio=U/U[:,0,None]
    d=dt*down[:,None]*ratio[:-1]
    u=dt*up[:,None]*ratio[1:]
    a=dt*(_inflow(top,top_in) if top>0 else top*ratio[0]); b=dt*(_inflow(bottom,bottom_in) if bottom>0 else bottom*ratio[-1])
    # Same exact shared face totals; all donors keep >=10% of their original mass.
    V=U*(1-f[:,None])
    V[1:]+=d; V[:-1]+=u
    if top>0:V[0]+=a
    if bottom>0:V[-1]+=b
    validate(V)
    T=intensive(V)[:,3]
    hC=dt*(np.r_[K,0.]+np.r_[0.,K])/(CP*V[:,0])
    if np.any(hC>CFL):raise ValueError("heat CFL")
    h=dt*K*(T[:-1]-T[1:]) # + down, J/m²
    W=V.copy()
    W[:-1,3]-=h; W[1:,3]+=h
    W[:,3]+=dt*heat
    validate(W)
    return W, dict(down=d,up=u,top=a,bottom=b,heat_face=h,heat_external=dt*heat,mass_CFL=f,heat_CFL=hC)

def remap(U,target_pressure,p_top=10000.):
    """Conservative exact pressure-interval overlap; preserve whole-column m.
    Piecewise constant source layer composition; does not transport in time.
    """
    U=validate(np.asarray(U,float)); sp=pressure(U,p_top)
    tp=np.asarray(target_pressure,float)
    if tp.ndim!=1 or len(tp)<2 or not np.isfinite(tp).all() or np.any(np.diff(tp)<=0):raise ValueError("target p strictly increases")
    if not (tp[0]==sp[0] and abs(tp[-1]-sp[-1])<=1e-12*max(sp[-1],1.)):raise ValueError("target must cover same column")
    # Floating representation of same surface accepted, use old exact bound, report effective p.
    tp=tp.copy(); tp[-1]=sp[-1]
    if np.any(np.diff(tp)<=0):raise ValueError("unresolved target pressure")
    overlap=np.maximum(0.,np.minimum(tp[1:,None],sp[None,1:])-np.maximum(tp[:-1,None],sp[None,:-1]))
    frac=overlap/np.diff(sp)[None,:]
    V=frac@U
    validate(V)
    return V,dict(source_pressure=sp,target_pressure=tp,overlap_Pa=overlap,source_fraction=frac)
