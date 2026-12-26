import json,hashlib,io,zipfile
from pathlib import Path
import numpy as np
from numpy.polynomial.legendre import leggauss
import feedback as f
import thermo119 as t
OUT=Path(__file__).resolve().parent
checks=[];arrays={}
def chk(name,ok,**details):checks.append(dict(name=name,passed=bool(ok),**details))
def rel(a,b):return float(np.max(abs(np.asarray(a)-b)/np.maximum(1.,np.abs(np.asarray(b)))))
def mass(A):return np.array([A[k] for k in ['mass','water','dry','tracer','width']])
def init(n=4,amp=0.,vel=0.):
    a=f.parcels([2e6,4e6],[315,310],.01,[.1,.7])
    return f.make([a.copy() for _ in range(n)],d=amp*(-1.)**np.arange(n),v=vel)
def snapshot(s):return np.r_[s['d'],s['v'],f.widths(s)]
g,w=leggauss(96)
def independent_I(a,width,H):
    C=f.read_column(a,width,H)['C'];p=C['p'];q=a[:,2];theta=a[:,1]
    I=0.
    for i in range(2):
        pp=(p[i]+p[i+1])/2+(p[i+1]-p[i])/2*g
        T=theta[i]*(pp/t.P0)**C['k'][i]
        # ∫ p dz = integral R T/g dp, independent quadrature of hydrostatic relation.
        I+=(p[i+1]-p[i])/2*(w@(C['R'][i]*T))/t.G
    return float(I)
rng=np.random.default_rng(12101);worst_I=worst_deriv=worst_work=0.;compression=[]
for k in range(24):
    a=f.parcels(rng.uniform([1.5e6,3e6],[3e6,5e6]),rng.uniform([300,290],[345,325]),rng.uniform(.001,.022,2),rng.uniform(.1,.9,2))
    W=float(rng.uniform(700,1400));H=7000.;A=f.read_column(a,W,H)
    I=independent_I(a,W,H);worst_I=max(worst_I,rel(A['I'],I),rel(f.I_at(a,W,H),I))
    eps=.001*W
    # Fourth-order central derivative of full independently reconstructed air energy.
    E=lambda w:f.read_column(a,w,H)['air_energy']
    derivative=(E(W-2*eps)-8*E(W-eps)+8*E(W+eps)-E(W+2*eps))/(12*eps)
    worst_deriv=max(worst_deriv,abs(derivative+I)/I)
    W1=W*.85;B=f.read_column(a,W1,H)
    wi=-f.avg_I(a,W,W1,H,order=32)*(W1-W)
    worst_work=max(worst_work,abs(B['air_energy']-A['air_energy']-wi)/abs(wi))
    compression.append([W,W1,A['p'],B['p'],A['air_energy'],B['air_energy'],wi])
    if not(B['p']>A['p'] and B['internal']>A['internal'] and B['C']['Tmean'].mean()>A['C']['Tmean'].mean()):raise AssertionError('compression effect sign')
