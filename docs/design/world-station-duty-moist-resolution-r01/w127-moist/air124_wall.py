"""Well-balanced dry compressible Euler, MUSCL/HLLC with conservative SSPRK2.
Mass, x/z momentum, total energy including gravitational potential, tagged mass.
No buoyancy forcing other than original gravitational source of Euler equations."""
import numpy as np
import w123_air as b
G,R,CP,CV,GAMMA=b.G,b.R,b.CP,b.CV,b.GAMMA
refs,primitive,state,initial,totals,theta=b.refs,b.primitive,b.state,b.initial,b.totals,b.theta

def minmod(a,b,c):
    return np.where((a*b>0)&(a*c>0),np.sign(a)*np.minimum(abs(a),np.minimum(abs(b),abs(c))),0.)
def mc(d0,d1):
    return minmod(2*d0,.5*(d0+d1),2*d1)
def slope(P,axis):
    if axis==2:
        return mc(P-np.roll(P,1,axis=2),np.roll(P,-1,axis=2)-P)
    PP=np.pad(P,((0,0),(1,1),(0,0)),mode='edge')
    PP[2,0]*=-1;PP[2,-1]*=-1
    return mc(P-PP[:,:-2],PP[:,2:]-P)

def flux(L,Rr,z,axis,method='hllc'):
    rl,ul,wl,pl,ql=L;rr,ur,wr,pr,qr=Rr
    if np.any(rl<=0) or np.any(rr<=0) or np.any(pl<=0) or np.any(pr<=0):raise ValueError('face positivity')
    vl=ul if axis==0 else wl;vr=ur if axis==0 else wr
    tl=wl if axis==0 else ul;tr=wr if axis==0 else ur
    el=pl/(GAMMA-1)+.5*rl*(vl*vl+tl*tl)
    er=pr/(GAMMA-1)+.5*rr*(vr*vr+tr*tr)
    # Normal,tangential order, exclude potential in Riemann solve.
    A=np.stack([rl,rl*vl,rl*tl,el],-1);B=np.stack([rr,rr*vr,rr*tr,er],-1)
    FL=A*vl[...,None];FR=B*vr[...,None]
    FL[...,1]+=pl;FR[...,1]+=pr
    FL[...,3]+=pl*vl;FR[...,3]+=pr*vr
    cl=np.sqrt(GAMMA*pl/rl);cr=np.sqrt(GAMMA*pr/rr)
    if method=='rusanov':
        wave=np.maximum(abs(vl)+cl,abs(vr)+cr)
        ff=.5*(FL+FR)-.5*wave[...,None]*(B-A)
    elif method=='hllc':
        sl=np.minimum(vl-cl,vr-cr);sr=np.maximum(vl+cl,vr+cr)
        dl=rl*(sl-vl);dr=rr*(sr-vr)
        sm=(pr-pl+dl*vl-dr*vr)/(dl-dr)
        psl=pl+dl*(sm-vl);psr=pr+dr*(sm-vr)
        rsl=dl/(sl-sm);rsr=dr/(sr-sm)
        esl=((sl-vl)*el-pl*vl+psl*sm)/(sl-sm)
        esr=((sr-vr)*er-pr*vr+psr*sm)/(sr-sm)
        C=np.stack([rsl,rsl*sm,rsl*tl,esl],-1)
        D=np.stack([rsr,rsr*sm,rsr*tr,esr],-1)
        ff=np.where((sl>=0)[...,None],FL,np.where((sm>=0)[...,None],FL+sl[...,None]*(C-A),np.where((sr>0)[...,None],FR+sr[...,None]*(D-B),FR)))
    else:raise ValueError('method')
    F=np.empty(ff.shape[:-1]+(5,))
    F[...,0]=ff[...,0]
    F[...,axis+1]=ff[...,1]
    F[...,2-axis]=ff[...,2]
    F[...,3]=ff[...,3]+G*z*ff[...,0]
    F[...,4]=ff[...,0]*np.where(ff[...,0]>=0,ql,qr)
    adv=.5*(rl*vl+rr*vr)
    pressure=.5*(pl*vl+pr*vr)
    eadv=.5*((el+rl*G*z)*vl+(er+rr*G*z)*vr)
    return F,dict(mass_adv=adv,mass_diff=F[...,0]-adv,pressure_work=pressure,energy_adv_no_pressure=eadv,energy_diff=F[...,3]-eadv-pressure)

