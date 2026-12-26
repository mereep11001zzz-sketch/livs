import json,hashlib,io,zipfile
from pathlib import Path
import numpy as np
from numpy.polynomial.legendre import leggauss
import hydrostatic as h
import thermo119 as t
OUT=Path(__file__).resolve().parent
checks=[];arrays={}
def chk(name,ok,**details):checks.append(dict(name=name,passed=bool(ok),**details))
def rel(a,b):return float(np.max(abs(np.asarray(a)-b)/np.maximum(1.,abs(np.asarray(b)))))
def snap(s):return np.r_[s['m'],s['theta'],s['B'],s['H'],s['M'],s['x'],s['v']]
rng=np.random.default_rng(12201)
# Independent hydrostatic vertical integration, pressure gradient and absolute geopotential.
g,w=leggauss(96)
def independent_layer(C):
    pt=C['p_top'];pb=C['p_bottom'];th=C['theta'];m=C['m'];base=C['z_bottom']
    pp=(pt+pb)/2+(pb-pt)/2*g;ww=w*(pb-pt)/2/h.G
    T=th*(pp/h.P0)**h.KAPPA
    z=[]
    for q in pp:
        pn=(q+pb)/2+(pb-q)/2*g;tn=th*(pn/h.P0)**h.KAPPA
        z.append(base+h.R/h.G*(pb-q)/2*(w@(tn/pn)))
    height=h.R/h.G*(pb-pt)/2*(w@(T/pp))
    return np.array([ww.sum(),ww@(h.CV*T),ww@(h.G*np.array(z)),height])
worst=0.;worst_p=0.;worst_work=0.;deriv=0.;samples=[];min_T=1e99;min_rho=1e99;min_p=1e99;min_depth=1e99
for k in range(24):
    s=h.make(m=rng.uniform([2500,1600],[4500,3500]),theta=rng.uniform([285,300],[330,350]),M=float(rng.uniform(50,300)),B=float(rng.uniform(-500,3000)))
    s['x']+=rng.uniform(-100,100);A=h.read(s)
    for C in [A['lower'],A['upper']]:
        Q=independent_layer(C);actual=np.array([C['m'],C['U'],C['G'],C['z_top']-C['z_bottom']])
        worst=max(worst,rel(Q,actual));worst_p=max(worst,abs((C['p_bottom']-C['p_top'])/h.G-C['m'])/C['m']);min_T=min(min_T,C['Ttop'],C['Tbottom']);min_rho=min(min_rho,C['rho_top'],C['rho_bottom']);min_p=min(min_p,C['p_top']);min_depth=min(min_depth,C['z_top']-C['z_bottom'])
    # Independently finite difference true gas + piston potential; pressure force is minus derivative.
    def E_at(x):
        ss=h.copy(s);ss['x']=x;R=h.read(ss);return np.array([R['lower']['E'],R['upper']['E'],R['piston_G']])
    x0=s['x'];eps=1.
    fd=(E_at(x0-2*eps)-8*E_at(x0-eps)+8*E_at(x0+eps)-E_at(x0+2*eps))/(12*eps)
    expected=np.array([-A['lower']['p_top'],A['upper']['p_bottom'],s['M']*h.G])
    deriv=max(deriv,rel(fd,expected))
    x1=x0+rng.choice([-1.,1.])*100.
    pl,pu=h.pressure_integral(s,x0,x1,order=32);work=np.array([-pl,pu,s['M']*h.G])*(x1-x0)
    actual=E_at(x1)-E_at(x0)
    worst_work=max(worst_work,rel(work,actual))
    samples.append([x0,x1,A['lower']['p_top'],A['upper']['p_bottom'],*work,*actual])
