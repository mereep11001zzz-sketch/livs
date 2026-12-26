"""Actual reproducible matched tests; no imposed perturbation growth or tuned buoyancy."""
from pathlib import Path
import io,zipfile,json,hashlib,sys
import numpy as np
import air124 as a
import w123_air as b
OUT=Path(__file__).resolve().parent
profiles={'stable':.0065,'neutral':a.G/a.CP,'unstable':.013}
checks=[];arrays={};rows=[]
def check(name,cond,**kw):checks.append(dict(name=name,passed=bool(cond),**kw))
def rel(x,y):return float(np.max(abs(np.asarray(x)-y)/np.maximum(1,abs(np.asarray(y)))))
def vals(U,R):
    T=a.totals(U,R);return np.array([T[k] for k in ['mass','mx','mz','E','tracer']])
def budget(U,V,R,L):
    dt=L['dt'];F= L['Fx'];Z=L['Fz'];dA=R['dx']*R['dz']
    W=U-dt/R['dx']*(F-np.roll(F,1,axis=1))-dt/R['dz']*(Z[1:]-Z[:-1]);W[...,2]+=dt*L['gravity']
    V0=vals(U,R);V1=vals(V,R)
    target=V0+np.array([0,0,dt*(L['gravity'].sum()*dA-R['dx']*(Z[-1,:,2].sum()-Z[0,:,2].sum())),0,0])
    # Momentum near zero has scale at least one and actual pressure/gravity impulse scale.
    momscale=max(1.,float(np.sum(abs(U[...,1:3]))*dA),float(np.sum(abs(V[...,1:3]))*dA),abs(L['gravity'].sum()*dt*dA),dt*R['dx']*np.sum(abs(Z[[0,-1],:,2])))
    ee=max(rel(F[...,3],L['Lx']['energy_adv_no_pressure']+L['Lx']['pressure_work']+L['Lx']['energy_diff']),rel(Z[...,3],L['Lz']['energy_adv_no_pressure']+L['Lz']['pressure_work']+L['Lz']['energy_diff']))
    return np.array([rel(V,W),rel(V1[[0,3,4]],target[[0,3,4]]),float(np.max(abs(V1[1:3]-target[1:3])))/momscale,ee,float(np.max(abs(Z[[0,-1]][:,:,[0,3,4]])))])
# Exact tagged hydrostatic equilibrium, including discontinuous passive tag.
for label,lap in profiles.items():
    R=a.refs(16,24,lapse=lap);U=a.initial(R);V=U.copy()
    for _ in range(32):V,L=a.step(V,R,.04)
    check(label+' exact tagged hydrostatic rest',np.array_equal(U,V),max_abs=float(np.max(abs(V-U))))
# Smooth true pressure acceleration reverses with perturbation. Explicit density contrast at same pressure.
R=a.refs(16,32);U=a.initial(R);rho,u,w,p,r=a.primitive(U,R['zc'][:,None]);x=np.arange(R['nx'])*R['dx'];dp=200*np.sin(2*np.pi*x/(R['nx']*R['dx']))
V=a.state(rho,u,w,p+dp,r,R['zc'][:,None]);W=a.state(rho,u,w,p-dp,r,R['zc'][:,None]);d1,_=a.rhs(V,R);d2,_=a.rhs(W,R)
exact=-200*(2*np.pi/(R['nx']*R['dx']))*np.cos(2*np.pi*x/(R['nx']*R['dx']))
pressure_correlation=float(np.corrcoef(d1[...,1].ravel(),np.broadcast_to(exact,d1[...,1].shape).ravel())[0,1]);reverse=rel(d1[...,1],-d2[...,1])
check('horizontal physical pressure force and reversal',pressure_correlation>.99 and reverse<.005,analytic_correlation=pressure_correlation,reversal_absolute_or_relative=reverse)
acc=[];errs=[]
for factor in [.995,1.005]:
    V=a.state(rho*factor,u,w,p,r,R['zc'][:,None]);d,_=a.rhs(V,R);truth=a.G*(rho-rho*factor)
    acc.append(float(np.mean(d[...,2]/(rho*factor))));errs.append(rel(d[...,2],truth))
check('light rises heavy falls, density perturbation only',acc[0]>0>acc[1] and max(errs)<1e-10,m_s2=acc,error=errs)
# Periodic shift exact for matched test, no momentum source in x.
V,_=a.step(a.initial_wave(R),R,.04);W,_=a.step(np.roll(a.initial_wave(R),1,axis=1),R,.04)
check('periodic seam',np.array_equal(W,np.roll(V,1,axis=1)))
# 120-step tagged mass exchange independently integrate local and global budget.
R=a.refs(24,32);U=a.initial(R);rho,u,w,p,r=a.primitive(U,R['zc'][:,None]);z=R['zc'][:,None];H=R['zf'][-1];x=np.arange(R['nx'])*R['dx'];k=2*np.pi/(R['nx']*R['dx'])
w=3*np.sin(np.pi*z/H)*np.cos(k*x);u=-3*np.pi/(H*k)*np.cos(np.pi*z/H)*np.sin(k*x)
U=a.state(rho,u,w,p,r,z);orig=U.copy();dA=R['dx']*R['dz'];mid=R['nz']//2;adv=diff=tag=mass=0.;worst=np.zeros(5)
for i in range(120):
    V,L=a.step(U,R,.045);worst=np.maximum(worst,budget(U,V,R,L))
    f=.045*R['dx'];adv+=float(np.sum(abs(L['Lz']['mass_adv'][mid])))*f;diff+=float(np.sum(abs(L['Lz']['mass_diff'][mid])))*f
    tag+=float(np.sum(L['Fz'][mid,:,4]))*f;mass+=float(np.sum(L['Fz'][mid,:,0]))*f;U=V