arrays['compression_24']=np.array(compression)
chk('24 pressure force hydrostatic quadrature, width-gradient and reversible work',worst_I<1e-11 and worst_deriv<1e-9 and worst_work<1e-9,force_relative=worst_I,width_energy_derivative_relative=worst_deriv,work_relative=worst_work)
# Uniform rest and Galilean-like uniform translation of the walls only.
s=init();S,L=f.step(s,.2,drag=2e5);chk('uniform rest exact',np.array_equal(snapshot(s),snapshot(S)) and np.array_equal(s['air'],S['air']))
s=init(4,0.,2.);S,L=f.step(s,.2,drag=2e5)
chk('uniform wall translation, no pressure or friction force',rel(S['v'],s['v'])<1e-12 and rel(f.widths(S),f.widths(s))<1e-12 and np.max(abs(L['force']))<1e-8 and np.sum(L['drag_heat'])==0.)
# gradient sign and reversal from actual pressure force. Counterpart pressure forces telescope.
s=init(4,2.);A=f.totals(s);S,L=f.pressure_step(s,.2)
I=np.array([c['I'] for c in A['columns']]);F0=np.roll(I,1)-I
s2=init(4,-2.);S2,L2=f.pressure_step(s2,.2)
chk('pressure gradient acceleration sign and reversed geometry',np.all(F0*S['v']>0) and np.all(S['v']*S2['v']<0) and abs(L['force'].sum())<1e-7 and abs(L2['force'].sum())<1e-7,initial_force_N=F0.tolist(),velocity_m_s=S['v'].tolist(),reverse_velocity_m_s=S2['v'].tolist())
# Independent full ledger each phase, including pressure work and friction heat.
def ledger(old,new,L,dt):
    A=f.totals(old);P=f.totals(L['postpressure']);B=f.totals(new)
    w0=f.widths(old);w1=f.widths(L['postpressure']);delta=L['displacement']
    # Re-integrate pressure path using 12 point quadrature of W119 endpoint pressure-integral (fast evaluator separately verified).
    xx,ww=leggauss(12)
    I=np.array([.5*sum(w*f.read_column(a,(u+v)/2+(v-u)/2*x,old['H'])['I'] for x,w in zip(xx,ww)) for a,u,v in zip(old['air'],w0,w1)])
    F=np.roll(I,1)-I;gas=-I*(w1-w0);wall=F*delta;ext=L['external_force']*delta
    gasE=np.array([c['air_energy'] for c in P['columns']])-np.array([c['air_energy'] for c in A['columns']])
    masserr=rel(mass(A),mass(B));scale=max(1.,A['total'])
    workscale=max(1.,np.sum(abs(gas)))
    energy=abs(B['total']-A['total']-ext.sum()-L['external_heat'].sum())/scale
    pressure_E=abs(P['total']-A['total']-ext.sum())/scale
    work=max(abs((P['K']-A['K'])-wall.sum()-ext.sum()),abs(gas.sum()+wall.sum()),np.max(abs(gasE-gas)))/workscale
    force_err=float(np.max(abs(I-L['pressure'])/np.maximum(1.,abs(I))))
    momentum=abs(B['momentum']-A['momentum']-dt*L['external_force'].sum())/max(1.,np.sum(old['wall_mass']*abs(new['v'])),np.sum(old['wall_mass']*abs(old['v'])))
    vm=(L['velocity_predrag']+L['velocity_postdrag'])/2
    # Force here dependent on explicit user of step; verify drag K loss equals exact heat and per-column returned energy.
    drag_err=abs(P['K']-B['K']-L['drag_heat'].sum())/max(1.,abs(P['K']),abs(B['K']))
    actual_heat=np.array([c['air_energy'] for c in B['columns']])-np.array([c['air_energy'] for c in P['columns']])
    heaterr=float(np.max(abs(actual_heat-L['drag_heat']-L['external_heat'])))/scale
    lid=max(abs(c['height']-old['H']) for c in B['columns'])
    return np.array([energy,pressure_E,masserr,work,force_err,momentum,drag_err,heaterr,lid])
worst=np.zeros(9);forced=[];min_width=1e99;miderr=0.
for case in range(8):
    n=4 if case%2==0 else 5
    a=[f.parcels(rng.uniform([1.6e6,3.6e6],[2.4e6,4.4e6]),rng.uniform([307,300],[330,315]),rng.uniform(.002,.02,2),rng.uniform(.1,.9,2)) for _ in range(n)]
    s=f.make(a,d=rng.uniform(-2,2,n),v=rng.uniform(-1,1,n))
    for k in range(8):
        dt=.2;ext=rng.uniform(-2e5,2e5,n) if case%2 else np.zeros(n);heat=rng.uniform(-1e7,2e7,n) if case%2 else np.zeros(n)
        drag=rng.uniform(0,4e5,n)
        S,L=f.step(s,dt,drag,ext,heat)
        worst=np.maximum(worst,ledger(s,S,L,dt))
        min_width=min(min_width,f.widths(S).min());miderr=max(miderr,L['midpoint_error_m'])
        if case==0:forced.append(np.stack([snapshot(s),snapshot(S)]))
        s=S
