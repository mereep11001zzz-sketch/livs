import json, hashlib, io, zipfile
from pathlib import Path
import numpy as np
from numpy.polynomial.legendre import leggauss
import thermo as t
OUT=Path(__file__).resolve().parent
checks=[]; arrays={}
def chk(name,ok,**detail):checks.append(dict(name=name,passed=bool(ok),**detail))
def rel(a,b):return float(np.max(abs(np.asarray(a)-b)/np.maximum(1.,abs(np.asarray(b)))))
def mass(C):return np.array([C[x] for x in ['mass','dry','water','tracer']])
def reject(name,a,fn):
    before=a.copy();ok=False
    try:fn()
    except ValueError:ok=True
    chk(name,ok and np.array_equal(a,before))
def integ_independent(a,p_top):
    x,w=leggauss(96);n=len(a)
    p=np.r_[p_top,p_top+t.G*np.cumsum(a[:,0])]
    cp=t.CPD+(t.CPV-t.CPD)*a[:,2];R=t.RD+(t.RV-t.RD)*a[:,2]
    z0=0.;E=np.zeros((n,3));z=np.zeros(n+1)
    for i in range(n-1,-1,-1):
        # independent direct numerical integration; no analytic height or Tbar borrowed
        pp=(p[i]+p[i+1])/2+(p[i+1]-p[i])/2*x;ww=w*(p[i+1]-p[i])/2
        T=a[i,1]*(pp/t.P0)**(R[i]/cp[i])
        zs=[]
        for q in pp:
            pnode=(q+p[i+1])/2+(p[i+1]-q)/2*x
            temp=a[i,1]*(pnode/t.P0)**(R[i]/cp[i])
            zs.append(z0+R[i]/t.G*(p[i+1]-q)/2*(w@(temp/pnode)))
        z[i]=z0+R[i]/t.G*(ww@(T/pp));z0=z[i]
        E[i]=[(ww@((cp[i]-R[i])*T+t.EV*a[i,2]))/t.G,ww@np.array(zs),ww@(cp[i]*T+t.EV*a[i,2])/t.G]
    return E,z
rng=np.random.default_rng(11901)
max_quad=max_ideal=max_z=0.;min_T=1e9;min_dz=1e9;min_density=1e9;max_dp=0.
for k in range(64):
    n=int(rng.integers(1,11));a=t.state(rng.uniform(50,2500,n),rng.uniform(210,390,n),rng.uniform(0,.03,n),rng.uniform(0,1,n))
    p=float(rng.uniform(3000,50000));C=t.column(a,p);E,z=integ_independent(a,p)
    # local comparison normalized against entire-layer energy. Near-zero altitude excluded in ratio by 1m/J.
    max_quad=max(max_quad,rel(np.stack([C[x] for x in ['internal','potential','enthalpy']],axis=1),E))
    max_z=max(max_z,rel(C['z'],z));max_ideal=max(max_ideal,abs(C['E']-(C['enthalpy'].sum()-p*C['height']))/C['E'])
    min_T=min(min_T,C['Tmean'].min());min_dz=min(min_dz,C['dz'].min());min_density=min(min_density,C['rho_top'].min(),C['rho_bottom'].min());max_dp=max(max_dp,rel(np.diff(C['p'])/t.G,a[:,0]))
chk('64 hydrostatic columns independent U/P/H and height integral',max(max_quad,max_z,max_ideal)<1e-11 and max_dp<1e-12 and min_density>0,energy_relative=max_quad,height_relative=max_z,hydrostatic_identity=max_ideal,min_mean_T_K=float(min_T),min_thickness_m=float(min_dz),min_endpoint_density_kg_m3=float(min_density),pressure_mass_relative=max_dp)
# W118 bridge (mean T preserved, extensive mass/water/tracer preserved).
u=np.array([900.,1300.,1800.]);q=np.array([.001,.006,.02]);r=np.array([.1,.2,.3]);temp=np.array([240.,270.,300.])
W118=np.stack([u,u*q,u*r,t.CPD*u*temp+t.EV*u*q],axis=1)
a=t.from_w118(W118,30000.);C=t.column(a,30000.)
chk('W118 bridge mass, Q, tracer and layer mean T',rel(a[:,0],u)<1e-12 and rel(a[:,0]*a[:,2],W118[:,1])<1e-12 and rel(a[:,0]*a[:,3],W118[:,2])<1e-12 and rel(C['Tmean'],temp)<1e-12,legacy_H=float(W118[:,3].sum()),new_H=float(C['enthalpy'].sum()),new_E=C['E'])
arrays['bridge_W118']=W118;arrays['bridge_W119']=a
# Broad pressure-work reversibility and independent work from actual geometric endpoints.
worst_E=worst_reverse=worst_m=0.
for k in range(32):
    n=int(rng.integers(2,9));a=t.state(rng.uniform(500,2500,n),rng.uniform(250,380,n),rng.uniform(0,.03,n),rng.uniform(0,1,n))
    p1=float(rng.uniform(10000,45000));p2=p1*float(rng.uniform(.4,2.))
    A=t.column(a,p1);B,L=t.piston(a,p1,p2);A2,L2=t.piston(a,p2,p1)
    worst_E=max(worst_E,abs(L['delta_E']-L['work'])/max(A['E'],B['E']))
    worst_reverse=max(worst_reverse,abs(L['work']+L2['work'])/A['E'],rel(A2['z'],A['z']),rel(A2['Tmean'],A['Tmean']))
    worst_m=max(worst_m,rel(mass(B),mass(A)))
