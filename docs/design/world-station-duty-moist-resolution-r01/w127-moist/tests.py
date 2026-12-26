from pathlib import Path
import json,hashlib,io,zipfile,concurrent.futures
import numpy as np
import flow as a
import moist125 as m
import air124_wall as b
OUT=Path(__file__).resolve().parent
checks=[];arrays={}
def check(n,v,**k):checks.append(dict(name=n,passed=bool(v),**k))
def rel(x,y):return float(np.max(abs(np.asarray(x)-y)/np.maximum(1,abs(np.asarray(y)))))
def vec(U,a0):
    t=a.totals(U,a0);return np.array([t[k] for k in ['M','mx','mz','E','tag','W','d']])
def phases(d):return np.stack([d['d'],d['v'],d['l'],d['i']],-1)
def ledger(U,V,a0,L):
    dt=L['dt'];X=L['Fx'];Z=L['Fz'];A=a0['dx']*a0['dz'];z=a0['zc'][:,None]
    pred=U-dt/a0['dx']*(X-np.roll(X,1,axis=1))-dt/a0['dz']*(Z[1:]-Z[:-1]);pred[...,2]+=dt*L['gravity']
    v0=vec(U,a0);v1=vec(V,a0);target=v0+np.array([0,0,dt*(L['gravity'].sum()*A-a0['dx']*(Z[-1,:,2].sum()-Z[0,:,2].sum())),0,0,0,0])
    ms=max(1.,float(np.sum(abs(U[...,1:3]))*A),float(np.sum(abs(V[...,1:3]))*A),abs(L['gravity'].sum()*dt*A),dt*a0['dx']*np.sum(abs(Z[[0,-1],:,2])))
    ef=max(rel(X[...,3],L['Lx']['energy_adv_no_pressure']+L['Lx']['pressure_work']+L['Lx']['energy_diff']),rel(Z[...,3],L['Lz']['energy_adv_no_pressure']+L['Lz']['pressure_work']+L['Lz']['energy_diff']))
    wall=float(np.max(abs(Z[[0,-1]][:,:,[0,1,3,4,5]])))
    fpx=L['Lx']['phase'];fpz=L['Lz']['phase']
    split=max(rel(fpx.sum(-1),X[...,0]),rel(fpz.sum(-1),Z[...,0]),rel(fpx[...,1:].sum(-1),X[...,5]),rel(fpz[...,1:].sum(-1),Z[...,5]),rel(fpx[...,0],X[...,0]-X[...,5]),rel(fpz[...,0],Z[...,0]-Z[...,5]))
    before=phases(a.diagnose(U,z));after=phases(a.diagnose(V,z))
    predph=before-dt/a0['dx']*(fpx-np.roll(fpx,1,axis=1))-dt/a0['dz']*(fpz[1:]-fpz[:-1]);src=after-predph
    closure=max(float(np.max(abs(src[...,0]))),float(np.max(abs(src[...,1:].sum(-1)))))
    c=float(np.maximum(-src[...,1],0.).sum()*A);ev=float(np.maximum(src[...,1],0.).sum()*A)
    # Gross conversion sum; phase identity from same F mass transfer, not falling rain.
    e=np.array([rel(V,pred),rel(v1[[0,3,4,5,6]],target[[0,3,4,5,6]]),float(np.max(abs(v1[1:3]-target[1:3])))/ms,ef,wall,split,closure])
    return e,c,ev,src
def init(nz,nx,amplitude=4.,moist=True):
    R=a.refs(nz,nx,dx=3200/nx,dz=1600/nz,lapse=.0065);z=R['zc'][:,None];B=b.initial_wave(R)
    M,u,w,p,q=b.primitive(B,z)
    x=np.arange(nx)*R['dx'];f=np.broadcast_to(.015+.012*np.cos(2*np.pi*x/(nx*R['dx'])),M.shape) if moist else np.zeros_like(M)
    U=a.init_from_pressure(M,amplitude*u,amplitude*w,p,q,f,z)
    return R,U
