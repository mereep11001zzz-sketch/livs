import json,hashlib,io,zipfile
from pathlib import Path
import numpy as np
import air as a
OUT=Path(__file__).resolve().parent
checks=[];arrays={}
def chk(name,ok,**details):checks.append(dict(name=name,passed=bool(ok),**details))
def rel(a0,b):return float(np.max(abs(np.asarray(a0)-b)/np.maximum(1.,abs(np.asarray(b)))))
def tot_vec(U,R):
    T=a.totals(U,R);return np.array([T[k] for k in ['mass','mx','mz','E','tracer']])
def ledger(U,V,R,L):
    dt=L['dt'];Dx=R['dx'];Dz=R['dz'];dA=Dx*Dz
    Fx,Fz=L['Fx'],L['Fz'];W=U-dt/Dx*(Fx-np.roll(Fx,1,axis=1))-dt/Dz*(Fz[1:]-Fz[:-1])
    W[...,2]+=L['gravity'];W[...,1]+=L['ext_mx'];W[...,2]+=L['ext_mz'];W[...,3]+=L['ext_work']+L['heat']
    # Scalar local residual normalized by each variable's representative scale:
    # momentum near zero denominator 1, no energy normalization used to hide momentum error.
    local=rel(V,W)
    T0=tot_vec(U,R);T1=tot_vec(V,R)
    expect=T0+np.array([0,L['ext_mx'].sum()*dA,(L['gravity'].sum()+L['ext_mz'].sum())*dA-dt*Dx*(Fz[-1,:,2].sum()-Fz[0,:,2].sum()),(L['ext_work'].sum()+L['heat'].sum())*dA,0])
    global_energy=rel(T1[[0,3,4]],expect[[0,3,4]])
    momentum_abs=float(np.max(abs(T1[1:3]-expect[1:3])))
    momscale=max(1.,float(np.sum(abs(U[...,1:3]))*dA),float(np.sum(abs(V[...,1:3]))*dA),abs(L['gravity'].sum()*dA),dt*Dx*np.sum(abs(Fz[[0,-1],:,2])))
    momerr=momentum_abs/momscale
    Eflux=0.
    for F,D in [(Fx,L['Lx']),(Fz,L['Lz'])]:
        Eflux=max(Eflux,rel(F[...,3],D['energy_adv_no_pressure']+D['pressure_work']+D['energy_diff']))
    # Reflective mass, tracer, energy flux zero.
    boundary=float(np.max(abs(Fz[[0,-1]][:,:,[0,3,4]])))
    return np.array([local,global_energy,momerr,Eflux,boundary])
# Analytic hydrostatic reference, rest and layered tracer exactly invariant under all lapse profiles.
profiles=[.0065,a.G/a.CP,.013]
for name,lapse in zip(['stable','neutral','unstable'],profiles):
 R=a.refs(16,24,dx=100,dz=100,lapse=lapse);U=a.initial(R);V=U.copy()
 for _ in range(32):V,L=a.step(V,R,.04)
 face_theta=R['tf']*(a.P0/R['pf'])**(a.R/a.CP)
 sign=float(face_theta[-1]-face_theta[0]);expected=(sign>0 if name=='stable' else sign<0 if name=='unstable' else abs(sign)<1e-10)
 chk(name+' hydrostatic exact rest, tag and analytical theta gradient',np.array_equal(U,V) and expected,theta_difference_K=sign,rest_error=float(np.max(abs(U-V))))
