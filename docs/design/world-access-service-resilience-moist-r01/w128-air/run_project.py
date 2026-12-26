import numpy as np,json,sys,time
from pathlib import Path
import solver as s, flow as F, tests as old
OUT=Path(__file__).resolve().parent

def run(h,dt,method,mode='native'):
    key=f'{method}-{mode}-{h}-{dt:g}'
    if (OUT/(key+'.json')).exists() and (OUT/(key+'.npz')).exists():
        print(key,'already saved',flush=True);return
    s.configure(method!='donor')
    if method=='superbee':
        import candidate
        s.highfaces=candidate.superfaces; F.faces=candidate.superfaces
    nz,nx=1600//h,3200//h
    a,U=old.init(nz,nx)
    z=a['zc'][:,None];A=h*h
    if mode=='projected':
        fine_a,fine=old.init(1600//25,3200//25)
        ratio=h//25
        U=fine.reshape(nz,ratio,nx,ratio,6).mean((1,3))
    if mode=='aligned':
        # Translate wave and moisture phase to physical centers. Common underlying
        # analytic profile; no conserving remap since conserved cell avg of EOS nonlinear.
        M,u,w,p,q=old.b.primitive(old.b.initial(a),z)
        x=(np.arange(nx)+.5)*h; k=2*np.pi/3200
        w=2.4*np.sin(np.pi*z/1600)*np.cos(k*x)
        u=-2.4*np.pi/(1600*k)*np.cos(np.pi*z/1600)*np.sin(k*x)
        f=np.broadcast_to(.015+.012*np.cos(k*x),M.shape)
        U=F.init_from_pressure(M,u,w,p,q,f,z)
    orig=U.copy();initial=F.totals(U,a);n=round(14.4/dt);maxe=0.;errphase=0.;cond=evap=0.;fallback=0;series=[]
    for j in range(n):
        V,L,fb=s.step(U,a,dt,method!='donor');fallback+=fb
        # local transport residual and conservation from same face fluxes
        X,Z=L['Fx'],L['Fz'];M=U-dt/h*(X-np.roll(X,1,axis=1))-dt/h*(Z[1:]-Z[:-1]);M[...,2]+=dt*L['gravity']
        maxe=max(maxe,float(np.max(abs(V-M)/np.maximum(1.,abs(V)))))
        u,v=old.phases(F.diagnose(U,z)),old.phases(F.diagnose(V,z))
        px,pz=L['Lx']['phase'],L['Lz']['phase'];pred=u-dt/h*(px-np.roll(px,1,axis=1))-dt/h*(pz[1:]-pz[:-1]);src=v-pred
        cond+=float(np.maximum(-src[...,1],0).sum()*A);evap+=float(np.maximum(src[...,1],0).sum()*A)
        errphase=max(errphase,float(np.abs(src[...,0]).max()),float(np.abs(src[...,1:].sum(-1)).max()))
        U=V
        if (j+1)%round(1.2/dt)==0:
            t=F.totals(U,a);series.append([(j+1)*dt,cond,evap,t['v'],t['l'],t['i']])
    final=F.totals(U,a)
    tot=max(abs(final[k]-initial[k])/max(abs(initial[k]),1) for k in ['M','d','W','E','tag'])
    result=dict(h=h,dt=dt,method=method,mode=mode,steps=n,initial=initial,final=final,net=initial['v']-final['v'],cond=cond,evap=evap,conserved_relative=tot,cell_ledger=maxe,phase_ledger=errphase,phase_global=abs(cond-evap-(initial['v']-final['v'])),fallback=fallback,min_water=float(U[...,5].min()),series=series)
    key=f'{method}-{mode}-{h}-{dt:g}'
    np.savez_compressed(OUT/(key+'.npz'),initial=orig,final=U)
    (OUT/(key+'.json')).write_text(json.dumps(result,indent=2)+'\n')
    print(key,result['net'],cond,evap,maxe,flush=True)
if __name__=='__main__':run(int(sys.argv[1]),float(sys.argv[2]),sys.argv[3],sys.argv[4] if len(sys.argv)>4 else 'native')