def run_moist(nz,nx,dt,duration,amplitude=4.):
    R,U=init(nz,nx,amplitude);orig=U.copy();z=R['zc'][:,None];A=R['dx']*R['dz'];p0=a.diagnose(U,z);T0=a.totals(U,R);n=round(duration/dt)
    vals=[];maxerr=np.zeros(7);mins=np.full(6,np.inf);maxRH=0.;cond=evap=net_v=0.;out=[]
    for j in range(n+1):
        p=a.diagnose(U,z);T=a.totals(U,R)
        mins=np.minimum(mins,[p['d'].min(),p['W'].min(),p['v'].min(),p['l'].min(),p['T'].min(),p['p'].min()])
        maxRH=max(maxRH,float(p['RH'].max()))
        if j%max(1,round(1.2/dt))==0 or j==n:
            out.append([j*dt,T['M'],T['d'],T['W'],T['v'],T['l'],T['i'],T['E'],T['K'],T['PE'],T['Iabs'],cond,evap,float(np.sqrt(np.mean(p['w']**2))),float(np.sqrt(np.mean((p['p']-p0['p'])**2))),float(p['T'].min()),float(p['T'].max())])
        if j==n:break
        V,L=a.step(U,R,dt);e,c,ev,src=ledger(U,V,R,L);maxerr=np.maximum(maxerr,e);cond+=c;evap+=ev;net_v+=float(src[...,1].sum()*A);U=V
    T1=a.totals(U,R);p1=a.diagnose(U,z);key=f'moist_{nz}x{nx}'
    closure=abs((T1['v']-T0['v'])-net_v)
    r=dict(key=key,nz=nz,nx=nx,dt=dt,duration=duration,steps=n,amplitude=amplitude,rms_w_start=float(np.sqrt(np.mean(p0['w']**2))),rms_w_end=float(np.sqrt(np.mean(p1['w']**2))),condensation_kg_per_m=cond,evaporation_kg_per_m=evap,net_v_change_kg_per_m=T1['v']-T0['v'],phase_conversion_global_closure_kg_per_m=closure,initial=T0,final=T1,max_ledger=maxerr.tolist(),min_d_W_v_l_T_p=mins.tolist(),maxRH=maxRH,relative_total=rel([T1[k] for k in ['M','d','W','E','tag']],[T0[k] for k in ['M','d','W','E','tag']]),pressure_RMS_change_Pa=float(np.sqrt(np.mean((p1['p']-p0['p'])**2))),water_density_RMS_change=float(np.sqrt(np.mean((p1['W']-p0['W'])**2))))
    print('moist',key,r['condensation_kg_per_m'],r['evaporation_kg_per_m'],r['max_ledger'],flush=True)
    return r,{key+'_initial':orig,key+'_end':U,key+'_series':np.array(out),key+'_initial_phase':phases(p0),key+'_end_phase':phases(p1),key+'_initial_T':p0['T'],key+'_end_T':p1['T'],key+'_initial_p':p0['p'],key+'_end_p':p1['p']}
def dry_matched():
    R=a.refs(24,48,dx=100,dz=100,lapse=.013);U0=b.initial_wave(R);U=np.concatenate([U0,np.zeros(U0.shape[:-1]+(1,))],-1);B=U0.copy();orig=U.copy();dt=.045;err=0.;maxerr=np.zeros(7)
    for j in range(1200):
        V,L=a.step(U,R,dt);B,_=b.step(B,R,dt);err=max(err,rel(V[...,:5],B));maxerr=np.maximum(maxerr,ledger(U,V,R,L)[0]);U=V
    w=a.diagnose(U,R['zc'][:,None])['w'];r=dict(max_relative_or_absolute_vs_B=err,exact_final_state=bool(np.array_equal(U[...,:5],B)),rms_w_end=float(np.sqrt(np.mean(w**2))),steps=1200,duration=54,max_ledger=maxerr.tolist(),zero_water=bool(np.all(U[...,5]==0)))
    print('dry 54s',r,flush=True)
    return r,{'dry_initial':orig,'dry_final':U,'dry_B_final':B}