# Nonzero horizontal pressure gradient accelerates true gas momentum, reversed perturbation reverses.
R=a.refs(16,32);U=a.initial(R);rho,u,v,p,r=a.primitive(U,R['zc'][:,None]);x=np.arange(R['nx'])*R['dx'];dp=200.*np.sin(2*np.pi*x/(R['nx']*R['dx']))
V=a.state(rho,u,v,p+dp,r,R['zc'][:,None]);W,L=a.step(V,R,.03)
V2=a.state(rho,u,v,p-dp,r,R['zc'][:,None]);W2,L2=a.step(V2,R,.03)
# Exact finite-volume centered pressure gradient in horizontal momentum initially.
expect=-.03/(2*R['dx'])*(np.roll(dp,-1)-np.roll(dp,1))
err=rel(W[...,1],np.broadcast_to(expect,W[...,1].shape));rev=rel(W[...,1],-W2[...,1])
chk('horizontal true gas pressure gradient and reversed perturbation',err<1e-11 and rev<1e-11 and np.max(abs(W[...,1]))>0,local_relative=err,reverse_relative=rev,max_momentum_density=float(np.max(abs(W[...,1]))))
# Light/heavy dry parcel at same pressure: actual momentum source sign, no piston.
light=rho*(1-.005);heavy=rho*(1+.005)
V=a.state(light,u,v,p,r,R['zc'][:,None]);W,L=a.step(V,R,.03)
V2=a.state(heavy,u,v,p,r,R['zc'][:,None]);W2,L2=a.step(V2,R,.03)
expectL=.03*a.G*(rho-light);expectH=.03*a.G*(rho-heavy)
err=max(rel(W[...,2],expectL),rel(W2[...,2],expectH))
chk('actual gas light/heavy same-pressure initial vertical acceleration',np.min(W[...,2])>0 and np.max(W2[...,2])<0 and err<1e-11,local_relative=err,light_accel=float(np.mean(W[...,2]/W[...,0]/.03)),heavy_accel=float(np.mean(W2[...,2]/W2[...,0]/.03)))
# True exchange of mass and tagged material across fixed midpoint. Advective and numerical terms separate.
R=a.refs(24,32);U=a.initial(R);rho,u,v,p,r=a.primitive(U,R['zc'][:,None]);z=R['zc'][:,None];H=R['zf'][-1];x=np.arange(R['nx'])*R['dx'];Lx=R['nx']*R['dx'];k=2*np.pi/Lx
v=3*np.sin(np.pi*z/H)*np.cos(k*x);u=-3*np.pi/(H*k)*np.cos(np.pi*z/H)*np.sin(k*x)
U=a.state(rho,u,v,p,r,z);orig=U.copy();dA=R['dx']*R['dz'];mid=R['nz']//2
adv=diff=tr=net_mass=0.;worst=np.zeros(5);m0=U[:mid,:,0].sum()*dA;q0=U[:mid,:,4].sum()*dA;steps=120;dt=.045
for i in range(steps):
 V,L=a.step(U,R,dt);worst=np.maximum(worst,ledger(U,V,R,L))
 adv+=float(np.sum(abs(L['Lz']['mass_adv'][mid]))*R['dx']*dt)
 diff+=float(np.sum(abs(L['Lz']['mass_diff'][mid]))*R['dx']*dt)
 tr+=float(np.sum(L['Fz'][mid,:,4])*R['dx']*dt)
 net_mass+=float(np.sum(L['Fz'][mid,:,0])*R['dx']*dt);U=V
m1=U[:mid,:,0].sum()*dA;q1=U[:mid,:,4].sum()*dA
chk('120 true-gas steps across two tagged regions, independent exchange and E ledger',np.max(worst)<1e-11 and adv>0 and tr>0 and abs(m1-m0+net_mass)/m0<1e-11 and abs(q1-q0+tr)/q0<1e-11,local=worst[0],global_energy_mass_tracer=worst[1],momentum=worst[2],energy_pressure_flux=worst[3],boundary=worst[4],gross_centered_advective_kg=adv,gross_numerical_diffusive_kg=diff,net_mass_up_kg=net_mass,net_lower_tag_up_kg=tr,lower_mass_error_kg=m1-m0+net_mass,lower_tag_error_kg=q1-q0+tr)
arrays['exchange_initial']=orig;arrays['exchange_final']=U
# Explicit heat/force with true kinetic energy work, random smooth perturbations over multiple steps.
rng=np.random.default_rng(12301);worst=np.zeros(5);minrho=1e99;minT=1e99;minp=1e99;forced=[]
for case in range(8):
 R=a.refs(12,20,lapse=profiles[case%3]);U=a.initial(R,tag=False);rho,u,v,p,r=a.primitive(U,R['zc'][:,None])
 U=a.state(rho*(1+rng.uniform(-.001,.001,rho.shape)),rng.uniform(-.5,.5,rho.shape),rng.uniform(-.5,.5,rho.shape),p*(1+rng.uniform(-.001,.001,p.shape)),rng.uniform(.1,.9,rho.shape),R['zc'][:,None])
 for i in range(10):
    dt=.04;heat=rng.uniform(-50,100,U.shape[:2]) if case%2 else 0.;ax=rng.uniform(-.02,.02,U.shape[:2]) if case%2 else 0.;az=rng.uniform(-.02,.02,U.shape[:2]) if case%2 else 0.
    V,L=a.step(U,R,dt,heat,ax,az);worst=np.maximum(worst,ledger(U,V,R,L))
    rr,ux,vx,pp,rx=a.primitive(V,R['zc'][:,None]);minrho=min(minrho,rr.min());minp=min(minp,pp.min());minT=min(minT,(pp/(rr*a.R)).min())
    if case==0:forced.append(tot_vec(V,R))
    U=V
