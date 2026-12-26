"""Candidate 2D compressible moist Euler extension of exact W125 B dry flux.
Conserved U[...,6] = total mass, x/z momentum, shifted total energy, passive tag, total water.
Dry air = total mass - water. W125 instantaneous equilibrium, co-moving vapor/liquid/ice.
No sedimentation, latent heat source duplication, cloud microphysics or forcing.
Frozen-composition acoustic estimate for HLLC, not exact equilibrium Riemann solver.
"""
import numpy as np
import moist125 as m
import air124_wall as b
import w123_air as base
G,R,CP,CV,GAMMA=b.G,b.R,b.CP,b.CV,b.GAMMA
refs=b.refs
CFL=base.CFL

def eq_fast(d,water,U):
    # Exactly same W125 unsaturated analytic branch, saturated and plateau cells
    # use original W125 64-bisection solver on only that subset. No replacement of W125 physics.
    d,water,U=np.broadcast_arrays(d,water,U)
    if np.any(d<=0) or np.any(water<0) or not np.isfinite(np.stack([d,water,U])).all():raise ValueError('invalid dry/water/U')
    T=m.T0+(U-water*m.UV0)/(d*m.CVD+water*m.CVV)
    okT=(T>=m.MIN_T)&(T<=m.MAX_T)
    unsat=okT&(water<=m.rsat(np.where(okT,T,m.T0)))
    T=T.copy();v=water.copy();l=np.zeros_like(v);ice=np.zeros_like(v)
    wet=~unsat
    if wet.any():
        e=m.equilibrium(d[wet],water[wet],U[wet])
        T[wet]=e['T'];v[wet]=e['v'];l[wet]=e['l'];ice[wet]=e['i']
    return T,v,l,ice

def diagnose(U,z):
    U=np.asarray(U,float)
    if U.shape[-1]!=6 or not np.isfinite(U).all():raise ValueError('finite moist state')
    M,mx,mz,E,Q,W=np.moveaxis(U,-1,0)
    d=M-W
    if np.any(d<=0) or np.any(W<0) or np.any(Q<0) or np.any(Q>M):raise ValueError('negative phase/dry mass or tag')
    u=mx/M;w=mz/M
    K=.5*M*(u*u+w*w);Iabs=E-K-M*G*z
    I=Iabs-d*m.CVD*m.T0
    T,v,l,ice=eq_fast(d,W,I)
    dry=(W==0)
    T=np.where(dry,Iabs/(M*CV),T)
    p=np.where(dry,(GAMMA-1)*Iabs,m.pressure(T,d,v))
    if np.any(T<m.MIN_T) or np.any(T>m.MAX_T) or np.any(p<=0):raise ValueError('invalid thermodynamic state')
    c2=(1+(d*m.RD+v*m.RV)/(d*m.CVD+v*m.CVV+l*m.CL+ice*m.CI))*p/M
    c=np.where(dry,np.sqrt(GAMMA*p/M),np.sqrt(c2))
    return dict(M=M,d=d,W=W,u=u,w=w,p=p,q=Q/M,f=W/M,T=T,v=v,l=l,i=ice,c=c,I=I,Iabs=Iabs,K=K,PE=M*G*z,RH=v/m.rsat(T))