arrays['work_24']=np.array(samples)
chk('24 columns independent U/G/height integral, pressure mass, virtual work gradient and reversible path',max(worst,worst_p)<1e-11 and max(deriv,worst_work)<1e-9 and min(min_T,min_rho,min_p,min_depth)>0,layer_integral_relative=worst,pressure_mass_relative=worst_p,virtual_work_derivative_relative=deriv,reversible_work_relative=worst_work,min_T_K=min_T,min_density_kg_m3=min_rho,min_pressure_Pa=min_p,min_depth_m=min_depth)
# Mechanical equilibrium from pressure difference = weight, stable restoring sign.
s=h.make();A=h.read(s);S,L=h.pressure_step(s,.1)
chk('hydrostatic piston equilibrium pressure jump supports actual weight',abs(A['lower']['p_top']-A['upper']['p_bottom']-s['M']*h.G)<1e-7 and abs(S['x']-s['x'])<1e-8 and abs(S['v'])<1e-8,force_residual_N=A['force'],height_m=s['x'],pressure_jump_Pa=A['lower']['p_top']-A['upper']['p_bottom'],weight_N=s['M']*h.G)
a=h.copy(s);a['x']+=10.;b=h.copy(s);b['x']-=10.
A1,L1=h.pressure_step(a,.1);B1,L2=h.pressure_step(b,.1)
chk('mechanical restoring pressure force reverses displaced interface',A1['v']<0 and B1['v']>0 and h.read(a)['force']<0 and h.read(b)['force']>0,upper_displaced_force_N=h.read(a)['force'],lower_displaced_force_N=h.read(b)['force'])
# Independent pressure/gravity impulse and work with random isolated forced or closed steps.
worst=np.zeros(10);cases=[]
for k in range(64):
    s=h.make(m=rng.uniform([2500,1600],[4500,3500]),theta=rng.uniform([285,300],[330,350]),M=float(rng.uniform(100,300)),B=float(rng.uniform(-500,3000)),v=float(rng.choice([-1,1])*rng.uniform(3,6)))
    s['x']+=rng.uniform(-8,8);A=h.read(s);dt=.1
    ext=float(rng.uniform(-500,500)) if k%2 else 0.;heat=rng.uniform(-4000,8000,2) if k%2 else np.zeros(2);drag=float(rng.uniform(1.,20.));qfrac=float(rng.uniform(0,1))
    S,L=h.step(s,dt,drag,ext,heat,qfrac);P=h.read(L['postpressure']);B=h.read(S)
    dx=L['postpressure']['x']-s['x']
    pl,pu=h.pressure_integral(s,s['x'],L['postpressure']['x'],order=24)
    force=pl-pu-s['M']*h.G
    gaswork=np.array([-pl,pu])*dx;gas_actual=np.array([P['lower']['E']-A['lower']['E'],P['upper']['E']-A['upper']['E']])
    grav=-(s['M']*h.G)*dx;wall=(pl-pu)*dx
    wscale=max(1.,np.sum(abs(gaswork)))
    workerr=max(np.max(abs(gaswork-gas_actual)),abs(P['piston_G']-A['piston_G']+grav),abs(P['piston_K']-A['piston_K']-wall-grav-ext*dx))/wscale
    scale=max(1.,abs(A['total']))
    forcederr=abs(B['total']-A['total']-ext*dx-dt*heat.sum())/scale
    pressureerr=abs(P['total']-A['total']-ext*dx)/scale
    masserr=rel(s['m'],S['m'])
    forceerr=rel([pl,pu],[L['p_lower'],L['p_upper']])
    impulse=abs(s['M']*(L['postpressure']['v']-s['v'])-dt*(force+ext))/max(1.,abs(dt*(force+ext)),abs(s['M']*s['v']))
    dragerr=abs(P['piston_K']-B['piston_K']-L['drag_heat'])/max(1.,P['piston_K'])
    actualheat=np.array([B['lower']['E']-P['lower']['E'],B['upper']['E']-P['upper']['E']])
    heaterr=float(np.max(abs(actualheat-L['heat_each'])))/scale
    lid=max(B['lower']['height_error_m'],B['upper']['height_error_m'])
    graverr=abs(grav-L['piston_gravity_work'])/max(1.,abs(grav))
    worst=np.maximum(worst,[forcederr,pressureerr,masserr,workerr,forceerr,impulse,dragerr,heaterr,lid,graverr])
    cases.append([s['x'],s['v'],S['x'],S['v'],A['total'],B['total'],ext,dx,*heat,drag,L['drag_heat']])