chk('80 independent closed/forced gas steps mass, energy, physical momentum and pressure work',np.max(worst)<1e-11 and min(minrho,minT,minp)>0,local=worst[0],global_energy_mass_tracer=worst[1],momentum=worst[2],energy_pressure_flux=worst[3],boundary=worst[4],min_density=float(minrho),min_T=float(minT),min_pressure=float(minp))
arrays['random0_totals']=np.array(forced)
# Stored U+G+K identity and reference potential approximation convergence to continuous integral.
from numpy.polynomial.legendre import leggauss
X,W=leggauss(96);errors=[]
for nz in [12,24,48,96]:
 R=a.refs(nz,8,dx=100,dz=2400/nz);U=a.initial(R);T=a.totals(U,R)
 zz=R['zf'][-1]*(X+1)/2;temp=R['T0']-R['lapse']*zz;pp=R['p0']*(temp/R['T0'])**(a.G/(a.R*R['lapse']))
 true=R['zf'][-1]/2*(W@(pp/(a.R*temp)*a.G*zz))*R['nx']*R['dx']
 errors.append(abs(T['gravity']-true)/true)
 chkname=None
chk('cell-centered gravitational potential converges to true height integral',np.min(np.log2(np.array(errors[:-1])/errors[1:]))>1.8,relative_errors=errors,orders=np.log2(np.array(errors[:-1])/errors[1:]).tolist())
# Time refinement on fixed cells with true vertical/horizontal perturbation, same end.
ends=[]
for dt in [.04,.02,.01,.005]:
 R=a.refs(12,24);U=a.initial(R);rho,u,v,p,r=a.primitive(U,R['zc'][:,None]);x=np.arange(R['nx'])*R['dx'];z=R['zc'][:,None]
 U=a.state(rho,u+.3*np.sin(2*np.pi*x/(R['nx']*R['dx'])),v+.5*np.sin(np.pi*z/R['zf'][-1]),p,r,z)
 for _ in range(round(.8/dt)):U,L=a.step(U,R,dt)
 ends.append(U.copy())