def face_mix(M,p,f,liq_share=1.):
    # Invert monotone equilibrium pressure at fixed total density and water fraction.
    # A face at T0 triple plateau uses the donor liquid fraction (pressure independent).
    d=M*(1-f);W=M*f
    if np.any(M<=0) or np.any(d<=0) or np.any(W<0) or np.any(p<=0):raise ValueError('invalid face')
    dry=f==0
    Tv=p/(d*m.RD+W*m.RV)
    # p -> T, exact unsaturated formula. W125 saturated density at T from integrated CC.
    valid=(Tv>=m.MIN_T)&(Tv<=m.MAX_T)
    unsat=valid&(W<=m.rsat(np.where(valid,Tv,m.T0)))
    T=Tv.copy()
    ss=~unsat
    if ss.any():
        ds=d[ss];ws=W[ss];ps=p[ss]
        def pp(z):return m.pressure(z,ds,np.minimum(ws,m.rsat(z)))
        lo=np.full_like(ps,m.MIN_T);hi=np.full_like(ps,m.MAX_T)
        if np.any(pp(lo)>ps) or np.any(pp(hi)<ps):raise ValueError('face outside supported pressure')
        for _ in range(40):
            mid=.5*(lo+hi);ok=pp(mid)<ps;lo=np.where(ok,mid,lo);hi=np.where(ok,hi,mid)
        T[ss]=.5*(lo+hi)
    if np.any(T<m.MIN_T) or np.any(T>m.MAX_T):raise ValueError('face T')
    v=np.minimum(W,m.rsat(T));v=np.where(unsat,W,v);c=W-v
    liquid=np.where(T>=m.T0,c,0.)
    # If root coincides with triple point to roundoff, preserve donor liquid amount
    # because pressure alone cannot determine fusion energy.
    plateau=abs(T-m.T0)<1e-9
    if np.any(plateau):
        T=np.where(plateau,m.T0,T);liquid=np.where(plateau,c*liq_share,liquid)
    ice=c-liquid
    I=m.internal(T,d,v,liquid,ice)+d*m.CVD*m.T0
    I=np.where(dry,p/(GAMMA-1),I)
    ct=np.sqrt((1+(d*m.RD+v*m.RV)/(d*m.CVD+v*m.CVV+liquid*m.CL+ice*m.CI))*p/M)
    ct=np.where(dry,np.sqrt(GAMMA*p/M),ct)
    return I,ct,np.stack([d,v,liquid,ice],-1)/M[...,None],T

def init_from_pressure(M,u,w,p,q,f,z,liq_share=1.):
    M,u,w,p,q,f,z=np.broadcast_arrays(M,u,w,p,q,f,z)
    I,c,ph,T=face_mix(M,p,f,np.broadcast_to(liq_share,M.shape))
    U=np.stack([M,M*u,M*w,I+.5*M*(u*u+w*w)+M*G*z,M*q,M*f],-1)
    diagnose(U,z);return U

def faces(U,a,order=2):
    z=a['zc'][:,None];d=diagnose(U,z)
    P=np.stack([d['M']-a['rc'][:,None],d['u'],d['w'],d['p']-a['pc_readback'][:,None],d['q'],d['f'],d['l']/np.where(d['l']+d['i']>0,d['l']+d['i'],1.)],0)
    Pabs=np.stack([d['M'],d['u'],d['w'],d['p'],d['q'],d['f'],P[6]],0)
    sx=b.slope(P,2) if order==2 else np.zeros_like(P)
    sz=b.slope(P,1) if order==2 else np.zeros_like(P)
    sx[4:]=0;sz[4:]=0
    L=Pabs+.5*sx;RR=np.roll(Pabs-.5*sx,-1,2)
    lo=np.zeros((7,a['nz']+1,a['nx']));hi=np.zeros_like(lo)
    lo[:,1:]=P+.5*sz;hi[:,:-1]=P-.5*sz
    lo[0,1:]+=a['rf'][1:,None];hi[0,:-1]+=a['rf'][:-1,None]
    lo[3,1:]+=a['pf'][1:,None];hi[3,:-1]+=a['pf'][:-1,None]
    lo[:,0]=hi[:,0];lo[2,0]*=-1
    hi[:,-1]=lo[:,-1];hi[2,-1]*=-1
    return L,RR,lo,hi,d

