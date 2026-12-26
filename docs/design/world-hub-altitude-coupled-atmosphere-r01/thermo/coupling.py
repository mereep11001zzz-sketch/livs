"""Two-layer rigid-lid prescribed-flow experiment; no momentum or physical face overlap."""
import numpy as np
from scipy.optimize import brentq
import thermo119 as t
CFL=.9

def extent(a,p):
    c=t.column(a,p);m,theta,q,r=a.T
    return np.stack([m,m*q,m*r,c['internal']+c['potential']],axis=1)

def make(a,height,p_guess=None):
    a=t.validate(a)
    if len(a)!=2:raise ValueError('two layers only')
    p=t.pressure_for_height(a,height) if p_guess is None else float(p_guess)
    c=t.column(a,p)
    if abs(c['height']-height)>1e-7:raise ValueError('not fixed lid')
    return dict(a=a.copy(),p=p,height=float(height),U=extent(a,p))

def reconstruct(U,height,p_guess,old=None):
    """Solve E_i including midpoint displacement work at common internal interface.
    old=None: pure numerical reallocation, no physical moving interface ledger.
    """
    U=np.asarray(U,float)
    if U.shape!=(2,4) or not np.isfinite(U).all():raise ValueError('finite 2x4')
    m,Q,R,E=U.T
    if np.any(m<=0) or np.any(Q<0) or np.any(Q>m) or np.any(R<0) or np.any(R>m) or np.any(E<=0):raise ValueError('positive bounded extent')
    q=Q/m;r=R/m
    ev=Q*t.EV
    if old is not None:
        oc=t.column(old['a'],old['p'])
        pold=oc['p'][1];zold=oc['z'][1]
    else:pold=zold=0.
    unit=t.state(m,[1.,1.],q,r)
    def trial(p):
        c=t.column(unit,p)
        dz=c['dz']
        local=m*(c['cv']*c['Tmean']+c['cp']*(c['Tbottom']-c['Tmean']))
        pm=.5*(pold+c['p'][1]) if old is not None else 0.
        theta1=(E[1]-ev[1]+pm*zold)/(local[1]+pm*dz[1])
        zb=theta1*dz[1]
        W=pm*(zb-zold)
        theta0=(E[0]-ev[0]+W-m[0]*t.G*zb)/local[0]
        if min(theta0,theta1)<=0 or not np.isfinite([theta0,theta1]).all():raise ValueError('infeasible theta')
        a=t.state(m,[theta0,theta1],q,r)
        return a,theta0*dz[0]+zb,W
    def f(p):return trial(p)[1]-height
    tried={}
    def add(p):
        if not 1<=p<=1e8:return
        if p in tried:return
        try:tried[p]=f(p)
        except ValueError:pass
    add(float(p_guess))
    if p_guess in tried and abs(tried[p_guess])<=1e-9:p=float(p_guess)
    else:
        bracket=None
        for j in range(1,130):
            fac=1.12**j;add(float(p_guess/fac));add(float(p_guess*fac))
            vals=sorted(tried.items())
            for (x,fx),(y,fy) in zip(vals[:-1],vals[1:]):
                if fx==0:bracket=(x,x);break
                if fy==0:bracket=(y,y);break
                if np.signbit(fx)!=np.signbit(fy):bracket=(x,y);break
            if bracket is not None:break
        if bracket is None:raise ValueError('no positive fixed-lid hydrostatic root')
        p=bracket[0] if bracket[0]==bracket[1] else brentq(f,*bracket,xtol=1e-9,rtol=1e-14,maxiter=100)
    a,h,W=trial(p);C=t.column(a,p);actual=extent(a,p)
    target=U.copy();target[:,3]+=[W,-W]
    err=float(np.max(abs(actual-target)/np.maximum(1.,abs(target))))
    if abs(h-height)>1e-7 or abs(C['height']-height)>1e-7 or err>1e-11:raise ValueError('hydrostatic reconstruction residual')
    return dict(a=a,p=float(p),height=float(height),U=actual),dict(work=float(W),residual=err)