chk('32 reversible piston cycles with independent pressure work',max(worst_E,worst_reverse,worst_m)<1e-11,energy_residual=worst_E,reverse=worst_reverse,mass=worst_m)
# Numerically independent trapezoidal work using endpoints p,z rather than derivative:
a=t.state([1200,2400,3400],[300,320,340],.01,[.1,.5,.8])
p1,p2=30000.,5000.;A=t.column(a,p1);B,L=t.piston(a,p1,p2)
errs=[]
for steps in [16,32,64,128,256]:
    pp=np.linspace(p1,p2,steps+1);zz=np.array([t.column(a,p)['height'] for p in pp])
    w=-np.sum((pp[:-1]+pp[1:])/2*np.diff(zz));errs.append(abs(w-L['work'])/abs(L['work']))
    arrays['piston_'+str(steps)]=np.stack([pp,zz],axis=1)
order=np.log2(np.array(errs[:-1])/errs[1:])
chk('independent piston endpoint work convergence',np.min(order)>1.8 and np.max(np.diff(errs))<0,relative_errors=errs,orders=order.tolist(),high_order_work_J_m2=L['work'])
chk('expansion work negative, internal cooling, gravitational rise',L['work']<0 and L['delta_internal']<0 and L['delta_potential']>0 and B['height']>A['height'])
# fixed-p heat forcing; include signed heating/cooling, per-layer enthalpy and pressure work
worst_E=worst_layer=worst_m=0.;forced=[]
for k in range(64):
    n=int(rng.integers(2,9));a=t.state(rng.uniform(100,2000,n),rng.uniform(250,370,n),rng.uniform(0,.03,n),rng.uniform(0,1,n))
    p=float(rng.uniform(8000,45000));A=t.column(a,p)
    heat=rng.uniform(-.1,.1,n)*(A['enthalpy']-a[:,0]*a[:,2]*t.EV)
    b,B,L=t.heat_const_pressure(a,p,heat)
    # Independent heat identity uses independently quadratured both enthalpy and energies
    e0,z0=integ_independent(a,p);e1,z1=integ_independent(b,p)
    w=-p*(z1[0]-z0[0]);dE=np.sum(e1[:,:2]-e0[:,:2])
    worst_E=max(worst_E,abs(dE-heat.sum()-w)/A['E'],abs(L['delta_E']-L['heat']-L['work'])/A['E'])
    worst_m=max(worst_m,rel(mass(B),mass(A)));worst_layer=max(worst_layer,float(np.max(abs(e1[:,2]-e0[:,2]-heat)/np.maximum(1.,abs(e0[:,2])))))
    forced.append([p,A['height'],B['height'],A['E'],B['E'],L['heat'],L['work']])
arrays['forced_heat_64']=np.array(forced)
chk('64 forced fixed-pressure heating/cooling independent ledger',max(worst_E,worst_m,worst_layer)<1e-11,energy_residual=worst_E,layer_heat_relative=worst_layer,mass_relative=worst_m)
# Closed rigid-lid convective adjustment, uniform frozen composition only.
max_E=max_H=max_M=0.;min_S=1e99;mixed=[]
for k in range(48):
    n=int(rng.integers(2,9));theta=np.sort(rng.uniform(220,390,n));a=t.state(rng.uniform(500,1800,n),theta,float(rng.uniform(0,.02)),rng.uniform(.01,.99,n))
    p=float(rng.uniform(10000,40000));A=t.column(a,p)
    b,pnew,B,L=t.mix_unstable_rigid(a,p)
    max_E=max(max_E,abs(B['E']-A['E'])/A['E']);max_H=max(max_H,abs(B['height']-A['height']));max_M=max(max_M,rel(mass(B),mass(A)))
    min_S=min(min_S,L['delta_entropy_J_m2_K'])
    if not np.all(b[:,1]==b[0,1]):raise AssertionError('nonuniform neutral state')
    mixed.append([p,pnew,A['height'],B['height'],A['E'],B['E'],L['delta_entropy_J_m2_K']])