errs=[float(np.mean(abs(ends[i+1]-ends[i])/np.maximum(1.,abs(ends[i+1])))) for i in range(3)]
orders=np.log2(np.array(errs[:-1])/errs[1:])
chk('fixed grid time refinement',np.all(np.diff(errs)<0) and min(orders)>.7,adjacent_L1=errs,orders=orders.tolist())
# Stable/neutral/unstable exact lapse background and actual identical smooth perturbation.
# These coarse one-order trajectories are diagnostic only; no asserted growth criterion.
diagnostics=[]
for name,lap in zip(['stable','neutral','unstable'],profiles):
 R=a.refs(24,48,dx=100,dz=100,lapse=lap);U=a.initial(R);rho,u,v,p,r=a.primitive(U,R['zc'][:,None]);z=R['zc'][:,None];x=np.arange(R['nx'])*R['dx'];k=2*np.pi/(R['nx']*R['dx']);H=R['zf'][-1]
 v=.6*np.sin(np.pi*z/H)*np.cos(k*x);u=-.6*np.pi/(H*k)*np.cos(np.pi*z/H)*np.sin(k*x)
 U=a.state(rho,u,v,p,r,z);T0=tot_vec(U,R);th0=a.theta(U,R);dt=.045;series=[];masscross=0.;worst=np.zeros(5)
 for i in range(1201):
    if i%100==0:
        rr,uu,vv,pp,_=a.primitive(U,z)
        series.append([i*dt,np.sqrt(np.mean(vv**2)),np.sqrt(np.mean(uu**2)),np.sqrt(np.mean((a.theta(U,R)-th0)**2)),a.totals(U,R)['kinetic'],masscross])
    if i==1200:break
    V,L=a.step(U,R,dt)
    if i%120==0:worst=np.maximum(worst,ledger(U,V,R,L))
    masscross+=float(np.sum(abs(L['Lz']['mass_adv'][R['nz']//2]))*R['dx']*dt);U=V
 arr=np.array(series);arrays['trajectory_'+name]=arr;arrays['end_'+name]=U
 Eerr=rel(tot_vec(U,R)[[0,3,4]],T0[[0,3,4]])
 diagnostics.append(dict(name=name,lapse_K_m=lap,theta_gradient_K=float(R['tf'][-1]*(a.P0/R['pf'][-1])**(a.R/a.CP)-R['tf'][0]*(a.P0/R['pf'][0])**(a.R/a.CP)),rms_w_start=arr[0,1],rms_w_end=arr[-1,1],rms_w_min=float(arr[:,1].min()),kinetic_start=arr[0,4],kinetic_end=arr[-1,4],tag_plane_gross_centered_advective_kg=arr[-1,-1],conservation=Eerr,local=float(worst[0])))
chk('actual three stratification trajectories numerical conservation (growth diagnostic only)',max(max(d['conservation'],d['local']) for d in diagnostics)<1e-11,trajectories=diagnostics)
# Common-pressure virtual dry displacement sign at two heights for each background.
def accel(theta_parcel,theta_env):return a.G*(theta_parcel/theta_env-1)
for i,d in enumerate(diagnostics):
 R=a.refs(24,48,lapse=profiles[i]);th=R['tf']*(a.P0/R['pf'])**(a.R/a.CP)
 d['virtual_up_accel_m_s2']=float(accel(th[10],th[14]))
checkacc=[d['virtual_up_accel_m_s2'] for d in diagnostics]
chk('virtual dry parcel stable, neutral, unstable signs (not actual convective growth)',checkacc[0]<0 and abs(checkacc[1])<1e-12 and checkacc[2]>0,upward_displacement_accel=checkacc)
# Apply exactly the predeclared adiabatic parcel contrast as density perturbation
# into actual gas at a fixed receiving row, with same ambient pressure & zero velocity.
# The receiving cell average is scaled by ambient/parcel face theta ratio to
# avoid hydrostatic quadrature's tiny neutral discrepancy.
actual_acc=[];actual_expect=[];actual_err=0.
for k,lap in enumerate(profiles):
 R=a.refs(24,48,lapse=lap);U=a.initial(R);rho,u,v,p,r=a.primitive(U,R['zc'][:,None])
 th=R['tf']*(a.P0/R['pf'])**(a.R/a.CP);q=rho.copy()
 q[14]*=th[14]/th[10]
 V=a.state(q,u,v,p,r,R['zc'][:,None]);W,LL=a.step(V,R,.04)
 acc=float(np.mean(W[14,:,2]/q[14]/.04))
 expected=a.G*(th[10]/th[14]-1.)
 actual_acc.append(acc);actual_expect.append(expected);actual_err=max(actual_err,abs(acc-expected))
chk('stratified parcel contrast inserted into true gas gives initial buoyancy sign',actual_acc[0]<0 and abs(actual_acc[1])<1e-10 and actual_acc[2]>0 and actual_err<1e-10,actual_accel_m_s2=actual_acc,expected=actual_expect,max_abs_error_m_s2=actual_err)

# Periodic seam and explicit invalid-state rejection.
R=a.refs(12,24);U=a.initial(R);rho,u,v,p,r=a.primitive(U,R['zc'][:,None]);x=np.arange(R['nx'])*R['dx'];U=a.state(rho,u+.3*np.sin(2*np.pi*x/(R['nx']*R['dx'])),v,p,r,R['zc'][:,None])
V,L=a.step(U,R,.04);W,L2=a.step(np.roll(U,1,axis=1),R,.04)
chk('periodic seam index shift exact',np.array_equal(W,np.roll(V,1,axis=1)))
def reject(name,fn):
 old=U.copy();ok=False
 try:fn()
 except ValueError:ok=True
 chk(name,ok and np.array_equal(U,old))
reject('CFL exceeded',lambda:a.step(U,R,a.maxdt(U,R)*1.01))
reject('nonpositive pressure after cooling',lambda:a.step(U,R,.04,heat=-1e12))
reject('nonfinite forcing rejected',lambda:a.step(U,R,.04,heat=np.nan))
reject('invalid tracer rejected',lambda:a.state(rho,u,v,p,2.,R['zc'][:,None]))
path=OUT/'traces.npz'
with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for key in sorted(arrays):
    b=io.BytesIO();np.save(b,arrays[key],allow_pickle=False);zi=zipfile.ZipInfo(key+'.npy',(1980,1,1,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b.getvalue())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
report=dict(checks=checks,passed=sum(c['passed'] for c in checks),total=len(checks),trace_sha256=sha(path),source_sha256=sha(OUT/'air.py'),contract_sha256=sha(OUT/'contract.md'),numpy=np.__version__,diagnostic_trajectories=diagnostics)
(OUT/'review.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
if not all(c['passed'] for c in checks):raise SystemExit(1)
