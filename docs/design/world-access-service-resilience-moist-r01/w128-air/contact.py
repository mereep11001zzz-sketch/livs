"""Co-moving equal-pressure hydrostatic moist contact, actual Euler test.
A contact aligned to initial grid boundaries is transported horizontally.
No imposed pressure or velocity after initialization; measured phase and pressure error reflect numerical disturbance/averaging."""
import json,sys
from pathlib import Path
import numpy as np
import solver as S,flow as F
P=Path(__file__).parent
def run(h,method):
    S.configure(method!='donor')
    if method=='superbee':
        import candidate
        S.highfaces=candidate.superfaces; F.faces=candidate.superfaces
    nz,nx=1600//h,3200//h
    a=F.refs(nz,nx,dx=h,dz=h,lapse=.0065)
    z=a['zc'][:,None]
    rho=np.broadcast_to(a['rc'][:,None],(nz,nx));p=np.broadcast_to(a['pc_readback'][:,None],rho.shape)
    u=np.full_like(rho,20.);w=np.zeros_like(rho);q=np.full_like(rho,.5);f=np.broadcast_to(np.where(np.arange(nx)[None,:]<nx//2,.004,.035),rho.shape)
    U=F.init_from_pressure(rho,u,w,p,q,f,z);initial=U.copy();t0=F.totals(U,a);dt=.06*h/200;steps=round(14.4/dt);cond=evap=0.;fallback=0
    for j in range(steps):
        V,L,fb=S.step(U,a,dt,method!='donor')
        px,pz=L['Lx']['phase'],L['Lz']['phase'];pred=F.diagnose(U,z)['v']-dt/h*(px[...,1]-np.roll(px[...,1],1,axis=1))-dt/h*(pz[1:,:,1]-pz[:-1,:,1])
        src=F.diagnose(V,z)['v']-pred
        cond+=np.maximum(-src,0).sum()*h*h;evap+=np.maximum(src,0).sum()*h*h;fallback+=fb;U=V
    D=F.diagnose(U,z);t1=F.totals(U,a)
    # Fractional translate of exactly aligned preserved columns: pure parcel advection produces no physical phase.
    shift=20.*14.4/h;n=int(shift);alpha=shift-n
    exact=(1-alpha)*np.roll(initial,n,axis=1)+alpha*np.roll(initial,n+1,axis=1)
    tt=F.totals(exact,a)
    d0=F.diagnose(initial,z);exactv=(1-alpha)*np.roll(d0['v'],n,axis=1)+alpha*np.roll(d0['v'],n+1,axis=1)
    conservation=max(abs(t1[k]-t0[k])/max(abs(t0[k]),1.) for k in ('M','d','W','E','tag'))
    result=dict(grid_m=h,dt=dt,method=method,seconds=steps*dt,net=t0['v']-t1['v'],gross_cond=float(cond),gross_evap=float(evap),exact_pure_net=t0['v']-float(exactv.sum()*h*h),exact_mixed_net=t0['v']-tt['v'],numerical_net_extra=tt['v']-t1['v'],phase_error=abs(cond-evap-(t0['v']-t1['v'])),pressure_rms=float(np.sqrt(np.mean((D['p']-p)**2))),pressure_max=float(np.max(abs(D['p']-p))),vertical_velocity_rms=float(np.sqrt(np.mean(D['w']**2))),water_l1=float(np.mean(abs(U[...,5]-exact[...,5]))),conservation=conservation,minimum_water=float(D['W'].min()),fallback=fallback)
    assert conservation<1e-12 and result['minimum_water']>=0 and result['phase_error']<1e-7
    name=f'contact-{method}-{h}'
    np.savez_compressed(P/(name+'.npz'),initial=initial,final=U,exact_cell_average=exact,exact_pure_vapor=exactv)
    (P/(name+'.json')).write_text(json.dumps(result,indent=2)+'\n');print(result,flush=True)
if __name__=='__main__':run(int(sys.argv[1]),sys.argv[2])