def face_states(U,a,order=2):
    z=a['zc'][:,None];rho,u,w,p,r=primitive(U,z)
    P=np.stack([rho-a['rc'][:,None],u,w,p-a['pc_readback'][:,None],r],0)
    Pabs=np.stack([rho,u,w,p,r],0)
    sx=slope(P,2) if order==2 else np.zeros_like(P)
    sz=slope(P,1) if order==2 else np.zeros_like(P)
    sx[4]=0;sz[4]=0
    L=Pabs+.5*sx;RR=np.roll(Pabs-.5*sx,-1,2)
    lo=np.zeros((5,a['nz']+1,a['nx']));hi=np.zeros_like(lo)
    lo[:,1:]=P+.5*sz;hi[:,:-1]=P-.5*sz
    lo[0,1:]+=a['rf'][1:,None];hi[0,:-1]+=a['rf'][:-1,None]
    lo[3,1:]+=a['pf'][1:,None];hi[3,:-1]+=a['pf'][:-1,None]
    lo[:,0]=hi[:,0];lo[2,0]*=-1
    hi[:,-1]=lo[:,-1];hi[2,-1]*=-1
    return L,RR,lo,hi

def rhs(U,a,method='hllc',order=2):
    L,RR,lo,hi=face_states(U,a,order)
    Fx,Lx=flux(L,RR,a['zc'][:,None],0,method)
    Fz,Lz=flux(lo,hi,a['zf'][:,None],1,method)
    # Exact rigid slip-wall boundary conditions: normal momentum retains Riemann wall pressure,
    # mass, tangential momentum, total energy and tracer flux vanish analytically.
    # This is the physical boundary flux, not post-update state correction.
    for component in [0,1,3,4]:
        Fz[0,:,component]=0.;Fz[-1,:,component]=0.
    for key in Lz:
        Lz[key][0,:]=0.;Lz[key][-1,:]=0.
    Fzp=Fz.copy();Fzp[...,2]-=a['pf'][:,None]
    d=-(Fx-np.roll(Fx,1,axis=1))/a['dx']-(Fzp[1:]-Fzp[:-1])/a['dz']
    d[...,2]-=G*(U[...,0]-a['rc'][:,None])
    return d,dict(Fx=Fx,Fz=Fz,Lx=Lx,Lz=Lz,gravity=-G*U[...,0])

def step(U,a,dt,method='hllc',order=2,integrator='rk2'):
    if not np.isfinite(dt) or dt<=0 or dt>b.maxdt(U,a)*(1+1e-14):raise ValueError('CFL/dt')
    d,L=rhs(U,a,method,order)
    V=U+dt*d
    # Prevent tiny roundoff tag errors in exact material fraction (not reset mass).
    # No clipping: invalid intermediate states rejected.
    primitive(V,a['zc'][:,None])
    if integrator=='euler':
        out=V
    else:
        d2,M=rhs(V,a,method,order)
        out=U+.5*dt*(d+d2)
        for k in ['Fx','Fz','gravity']:L[k]=.5*(L[k]+M[k])
        for k in ['Lx','Lz']:
            for s in L[k]:L[k][s]=.5*(L[k][s]+M[k][s])
    primitive(out,a['zc'][:,None])
    L['dt']=dt
    return out,L

def initial_wave(a):
    U=initial(a);rho,u,w,p,r=primitive(U,a['zc'][:,None]);z=a['zc'][:,None];x=np.arange(a['nx'])*a['dx'];H=a['zf'][-1];k=2*np.pi/(a['nx']*a['dx'])
    w=.6*np.sin(np.pi*z/H)*np.cos(k*x);u=-.6*np.pi/(H*k)*np.cos(np.pi*z/H)*np.sin(k*x)
    return state(rho,u,w,p,r,z)