arrays['closed_mixing_48']=np.array(mixed)
chk('48 closed rigid lid unstable column neutral mixing energy/mass & entropy',max_E<1e-11 and max_H<1e-7 and max_M<1e-12 and min_S>=0,energy_relative=max_E,height_abs_m=max_H,mass_relative=max_M,min_entropy_gain_J_m2K=min_S)
# Prescribed parcel displacement at rigid lid, opposite work signs, reservoir.
a=t.state([1000]*3,[360,330,300],.01,[.1,.5,.8]);p=30000.;A=t.column(a,p)
b,pb,B,L=t.swap_at_fixed_lid(a,p,0,2,1e9)
c,pc,C,L2=t.swap_at_fixed_lid(b,pb,0,2,L['final_reservoir'])
res1=abs(A['E']+L['initial_reservoir']-B['E']-L['final_reservoir'])/(A['E']+L['initial_reservoir'])
res2=abs(A['E']+L['initial_reservoir']-C['E']-L2['final_reservoir'])/(A['E']+L['initial_reservoir'])
chk('rigid lid stable parcel swap and reverse mechanical reservoir',np.array_equal(a,c) and L['work_to_atmosphere']>0 and L2['work_to_atmosphere']<0 and max(res1,res2,rel(mass(A),mass(B)),rel(A['p'],C['p']))<1e-11 and abs(B['height']-A['height'])<1e-7,closed_energy_relative=max(res1,res2),work_stable_J_m2=L['work_to_atmosphere'],work_reverse_J_m2=L2['work_to_atmosphere'],height_error_m=abs(B['height']-A['height']))
arrays['swap_states']=np.stack([a,b,c]);arrays['swap_p_top']=np.array([p,pb,pc])
reject('mechanical reservoir cannot implicitly borrow energy',a,lambda:t.swap_at_fixed_lid(a,p,0,2,0.))
reject('stable column closed convective adjustment refused',a,lambda:t.mix_unstable_rigid(a,p))
reject('varying moisture entropy-mix unsupported',a,lambda:t.mix_unstable_rigid(t.state([1000]*3,[300,320,340],[.01,.02,.03]),p))
reject('negative heating causing nonpositive theta refused',a,lambda:t.heat_const_pressure(a,p,-1e10))
reject('nonpositive top pressure refused',a,lambda:t.column(a,0.))
reject('invalid nonfinite heat refused',a,lambda:t.heat_const_pressure(a,p,np.nan))
reject('unphysical humidity refused',a,lambda:t.state([1000],[300],1.01))
reject('nonpositive mass refused',a,lambda:t.state([0],[300]))
reject('nonpositive theta refused',a,lambda:t.state([1000],[0]))
# Limiting pure dry uniform and infinitesimal pressure work (zero) / zero heat exact.
dry=t.state([1000,2000],[300,300],0.,0.)
A=t.column(dry,p);B,L=t.piston(dry,p,p);b,B2,L2=t.heat_const_pressure(dry,p,0.)
chk('zero heat/zero work and dry tracer exact',np.array_equal(dry,b) and B['E']==A['E'] and B2['E']==A['E'] and L['work']==L['delta_E']==L2['work']==L2['delta_E']==0 and A['water']==A['tracer']==0.)
path=OUT/'traces.npz'
with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for key in sorted(arrays):
        buf=io.BytesIO();np.save(buf,arrays[key],allow_pickle=False)
        zi=zipfile.ZipInfo(key+'.npy',(1980,1,1,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED
        z.writestr(zi,buf.getvalue())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
report=dict(checks=checks,passed=sum(c['passed'] for c in checks),total=len(checks),trace_sha256=sha(path),source_sha256=sha(OUT/'thermo.py'),contract_sha256=sha(OUT/'contract.md'),numpy=np.__version__)
(OUT/'review.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
if not all(c['passed'] for c in checks):raise SystemExit(1)