def flux(L,Rr,z,axis,method='hllc'):
    rl,ul,wl,pl,ql,fl,xl=L;rr,ur,wr,pr,qr,fr,xr=Rr
    vl=ul if axis==0 else wl;vr=ur if axis==0 else wr
    tl=wl if axis==0 else ul;tr=wr if axis==0 else ur
    il,cl,phl,TL=face_mix(rl,pl,fl,xl);ir,cr,phr,TR=face_mix(rr,pr,fr,xr)
    el=il+.5*rl*(vl*vl+tl*tl);er=ir+.5*rr*(vr*vr+tr*tr)
    A=np.stack([rl,rl*vl,rl*tl,el],-1);B=np.stack([rr,rr*vr,rr*tr,er],-1)
    FL=A*vl[...,None];FR=B*vr[...,None]
    FL[...,1]+=pl;FR[...,1]+=pr;FL[...,3]+=pl*vl;FR[...,3]+=pr*vr
    if method=='rusanov':
        wave=np.maximum(abs(vl)+cl,abs(vr)+cr);ff=.5*(FL+FR)-.5*wave[...,None]*(B-A)
    elif method=='hllc':
        sl=np.minimum(vl-cl,vr-cr);sr=np.maximum(vl+cl,vr+cr)
        dl=rl*(sl-vl);dr=rr*(sr-vr)
        sm=(pr-pl+dl*vl-dr*vr)/(dl-dr)
        psl=pl+dl*(sm-vl);psr=pr+dr*(sm-vr)
        rsl=dl/(sl-sm);rsr=dr/(sr-sm)
        esl=((sl-vl)*el-pl*vl+psl*sm)/(sl-sm);esr=((sr-vr)*er-pr*vr+psr*sm)/(sr-sm)
        C=np.stack([rsl,rsl*sm,rsl*tl,esl],-1);D=np.stack([rsr,rsr*sm,rsr*tr,esr],-1)
        ff=np.where((sl>=0)[...,None],FL,np.where((sm>=0)[...,None],FL+sl[...,None]*(C-A),np.where((sr>0)[...,None],FR+sr[...,None]*(D-B),FR)))
    else:raise ValueError('method')
    F=np.empty(ff.shape[:-1]+(6,))
    F[...,0]=ff[...,0];F[...,axis+1]=ff[...,1];F[...,2-axis]=ff[...,2];F[...,3]=ff[...,3]+G*z*ff[...,0]
    F[...,4]=ff[...,0]*np.where(ff[...,0]>=0,ql,qr)
    F[...,5]=ff[...,0]*np.where(ff[...,0]>=0,fl,fr)
    phases=ff[...,0,None]*np.where((ff[...,0]>=0)[...,None],phl,phr)
    adv=.5*(rl*vl+rr*vr);pressure=.5*(pl*vl+pr*vr);eadv=.5*((el+rl*G*z)*vl+(er+rr*G*z)*vr)
    return F,dict(mass_adv=adv,mass_diff=F[...,0]-adv,pressure_work=pressure,energy_adv_no_pressure=eadv,energy_diff=F[...,3]-eadv-pressure,phase=phases,face_T_min=min(TL.min(),TR.min()))

def rhs(U,a,method='hllc',order=2):
    L,RR,lo,hi,d=faces(U,a,order)
    Fx,Lx=flux(L,RR,a['zc'][:,None],0,method);Fz,Lz=flux(lo,hi,a['zf'][:,None],1,method)
    for k in [0,1,3,4,5]:Fz[0,:,k]=0.;Fz[-1,:,k]=0.
    for k in Lz:
        if k!='face_T_min':Lz[k][0,:]=0.;Lz[k][-1,:]=0.
    Fzp=Fz.copy();Fzp[...,2]-=a['pf'][:,None]
    du=-(Fx-np.roll(Fx,1,axis=1))/a['dx']-(Fzp[1:]-Fzp[:-1])/a['dz']
    du[...,2]-=G*(d['M']-a['rc'][:,None])
    return du,dict(Fx=Fx,Fz=Fz,Lx=Lx,Lz=Lz,gravity=-G*d['M'],minT=min(d['T'].min(),Lx['face_T_min'],Lz['face_T_min']))

def maxdt(U,a):
    d=diagnose(U,a['zc'][:,None]);return CFL/float(np.max((abs(d['u'])+d['c'])/a['dx']+(abs(d['w'])+d['c'])/a['dz']))

def step(U,a,dt,method='hllc',order=2):
    if not np.isfinite(dt) or dt<=0 or dt>maxdt(U,a)*(1+1e-14):raise ValueError('CFL/dt')
    du,L=rhs(U,a,method,order);V=U+dt*du
    diagnose(V,a['zc'][:,None])
    du2,M=rhs(V,a,method,order);out=U+.5*dt*(du+du2)
    for k in ['Fx','Fz','gravity']:L[k]=.5*(L[k]+M[k])
    for k in ['Lx','Lz']:
        for q in L[k]:
            if q=='face_T_min':L[k][q]=min(L[k][q],M[k][q])
            else:L[k][q]=.5*(L[k][q]+M[k][q])
    L['minT']=min(L['minT'],M['minT']);L['dt']=dt
    diagnose(out,a['zc'][:,None])
    return out,L

def totals(U,a):
    d=diagnose(U,a['zc'][:,None]);A=a['dx']*a['dz']
    return {k:float(v.sum()*A) for k,v in [('M',d['M']),('d',d['d']),('W',d['W']),('v',d['v']),('l',d['l']),('i',d['i']),('E',U[...,3]),('tag',U[...,4]),('mx',U[...,1]),('mz',U[...,2]),('Iabs',d['Iabs']),('K',d['K']),('PE',d['PE'])]}