arrays['forced_64']=np.array(cases)
chk('64 closed/forced dynamic steps E+G+K, independent pressure work and gravity impulse, drag heat',np.max(worst[[0,1,4,5,6,7]])<1e-11 and worst[2]<1e-12 and worst[3]<1e-9 and worst[8]<1e-7 and worst[9]<1e-9,energy=worst[0],pressure_only=worst[1],mass=worst[2],work_scale=worst[3],pressure=worst[4],impulse=worst[5],drag_return=worst[6],heat_local=worst[7],height_error_m=worst[8],gravity_work=worst[9])
# Fixed terrain datum shift affects absolute G only; dynamics independent.
s=h.make(B=0.,v=1.);s['x']+=4.;a=h.copy(s);a['B']=2500.;b=h.copy(s);b['B']=-400.
A=h.read(s);C=h.read(a);D=h.read(b)
S,L=h.step(s,.1,drag=5.,external_heat=[1000,-200]);T,L2=h.step(a,.1,drag=5.,external_heat=[1000,-200]);V,L3=h.step(b,.1,drag=5.,external_heat=[1000,-200])
mass=s['m'].sum()+s['M'];e=max(abs((C['total']-A['total'])-mass*h.G*2500),abs((D['total']-A['total'])+mass*h.G*400))/max(1.,abs(A['total']))
dyn=max(abs(S['x']-T['x']),abs(S['v']-T['v']),abs(S['x']-V['x']),abs(S['v']-V['v']),rel(S['theta'],T['theta']),rel(S['theta'],V['theta']))
chk('terrain datum lower-bound height changes absolute G not pressure/dynamics',e<1e-11 and dyn<1e-9,energy_offset_relative=e,dynamic_absolute_or_rel=dyn,total_mass_kg=mass)
# Heating at equilibrium yields thermal pressure rise and subsequent interface acceleration.
s=h.make();A=h.read(s);S,L=h.step(s,.1,external_heat=[5e7,0.]);B=h.read(S);T,L2=h.pressure_step(S,.1)
chk('lower heating raises pressure and accelerates interface upward',B['lower']['p_top']>A['lower']['p_top'] and T['v']>S['v'],pressure_before_Pa=A['lower']['p_top'],pressure_after_Pa=B['lower']['p_top'],next_force_N=L2['force'])
# Isolated drag: wall K loss returned to gas E, not vanished. Force and gravitational potential handled first.
s=h.make(v=4.);S,L=h.step(s,.1,drag=20.)
P=h.read(L['postpressure']);B=h.read(S);Q=L['drag_heat']
errK=abs(P['piston_K']-B['piston_K']-Q)/Q;errQ=abs(B['lower']['E']+B['upper']['E']-P['lower']['E']-P['upper']['E']-Q)/Q
chk('drag heat returned, nonnegative theta change',Q>0 and errK<1e-10 and errQ<1e-7 and np.all(S['theta']>L['postpressure']['theta']),heat_J=Q,K_loss_relative=errK,gas_heat_relative=errQ)
# Separate dry atmospheric parcel stability diagnostic, no piston.
stable=h.parcel_buoyancy(300,325);neutral=h.parcel_buoyancy(300,300);unstable=h.parcel_buoyancy(325,300)
chk('dry common-pressure parcel stability sign stable/neutral/unstable',stable['lower_up_accel']<0<stable['upper_down_accel'] and unstable['lower_up_accel']>0>unstable['upper_down_accel'] and neutral['lower_up_accel']==neutral['upper_down_accel']==0,stable=stable,neutral=neutral,unstable=unstable)
# W119 continuous-pressure closed-column adjustment on actual dry inputs separately.
a=t.state([2500,3500],[300,325],0.,[.2,.8]);p=30000.;A=t.column(a,p)
b,pn,B,L=t.mix_unstable_rigid(a,p)
stable_valid=False
try:t.mix_unstable_rigid(t.state([2500,3500],[325,300],0.,[.2,.8]),p)
except ValueError:stable_valid=True
chk('continuous W119 dry unstable closed adjustment separate from piston',abs(B['E']-A['E'])/A['E']<1e-11 and abs(B['height']-A['height'])<1e-7 and L['delta_entropy_J_m2_K']>0 and stable_valid,energy_relative=abs(B['E']-A['E'])/A['E'],entropy_J_m2_K=L['delta_entropy_J_m2_K'],stable_rejected=stable_valid)
# Small amplitude actual mechanical mode with gravity weight, theory restoring stiffness.
s=h.make();xeq=s['x'];eps=.05
stiff=-(h.force_at(s['m'],s['theta'],s['H'],s['M'],xeq+eps)-h.force_at(s['m'],s['theta'],s['H'],s['M'],xeq-eps))/(2*eps)
period=2*np.pi*np.sqrt(s['M']/stiff);dt=period/80
s['x']+=.2;A=h.read(s);trace=[[0.,s['x']-xeq,s['v'],A['total']]];Eerr=0.
for i in range(180):
 s,L=h.pressure_step(s,dt);B=h.read(s)
 trace.append([(i+1)*dt,s['x']-xeq,s['v'],B['total']]);Eerr=max(Eerr,abs(B['total']-A['total'])/A['total'])