def main():
    # W125 thermodynamics direct compare on unsaturated, saturated and triple cases.
    rng=np.random.default_rng(12601);shape=(256,);D=rng.uniform(.6,1.3,shape);W=rng.uniform(.0001,.035,shape);T=rng.uniform(240,320,shape)
    v=W*rng.uniform(0,1,shape);l=(W-v)*rng.uniform(0,1,shape);i=W-v-l;U=m.internal(T,D,v,l,i)
    e=m.equilibrium(D,W,U);fast=a.eq_fast(D,W,U)
    err=max(rel(x,e[k]) for x,k in zip(fast,['T','v','l','i']))
    check('fast path versus copied W125 saturation adjustment, 256 mixed states',err<1e-11,error=err)
    # Face pressure inversion verified by round-trip equilibrium, 128 warm/cold and unsaturated cases.
    rho=D;P=rng.uniform(55000,105000,shape);f=rng.uniform(0.0001,.025,shape)
    # Limit physical T by choosing T and equilibrium gas pressure.
    tt=rng.uniform(230,330,shape);d0=rho*(1-f);wt=rho*f;vv=np.minimum(wt,m.rsat(tt));P=m.pressure(tt,d0,vv)
    I,c,ph,TT=a.face_mix(rho,P,f)
    e=m.equilibrium(d0,wt,I-d0*m.CVD*m.T0)
    check('pressure inversion and W125 EOS round trip 256',rel(e['p'],P)<1e-10 and np.all(c>0),relative_p=rel(e['p'],P),relative_temperature=rel(e['T'],tt))
    # Dry analytic hydrostatic rest and wet mass/pressure-consistent hydrostatic balance (no gravity suppression).
    for lap in [.0065,a.G/a.CP,.013]:
        R=a.refs(8,16,dx=200,dz=200,lapse=lap);orig=b.initial(R);U=np.concatenate([orig,np.zeros(orig.shape[:-1]+(1,))],-1);V=U.copy()
        for _ in range(16):V,L=a.step(V,R,.06)
        check(f'dry hydrostatic rest lapse {lap}',np.array_equal(U,V),max_abs=float(abs(U-V).max()))
    # Warm moisture gradients in pressure equilibrium, no flow; approximate exactness tolerance.
    R,U=init(8,16,0.);orig=U.copy()
    for _ in range(30):U,L=a.step(U,R,.06)
    d=a.diagnose(U,R['zc'][:,None]);vmax=max(abs(d['u']).max(),abs(d['w']).max())
    check('moist M and p matched hydrostatic rest',vmax<1e-8,velocity_max=float(vmax),state_error=rel(U,orig))
    # Negative explicit input checks. 
    R,U=init(8,16)
    tests=[('negative water',lambda:a.diagnose(np.concatenate([U[...,:5],-np.ones(U.shape[:2]+(1,))],-1),R['zc'][:,None])),('water >= total mass',lambda:a.diagnose(np.concatenate([U[...,:5],U[...,0,None]],-1),R['zc'][:,None])),('CFL',lambda:a.step(U,R,a.maxdt(U,R)*1.01)),('out-of-range internal energy',lambda:a.diagnose(U+np.array([0,0,0,-1e9,0,0]),R['zc'][:,None]))]
    for name,fn in tests:
        ok=False;prior=U.copy()
        try:fn()
        except (ValueError,ArithmeticError):ok=True
        check(name+' rejected without mutation',ok and np.array_equal(prior,U))
    # Run true flow and exact dry path in parallel, no perturbation forcing during integration.
    with concurrent.futures.ProcessPoolExecutor(max_workers=3) as pool:
        jobs=[pool.submit(run_moist,8,16,.06,14.4),pool.submit(run_moist,16,32,.03,14.4),pool.submit(dry_matched)]
        res=[job.result() for job in jobs]
    rows=[]
    for r,ar in res[:2]:
        rows.append(r);arrays.update(ar)
        check(r['key']+' positive, closed mass/water/E/phase transport & strict walls',max(r['max_ledger'])<1e-9 and r['max_ledger'][4]==0 and r['relative_total']<1e-12 and min(r['min_d_W_v_l_T_p'])>=0 and r['min_d_W_v_l_T_p'][0]>0 and r['maxRH']<=1+1e-10 and abs(r['phase_conversion_global_closure_kg_per_m'])<1e-6)
        check(r['key']+' actual condensation and evaporation and transport',r['condensation_kg_per_m']>1 and r['evaporation_kg_per_m']>1 and r['water_density_RMS_change']>0 and r['pressure_RMS_change_Pa']>0)
    r,ar=res[2];arrays.update(ar)
    check('54s W125 B exact dry limit numerical regression',r['max_relative_or_absolute_vs_B']<1e-10 and r['zero_water'],**r)
    path=OUT/'traces.npz'
    with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as zz:
        for key in sorted(arrays):
            buf=io.BytesIO();np.save(buf,arrays[key],allow_pickle=False);zi=zipfile.ZipInfo(key+'.npy',(1980,1,1,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;zz.writestr(zi,buf.getvalue())
    def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
    result=dict(scope='local moist equilibrium compressible 2D candidate; co-moving retained condensate, no rain/ice fall or atmospheric climate; approximate frozen-composition wave speeds',checks=checks,total=len(checks),passed=sum(c['passed'] for c in checks),moist_runs=rows,dry_regression=r,trace_sha256=sha(path),source_sha256={k:sha(OUT/k) for k in ['flow.py','moist125.py','air124_wall.py','w123_air.py','tests.py']},numpy=np.__version__)
    (OUT/'review.json').write_text(json.dumps(result,indent=2)+'\n');print('gates',result['passed'],result['total'],flush=True)
if __name__=='__main__':main()
