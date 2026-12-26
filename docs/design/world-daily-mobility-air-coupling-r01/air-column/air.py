"""Dry 2D height-coordinate conservative gas dynamics; not globe or climate."""
import numpy as np
from numpy.polynomial.legendre import leggauss
G=9.81;R=287.05;CP=1004.;CV=CP-R;GAMMA=CP/CV;P0=100000.;CFL=.45
GQ,WQ=leggauss(24)

def refs(nz=24,nx=48,dx=100.,dz=100.,T0=300.,lapse=.0065,p0=100000.):
    if min(nz,nx)<2 or min(dx,dz,T0,p0)<=0 or not np.isfinite([dx,dz,T0,lapse,p0]).all():raise ValueError('grid/reference')
    zf=np.arange(nz+1)*dz;zc=(zf[1:]+zf[:-1])/2
    def values(z):
        T=T0-lapse*z
        if np.any(T<=0):raise ValueError('nonpositive reference T')
        p=p0*np.exp(-G*z/(R*T0)) if lapse==0 else p0*(T/T0)**(G/(R*lapse))
        return p,p/(R*T),T
    pf,rf,tf=values(zf)
    # Exact dry mass in each finite cell by hydrostatic pressure integral.
    rc=(pf[:-1]-pf[1:])/(G*dz)
    pp,_,_=values(zc[:,None]+dz/2*GQ[None,:]);pc=.5*pp@WQ
    E=pc/(GAMMA-1)+rc*G*zc
    U0=np.zeros((nz,nx,5));U0[...,0]=rc[:,None];U0[...,3]=E[:,None]
    a=dict(nz=nz,nx=nx,dx=float(dx),dz=float(dz),zf=zf,zc=zc,pf=pf,rf=rf,tf=tf,rc=rc,pc=pc,U0=U0,T0=T0,lapse=lapse,p0=p0)
    a['pc_readback']=primitive(U0,zc[:,None])[3][:,0] # same roundoff baseline, exact rest
    return a

def primitive(U,z):
    U=np.asarray(U,float)
    if U.shape[-1]!=5 or not np.isfinite(U).all():raise ValueError('finite gas state')
    rho,mu,mw,E,Q=np.moveaxis(U,-1,0)
    if np.any(rho<=0):raise ValueError('nonpositive density')
    u=mu/rho;v=mw/rho;K=.5*rho*(u*u+v*v)
    p=(GAMMA-1)*(E-K-rho*G*z)
    r=Q/rho
    if np.any(p<=0) or np.any(Q<0) or np.any(Q>rho) or not np.isfinite(p).all():raise ValueError('nonpositive pressure or invalid tracer')
    return rho,u,v,p,r

def state(rho,u,v,p,r,z):
    rho,u,v,p,r,z=np.broadcast_arrays(rho,u,v,p,r,z)
    U=np.stack([rho,rho*u,rho*v,p/(GAMMA-1)+.5*rho*(u*u+v*v)+rho*G*z,rho*r],axis=-1)
    primitive(U,z);return U