arrays['random_case0']=np.array(forced)
chk('64 closed/forced steps independent E+K, pressure work, drag, momentum and mass ledgers',np.max(worst[[0,1,4,5,6,7]])<1e-11 and worst[2]<1e-12 and worst[3]<1e-9 and worst[8]<1e-7 and min_width>f.MIN_W,energy=worst[0],pressure_energy=worst[1],mass=worst[2],work_scale=worst[3],independent_pressure=worst[4],momentum=worst[5],drag_return=worst[6],heat_local=worst[7],lid_error_m=worst[8],min_width_m=min_width,midpoint_position_error_m=miderr)
# Thermal feedback after explicit heating: same initial geometry and velocity,
# next pressure force diverges from control due hot column I increase.
s=init();a0=f.totals(s);S,L=f.step(s,.2,external_heat=[5e10,0,0,0]);a1=f.totals(S)
P,LL=f.pressure_step(S,.2);I=np.array([c['I'] for c in a1['columns']])
chk('external heat returns as pressure rise and subsequent acceleration',a1['columns'][0]['p']>a0['columns'][0]['p'] and I[0]>I[1] and P['v'][0]<0 and P['v'][1]>0 and np.array_equal(s['air'][...,0],S['air'][...,0]),pressure_before_Pa=a0['columns'][0]['p'],pressure_after_Pa=a1['columns'][0]['p'],next_force_N=LL['force'].tolist())
# Isolate drag on nonuniform velocities, use pressure step values to verify closed heat and momentum.
s=init(4,0.,[2.,-1.,1.,-2.]);S,L=f.step(s,.25,drag=1e6)
P=f.totals(L['postpressure']);B=f.totals(S);Q=float(L['drag_heat'].sum())
chk('drag kinetic loss equals deposited heat and positive theta response',Q>0 and abs(P['K']-B['K']-Q)/Q<1e-10 and abs(B['air']-P['air']-Q)/Q<1e-8 and np.all(S['air'][...,1]>=L['postpressure']['air'][...,1]) and np.all(L['drag_heat']>=0),drag_J=Q,kinetic_loss_J=P['K']-B['K'],thermal_increase_J=B['air']-P['air'])
# Periodic alternating-mode frequency derived from stiffness derivative.
s=init(4,.2);a=s['air'][0];W=1000.;eps=.1
stiff=-(f.I_at(a,W+eps,s['H'])-f.I_at(a,W-eps,s['H']))/(2*eps)
omega=2*np.sqrt(stiff/s['wall_mass'][0]);period=2*np.pi/omega
dt=period/64;trace=[[0.,s['d'][0],s['v'][0]]];A0=f.totals(s);maxenergy=0.
for i in range(144):
    s,L=f.pressure_step(s,dt)
    trace.append([(i+1)*dt,s['d'][0],s['v'][0]])
    A=f.totals(s);maxenergy=max(maxenergy,abs(A['total']-A0['total'])/A0['total'])
trace=np.array(trace);cross=[]
for i in range(1,len(trace)):
    if trace[i,1]*trace[i-1,1]<0:
        x0,x1=trace[i-1],trace[i]
        cross.append(x0[0]+(x1[0]-x0[0])*(-x0[1])/(x1[1]-x0[1]))