q0=orig[:mid,:,4].sum()*dA;q1=U[:mid,:,4].sum()*dA;m0=orig[:mid,:,0].sum()*dA;m1=U[:mid,:,0].sum()*dA
check('120 steps independent gas and tracer transport ledger',np.max(worst)<1e-10 and adv>0 and tag>0 and abs(q1-q0+tag)/q0<1e-11 and abs(m1-m0+mass)/m0<1e-11,ledger=worst.tolist(),gross_advective_kg=adv,gross_noncentral_mass_kg=diff,net_tag_up_kg=tag,net_mass_up_kg=mass,tag_balance_kg=float(q1-q0+tag),mass_balance_kg=float(m1-m0+mass))
arrays['exchange_initial']=orig;arrays['exchange_end']=U
# Actual mild random fields, both signs and positivity; no forcing during growth.
rng=np.random.default_rng(12401);worst=np.zeros(5);mins=[1e99]*3;max_tag=-1.
for i,lap in enumerate(profiles.values()):
    R=a.refs(12,20,lapse=lap);U=a.initial(R,tag=False);rho,u,w,p,r=a.primitive(U,R['zc'][:,None])
    U=a.state(rho*(1+rng.uniform(-.001,.001,rho.shape)),rng.uniform(-.5,.5,rho.shape),rng.uniform(-.5,.5,rho.shape),p*(1+rng.uniform(-.001,.001,p.shape)),rng.uniform(.05,.95,rho.shape),R['zc'][:,None])
    for _ in range(40):
        V,L=a.step(U,R,.04);worst=np.maximum(worst,budget(U,V,R,L));U=V
        rr,uu,ww,pp,tt=a.primitive(U,R['zc'][:,None]);mins=[min(mins[0],float(rr.min())),min(mins[1],float((pp/rr/a.R).min())),min(mins[2],float(pp.min()))];max_tag=max(max_tag,float(tt.max()))
check('120 stress steps positivity and budgets',np.max(worst)<1e-10 and min(mins)>0 and max_tag<=1,ledger=worst.tolist(),min_rho_T_p=mins,max_tag=max_tag)
# Actual explicit heat/work once, exact original W123 operator retained as separate split; not used for convection.
R=a.refs(12,20);U=a.initial_wave(R);V,_=a.step(U,R,.04);W=V.copy();rho=W[...,0];K=.5*(W[...,1]**2+W[...,2]**2)/rho
W[...,1]+=.04*rho*.02;W[...,2]+=.04*rho*(-.01);newK=.5*(W[...,1]**2+W[...,2]**2)/rho
heat=np.full(rho.shape,25.);W[...,3]+=newK-K+.04*heat;a.primitive(W,R['zc'][:,None])
target=vals(V,R)[3]+float(((newK-K)+.04*heat).sum()*R['dx']*R['dz'])
check('split heating and mechanical work energy accounting',rel(vals(W,R)[3],target)<1e-12,relative=rel(vals(W,R)[3],target))
# Bad states rejected before use, no mutation; time step positivity.
U0=U.copy()
for name,fn in [('CFL',lambda:a.step(U,R,b.maxdt(U,R)*1.01)),('nonpositive density',lambda:a.state(-1.,0.,0.,1.,.5,0.)),('invalid tag',lambda:a.state(1.,0.,0.,1.,1.1,0.)),('negative time',lambda:a.step(U,R,-.04))]:
    ok=False
    try:fn()
    except ValueError:ok=True
    check(name+' rejected',ok and np.array_equal(U,U0))