def step(cols,dt,horizontal=0.,down=0.,up=0.,heat=0.):
    n=len(cols)
    if n<2 or not np.isfinite(dt) or dt<=0:raise ValueError('at least two cols & positive dt')
    if not all(c['height']==cols[0]['height'] for c in cols):raise ValueError('common lid')
    h=np.broadcast_to(np.asarray(horizontal,float),(n,2))
    dn=np.broadcast_to(np.asarray(down,float),(n,))
    uu=np.broadcast_to(np.asarray(up,float),(n,))
    Qh=np.broadcast_to(np.asarray(heat,float),(n,2))
    if not np.isfinite(np.r_[h.ravel(),dn,uu,Qh.ravel()]).all() or np.any(dn<0) or np.any(uu<0):raise ValueError('invalid flux')
    old=np.array([c['U'] for c in cols]);p=np.array([c['p'] for c in cols]);mass=old[:,:,0]
    # outgoing across periodic face i -> i+1, or opposite if negative
    out=np.maximum(h,0)+np.maximum(-np.roll(h,1,axis=0),0)+np.stack([dn,uu],axis=1)
    f=dt*out/mass
    if np.any(f>CFL):raise ValueError('combined CFL')
    C=[t.column(c['a'],c['p']) for c in cols]
    hf=np.zeros((n,2,4));hw=np.zeros((n,2))
    vf_down=np.zeros((n,4));vf_up=np.zeros((n,4));vw_down=np.zeros(n);vw_up=np.zeros(n)
    def donor(i,j,rate,face=None):
        c=C[i];q,r=cols[i]['a'][j,2:]
        if face is None:
            T=c['Tmean'][j];energy=c['internal'][j]/mass[i,j]+c['potential'][j]/mass[i,j]
        else:
            T=c['Tbottom'][j] if face=='bottom' else c['Ttop'][j]
            energy=c['cv'][j]*T+t.EV*q+t.G*c['z'][1]
        flow_work=c['R'][j]*T
        return dt*rate*np.array([1.,q,r,energy+flow_work]),dt*rate*flow_work
    for i in range(n):
        for j in range(2):
            src=i if h[i,j]>=0 else (i+1)%n
            hf[i,j],hw[i,j]=donor(src,j,h[i,j])
        vf_down[i],vw_down[i]=donor(i,0,dn[i],'bottom')
        vf_up[i],vw_up[i]=donor(i,1,uu[i],'top')
    vnet=vf_down-vf_up
    pre=old+np.roll(hf,1,axis=0)-hf
    pre[:,0]-=vnet;pre[:,1]+=vnet
    pre[:,:,3]+=dt*Qh
    next=[];work=[];errors=[]
    for i,c in enumerate(cols):
        if np.array_equal(pre[i],old[i]):
            new=dict(a=c['a'].copy(),p=c['p'],height=c['height'],U=c['U'].copy());W=dict(work=0.,residual=0.)
        else:new,W=reconstruct(pre[i],c['height'],c['p'],old=c)
        next.append(new);work.append(W['work']);errors.append(W['residual'])
    return next,dict(horizontal=hf,horizontal_flow_work=hw,vertical_down=vf_down,vertical_up=vf_up,vertical_down_flow_work=vw_down,vertical_up_flow_work=vw_up,heat=dt*Qh,interface_displacement_work=np.array(work),reconstruction_residual=np.array(errors),CFL=f)

def remap(c,new_top_mass):
    """Numerical layer reallocation by exact old pressure interval integrals."""
    a=c['a'];m=a[:,0];old=t.column(a,c['p'])
    if not np.isfinite(new_top_mass) or not 0<new_top_mass<m.sum():raise ValueError('target top mass lies strictly inside column')
    if new_top_mass==m[0]:return dict(a=a.copy(),p=c['p'],height=c['height'],U=c['U'].copy()),dict(target_mass=np.array([m[0],m[1]]),overlap_U=np.array([[c['U'][0],np.zeros(4)],[np.zeros(4),c['U'][1]]]),residual=0.)
    p=old['p'];target=np.array([p[0],p[0]+t.G*new_top_mass,p[-1]])
    overlap=np.zeros((2,2,4))
    for j in range(2):
        for i in range(2):
            lo=max(target[j],p[i]);hi=min(target[j+1],p[i+1])
            if hi<=lo:continue
            dp=hi-lo;mi=dp/t.G;k=old['k'][i];q,r=a[i,2:]
            logratio=np.log(lo/hi)
            Thi=a[i,1]*(hi/t.P0)**k
            Tbar=Thi*(-np.expm1((1+k)*logratio))/((1+k)*dp/hi)
            e=mi*(old['cv'][i]*Tbar+t.EV*q+t.G*old['z'][i+1]+old['cp'][i]*(old['Tbottom'][i]-Tbar))
            overlap[j,i]=[mi,mi*q,mi*r,e]
    U=overlap.sum(axis=1)
    new,L=reconstruct(U,c['height'],c['p'],old=None)
    return new,dict(target_mass=np.array([new_top_mass,m.sum()-new_top_mass]),overlap_U=overlap,residual=L['residual'])