measured=2*np.mean(np.diff(cross));freqerr=abs(measured-period)/period
arrays['alternating_mode']=trace
chk('four-wall acoustic-like linear eigenperiod not atmospheric speed',freqerr<.02 and maxenergy<1e-11,linear_period_s=period,measured_period_s=float(measured),relative=freqerr,energy=maxenergy,stiffness_N_m=stiff,step_s=dt,crossings=len(cross))
# Time refinement pressure-only same physical time, compare position and velocity.
ends=[]
for dt in [1.,.5,.25,.125]:
 s=init(4,1.,[.5,-.2,.1,-.4])
 for _ in range(round(8/dt)):s,L=f.pressure_step(s,dt)
 ends.append(np.r_[s['d'],s['v']])
errs=[float(np.linalg.norm(ends[i]-ends[i+1])) for i in range(3)]
orders=np.log2(np.array(errs[:-1])/errs[1:])
chk('implicit midpoint common endpoint second-order refinement',np.min(orders)>1.8 and np.all(np.diff(errs)<0),adjacent_errors=errs,orders=orders.tolist())
arrays['time_refinement_endpoints']=np.array(ends)
# Adiabatic parcel invariants and time reversal of the same implicit midpoint step.
s0=init(4,1.,[.5,-.2,.1,-.4]);s=f._copy(s0)
for _ in range(24):s,L=f.pressure_step(s,.25)
s['v']*=-1
for _ in range(24):s,L=f.pressure_step(s,.25)
err=max(float(np.max(abs(s['d']-s0['d']))),float(np.max(abs(s['v']+s0['v']))))
chk('adiabatic parcel mass/composition/theta exact and forward/backward reversible',np.array_equal(s['air'],s0['air']) and err<1e-9,error_m_or_m_s=err)

def reject(name,s,fn):
 before=snapshot(s);air=s['air'].copy();ok=False
 try:fn()
 except ValueError:ok=True
 chk(name,ok and np.array_equal(before,snapshot(s)) and np.array_equal(air,s['air']))
s=init(4,0.,[0.,-2000.,0.,0.]);reject('width limit rejects over-compression',s,lambda:f.pressure_step(s,1.))
s=init();reject('negative drag rejects',s,lambda:f.step(s,.2,drag=-1.))
reject('nonfinite force rejects',s,lambda:f.step(s,.2,external_force=np.nan))
reject('nonpositive dt rejects',s,lambda:f.step(s,0.))
reject('negative external heat infeasible rejects',s,lambda:f.step(s,.2,external_heat=-1e15))
s=init(4,.001);before=snapshot(s);ok=False
try:f.pressure_step(s,5.)
except ValueError as e:ok=str(e)=='implicit pressure step non-convergent'
chk('nonconverged implicit step rejected without mutation',ok and np.array_equal(snapshot(s),before))

# exact periodic translation of indexed input -> translated output.
s=init(4,1.,[.3,-.1,.2,-.4]);S,L=f.step(s,.2,drag=[2e5,1e5,3e5,4e5])
r=f._copy(s)
for key in ['air','base','v','wall_mass','d']:r[key]=np.roll(r[key],1,axis=0)
R,Lr=f.step(r,.2,drag=np.roll([2e5,1e5,3e5,4e5],1))
err=max(rel(R['d'],np.roll(S['d'],1)),rel(R['v'],np.roll(S['v'],1)),rel(R['air'],np.roll(S['air'],1,axis=0)))
chk('periodic index shift (seam)',err<1e-11,error=err)
# Frozen compact arrays, same environment deterministic file.
path=OUT/'traces.npz'
with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for key in sorted(arrays):
    b=io.BytesIO();np.save(b,arrays[key],allow_pickle=False);zi=zipfile.ZipInfo(key+'.npy',(1980,1,1,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b.getvalue())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
report=dict(checks=checks,passed=sum(c['passed'] for c in checks),total=len(checks),trace_sha256=sha(path),source_sha256=sha(OUT/'feedback.py'),dependency_sha256=sha(OUT/'thermo119.py'),contract_sha256=sha(OUT/'contract.md'),numpy=np.__version__,scipy=__import__('scipy').__version__)
(OUT/'review.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
if not all(c['passed'] for c in checks):raise SystemExit(1)