def experiment(label,lap,nz,nx,dt,duration,method='hllc',order=2,integrator='rk2',full=False):
    R=a.refs(nz,nx,dx=4800/nx,dz=2400/nz,lapse=lap);U=a.initial_wave(R);orig=U.copy();z=R['zc'][:,None];v0=a.primitive(U,z)[2];base=a.theta(U,R);T0=a.totals(U,R);series=[];worst=np.zeros(5);n=round(duration/dt);sample_every=max(1,round(4.5/dt))
    for i in range(n+1):
        if i%sample_every==0 or i==n:
            rr,uu,ww,pp,tt=a.primitive(U,z);T=a.totals(U,R);proj=float(np.sum(ww*v0)/np.sum(v0*v0))
            series.append([i*dt,float(np.sqrt(np.mean(ww**2))),proj,float(np.sqrt(np.mean((a.theta(U,R)-base)**2))),T['kinetic'],T['gravity'],T['internal'],float(np.sqrt(np.mean(uu**2))),T['E']])
        if i==n:break
        if method=='w123':
            V,L=b.step(U,R,dt);L['gravity']/=dt  # ledger expects force-rate
        else:V,L=a.step(U,R,dt,method,order,integrator)
        if i%100==0:worst=np.maximum(worst,budget(U,V,R,L))
        U=V
    series=np.array(series);t1=a.totals(U,R)
    # Distinct modes, not just RMS; Boussinesq local approximation with k=m (not a target fit).
    tmid=R['T0']-lap*1200;N2=a.G/tmid*(a.G/a.CP-lap);sig=np.sqrt(abs(N2)*.5)
    theory=(np.cos(sig*duration) if N2>0 else np.cosh(sig*duration) if N2<0 else 1)
    key=f'{method}_{order}_{integrator}_{label}_{nz}x{nx}_{dt}_{duration}'.replace('.','p')
    arrays[key+'_series']=series
    if full:arrays[key+'_initial']=orig;arrays[key+'_end']=U
    row=dict(key=key,label=label,method=method,order=order,integrator=integrator,nz=nz,nx=nx,dt=dt,duration=duration,rms_w_start=series[0,1],rms_w_end=series[-1,1],mode_end=series[-1,2],Boussinesq_midpoint_approx_mode=float(theory),N2_mid_s2=float(N2),kinetic_change_J_per_m=t1['kinetic']-T0['kinetic'],gravity_change_J_per_m=t1['gravity']-T0['gravity'],internal_change_J_per_m=t1['internal']-T0['internal'],relative_total_conservation=rel(vals(U,R)[[0,3,4]],vals(orig,R)[[0,3,4]]),worst_ledger=worst.tolist())
    rows.append(row);print('trial',key,round(row['rms_w_end'],7),round(row['mode_end'],7),flush=True);return row
# Same W123 trajectories, full original solver baseline and 2 candidate order comparisons.
for label,lap in profiles.items():experiment(label,lap,24,48,.045,54,method='w123',order=1,integrator='euler')
matched=[]
for label,lap in profiles.items():matched.append(experiment(label,lap,24,48,.045,54,full=True))
check('actual matched 54s instability growth / stable restoration / neutral retention',matched[0]['mode_end']<.97 and abs(matched[1]['mode_end']-1)<.03 and matched[2]['mode_end']>1.03 and matched[2]['rms_w_end']>.31,mode=[r['mode_end'] for r in matched],rms=[r['rms_w_end'] for r in matched])
for method,order in [('rusanov',2),('hllc',1)]:experiment('unstable',profiles['unstable'],24,48,.045,54,method=method,order=order)
# Physical sustained growth -- medium grid, all three profiles without external forcing.
long=[]
for label,lap in profiles.items():long.append(experiment(label,lap,24,48,.045,180,full=True))
check('actual 180s growth separated from stable and neutral modes',long[2]['mode_end']>1.3 and long[2]['mode_end']>long[1]['mode_end'] and abs(long[1]['mode_end']-1)<.1 and long[0]['mode_end']<.9,mode=[r['mode_end'] for r in long],rms=[r['rms_w_end'] for r in long])
# Spatial refinement on unstable mode 54s; same domain/initial analytic velocity, CFL controlled.
coarse=experiment('unstable',profiles['unstable'],12,24,.09,54)
fine=experiment('unstable',profiles['unstable'],48,96,.0225,54)
# Time refinement of matched case (same spatial cells); compare projected response.
half=experiment('unstable',profiles['unstable'],24,48,.0225,54)
spatial=[coarse['mode_end'],matched[2]['mode_end'],fine['mode_end']]
check('spatial convergence of projected unstable amplitude',abs(spatial[1]-spatial[2])<abs(spatial[0]-spatial[1]),projection=spatial)
check('half timestep retains measured unstable growth',abs(half['mode_end']-matched[2]['mode_end'])<.001 and half['mode_end']>1.03,projection=[matched[2]['mode_end'],half['mode_end']])
check('all trajectory budgets',max(max(r['relative_total_conservation'],max(r['worst_ledger'])) for r in rows)<1e-10,max_error=max(max(r['relative_total_conservation'],max(r['worst_ledger'])) for r in rows))
# Deterministic compressed arrays.
path=OUT/'traces.npz'
with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for key in sorted(arrays):
        buf=io.BytesIO();np.save(buf,arrays[key],allow_pickle=False);zi=zipfile.ZipInfo(key+'.npy',(1980,1,1,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,buf.getvalue())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
report=dict(scope='Local dry 2D exact gas dynamics, not globe or climate; no heating/forcing during growth; Boussinesq approximation only indicative',checks=checks,passed=sum(c['passed'] for c in checks),total=len(checks),trials=rows,trace_sha256=sha(path),source_sha256={k:sha(OUT/k) for k in ['air124.py','w123_air.py','tests.py']},numpy=np.__version__)
(OUT/'review.json').write_text(json.dumps(report,indent=2)+'\n')
print('passed',report['passed'],report['total'],flush=True)