def initial(a,tag=True):
    U=a['U0'].copy()
    if tag:U[:a['nz']//2,:,4]=U[:a['nz']//2,:,0]
    return U

def maxdt(U,a):
    rho,u,v,p,_=primitive(U,a['zc'][:,None]);c=np.sqrt(GAMMA*p/rho)
    return CFL/float(np.max((abs(u)+c)/a['dx']+(abs(v)+c)/a['dz']))

def pair_flux(L,Rr,z,axis):
    rl,ul,vl,pl,ql=L;rr,ur,vr,pr,qr=Rr
    if np.any(rl<=0) or np.any(rr<=0) or np.any(pl<=0) or np.any(pr<=0):raise ValueError('nonpositive face reconstruction')
    A=state(rl,ul,vl,pl,ql,z);B=state(rr,ur,vr,pr,qr,z)
    velL=ul if axis==0 else vl;velR=ur if axis==0 else vr
    fl=A*velL[...,None];fr=B*velR[...,None]
    fl[...,axis+1]+=pl;fr[...,axis+1]+=pr
    fl[...,3]+=pl*velL;fr[...,3]+=pr*velR
    wave=np.maximum(abs(velL)+np.sqrt(GAMMA*pl/rl),abs(velR)+np.sqrt(GAMMA*pr/rr))
    central=.5*(fl+fr);diff=-.5*wave[...,None]*(B-A);F=central+diff
    # Tagged-layer material follows the actual shared mass flux; no independent
    # acoustic diffusion of passive concentration at stationary mass interface.
    F[...,4]=F[...,0]*np.where(F[...,0]>=0,ql,qr)
    return F,dict(mass_adv=central[...,0],mass_diff=diff[...,0],pressure_work=.5*(pl*velL+pr*velR),energy_adv_no_pressure=.5*(A[...,3]*velL+B[...,3]*velR),energy_diff=diff[...,3])

def faces(U,a):
    z=a['zc'][:,None];rho,u,v,p,r=primitive(U,z)
    P=np.stack([rho,u,v,p,r],axis=0)
    # horizontal face at right of each cell, periodic
    Fx,Lx=pair_flux(P,np.roll(P,-1,axis=2),z,0)
    nz,nx=a['nz'],a['nx']
    lo=np.zeros((5,nz+1,nx));hi=np.zeros_like(lo)
    dr=rho-a['rc'][:,None];dp=p-a['pc_readback'][:,None]
    # shared hydrostatic face state plus adjacent cell perturbation
    lo[0,1:]=a['rf'][1:,None]+dr;hi[0,:-1]=a['rf'][:-1,None]+dr
    lo[3,1:]=a['pf'][1:,None]+dp;hi[3,:-1]=a['pf'][:-1,None]+dp
    lo[1,1:]=u;hi[1,:-1]=u
    lo[2,1:]=v;hi[2,:-1]=v
    lo[4,1:]=r;hi[4,:-1]=r
    # physical reflective wall ghost; mass and total energy wall flux vanish.
    lo[:,0]=hi[:,0];lo[2,0]*=-1
    hi[:,-1]=lo[:,-1];hi[2,-1]*=-1
    Fz,Lz=pair_flux(lo,hi,a['zf'][:,None],1)
    return Fx,Fz,Lx,Lz

def step(U,a,dt,heat=0.,ax=0.,az=0.):
    if U.shape!=(a['nz'],a['nx'],5) or not np.isfinite(dt) or dt<=0:raise ValueError('shape/dt')
    if dt>maxdt(U,a)*(1+1e-14):raise ValueError('CFL')
    z=a['zc'][:,None]
    Fx,Fz,Lx,Lz=faces(U,a)
    # Exact cancellation with the fixed reference hydrostatic pressure gradient.
    Fzp=Fz.copy();Fzp[...,2]-=a['pf'][:,None]
    V=U-dt/a['dx']*(Fx-np.roll(Fx,1,axis=1))-dt/a['dz']*(Fzp[1:]-Fzp[:-1])
    V[...,2]-=dt*G*(U[...,0]-a['rc'][:,None])
    primitive(V,z)
    heat=np.broadcast_to(np.asarray(heat,float),V.shape[:2]);ax=np.broadcast_to(np.asarray(ax,float),V.shape[:2]);az=np.broadcast_to(np.asarray(az,float),V.shape[:2])
    if not np.isfinite(np.r_[heat.ravel(),ax.ravel(),az.ravel()]).all():raise ValueError('nonfinite forcing')
    rho=V[...,0];oldK=.5*(V[...,1]**2+V[...,2]**2)/rho
    V[...,1]+=dt*rho*ax;V[...,2]+=dt*rho*az
    newK=.5*(V[...,1]**2+V[...,2]**2)/rho;work=newK-oldK
    V[...,3]+=work+dt*heat
    primitive(V,z)
    return V,dict(Fx=Fx,Fz=Fz,Fzp=Fzp,Lx=Lx,Lz=Lz,gravity=-dt*G*U[...,0],ext_mx=dt*rho*ax,ext_mz=dt*rho*az,ext_work=work,heat=dt*heat,dt=dt)

def totals(U,a):
    dA=a['dx']*a['dz'];rho,u,v,p,r=primitive(U,a['zc'][:,None]);K=.5*rho*(u*u+v*v);Gd=rho*G*a['zc'][:,None]
    return dict(mass=float(rho.sum()*dA),tracer=float(U[...,4].sum()*dA),mx=float(U[...,1].sum()*dA),mz=float(U[...,2].sum()*dA),E=float(U[...,3].sum()*dA),internal=float((p/(GAMMA-1)).sum()*dA),gravity=float(Gd.sum()*dA),kinetic=float(K.sum()*dA))
def theta(U,a):
    rho,u,v,p,r=primitive(U,a['zc'][:,None]);return p/(rho*R)*(P0/p)**(R/CP)