trace=np.array(trace);cross=[]
for x,y in zip(trace[:-1],trace[1:]):
 if x[1]*y[1]<0:cross.append(x[0]+(y[0]-x[0])*(-x[1])/(y[1]-x[1]))
measured=2*np.mean(np.diff(cross));freqerr=abs(measured-period)/period
arrays['vertical_oscillation']=trace
chk('massive vertical piston small-amplitude period and closed energy',freqerr<.02 and Eerr<1e-11,linear_period_s=period,measured_period_s=float(measured),relative=freqerr,energy=Eerr,stiffness_N_per_m=stiff)
# Second order common endpoint & reversible reconstruction.
ends=[]
for dt in [.2,.1,.05,.025]:
 s=h.make(v=.6);s['x']+=2.
 for i in range(round(3./dt)):s,L=h.pressure_step(s,dt)
 ends.append(np.array([s['x'],s['v']]))
errs=[float(np.linalg.norm(ends[i]-ends[i+1])) for i in range(3)];orders=np.log2(np.array(errs[:-1])/errs[1:])
chk('vertical midpoint time refinement',np.min(orders)>1.8,adjacent_errors=errs,orders=orders.tolist())
arrays['refined_endpoints']=np.array(ends)
A=h.make(v=.7);A['x']+=2.;s=h.copy(A)
for i in range(24):s,L=h.pressure_step(s,.1)
s['v']*=-1
for i in range(24):s,L=h.pressure_step(s,.1)
err=max(abs(s['x']-A['x']),abs(s['v']+A['v']))
chk('adiabatic state exact and forward/reverse recovery',np.array_equal(A['m'],s['m']) and np.array_equal(A['theta'],s['theta']) and err<1e-8,recovery_absolute=err)
def reject(name,s,fn):
 before=snap(s);ok=False
 try:fn()
 except ValueError:ok=True
 chk(name,ok and np.array_equal(before,snap(s)))
s=h.make(v=-10000.)
reject('compartment over-compression rejected',s,lambda:h.pressure_step(s,1.))
s=h.make()
reject('negative dt rejected',s,lambda:h.step(s,-1.))
reject('negative drag rejected',s,lambda:h.step(s,.1,drag=-1.))
reject('infeasible negative heat rejected',s,lambda:h.step(s,.1,external_heat=[-1e15,0.]))
reject('nonfinite force rejected',s,lambda:h.step(s,.1,external_force=np.nan))
s=h.make();s['x']+=.001;before=snap(s);ok=False
try:h.pressure_step(s,2.5)
except ValueError as e:ok=str(e)=='implicit vertical step non-converged'
chk('implicit non-convergence explicit rejection, unchanged state',ok and np.array_equal(snap(s),before))

path=OUT/'traces.npz'
with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for key in sorted(arrays):
    b=io.BytesIO();np.save(b,arrays[key],allow_pickle=False);zi=zipfile.ZipInfo(key+'.npy',(1980,1,1,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b.getvalue())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
report=dict(checks=checks,passed=sum(c['passed'] for c in checks),total=len(checks),trace_sha256=sha(path),source_sha256=sha(OUT/'hydrostatic.py'),dependency_sha256=sha(OUT/'thermo119.py'),contract_sha256=sha(OUT/'contract.md'),numpy=np.__version__,scipy=__import__('scipy').__version__)
(OUT/'review.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
if not all(c['passed'] for c in checks):raise SystemExit(1)
