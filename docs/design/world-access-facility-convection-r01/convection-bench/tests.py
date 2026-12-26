import solve as s
import numpy as np,json,hashlib
from pathlib import Path
out=Path(__file__).parent
checks=[]; traces={}; summary={}
def check(name,passed,**values):
    checks.append(dict(name=name,passed=bool(passed),**values))
def norm(a):return float(np.linalg.norm(a))
for name in s.LAPSES:
    t,a,y0,y,g=s.run(name,until=360,dt=1)
    N2=s.buoyancy_frequency(s.LAPSES[name]);f=s.analytics(t,N2)
    idx54=np.argmin(abs(t-54))
    err=float(np.max(abs(a[:,0]-f)))
    Eerr=float(np.max(abs(a[:,5]-a[0,5]))/a[0,5])
    summary[name]=dict(lapse_K_km=s.LAPSES[name]*1000,N2_s2=N2,frequency_or_growth_s1=np.sqrt(abs(N2)/2),RMS_w_0=float(a[0,1]),RMS_w_54=float(a[idx54,1]),RMS_w_54_exact=float(abs(f[idx54])*a[0,1]),signed_w_amp_360_ratio=float(a[-1,0]),signed_w_amp_360_exact=float(f[-1]),max_modal_error=err,energy_relative_drift=Eerr,divergence_max_s1=float(a[:,6].max()),parity_max=float(a[:,7].max()),KE_0=float(a[0,3]),KE_360=float(a[-1,3]),signed_APE_360=float(a[-1,4]),total_360=float(a[-1,5]),RMS_b_54=float(a[idx54,2]))
    check(name+' same wavelength, matched fields, analytical trajectory',err<1e-7 and Eerr<1e-8 and a[:,6].max()<1e-12 and a[:,7].max()<1e-10,**summary[name])
    check(name+' sign and mechanism', (a[idx54,0]<1 and a[idx54,4]>0 if name=='stable' else a[idx54,0]>1 and a[idx54,4]<0 if name=='unstable' else np.all(a[:,0]==1) and not np.any(a[:,2])),ratio54=float(a[idx54,0]),signed_APE_54=float(a[idx54,4]))
    # same governing ODE in physical-space fields; save exact input and final states
    traces['time_'+name]=t;traces['series_'+name]=a;traces['analytic_'+name]=f;traces['start_'+name]=y0;traces['end_'+name]=y
# Spatial convergence: ratio differs from equal k/m W123 trial, nonzero discrete dispersion.
spatial=[]
for nz in [12,24,48,96]:
    t,a,y0,y,g=s.run('stable',nz=nz,nx=nz*2,mx=2,mz=1,until=180,dt=.5)
    exact=s.analytics(t,s.buoyancy_frequency(s.LAPSES['stable']),2,1)
    err=float(np.max(abs(a[:,0]-exact)))
    spatial.append(dict(nz=nz,nx=nz*2,modal_max_error=err))
orders=np.log2([spatial[i]['modal_max_error']/spatial[i+1]['modal_max_error'] for i in range(3)])
check('second order centered spatial convergence, unequal horizontal/vertical wavelengths',min(orders)>1.95,rows=spatial,orders=orders.tolist())
temporal=[]
# spectral symbol removes central spatial error so RK4 temporal refinement isolated.
for dt in [20.,10.,5.,2.5]:
    t,a,y0,y,g=s.run('unstable',mx=2,mz=1,until=360,dt=dt,symbol='spectral')
    exact=s.analytics(t,s.buoyancy_frequency(s.LAPSES['unstable']),2,1)
    err=float(np.max(abs(a[:,0]-exact)))
    temporal.append(dict(dt=dt,modal_max_error=err))
orders_t=np.log2([temporal[i]['modal_max_error']/temporal[i+1]['modal_max_error'] for i in range(3)])
check('fourth order RK4 time convergence, spectral projection',min(orders_t)>3.75,rows=temporal,orders=orders_t.tolist())
# Rest tests and independent parity, physically exact neutrality b=0
g=s.make_grid(); rest=np.zeros((3,2*g['nz'],g['nx']))
check('unforced rest exact every stratification',all(np.array_equal(s.rk4(rest,1,s.buoyancy_frequency(L),g),rest) for L in s.LAPSES.values()))
# sign reversal of buoyancy drives opposite accelerations, projected magnitude k²/(k²+m²)
Y=s.initial(g,initial_b=.01,amplitude=0.);b=Y[2]
du,dw,db=s.rhs(Y,0.,g)
fac=float(np.sum(dw*b)/np.sum(b*b));du2,dw2,db2=s.rhs(-Y,0.,g)
check('force reversal and pressure projection magnitude',abs(fac-.5)<1e-12 and np.max(abs(dw+dw2))<1e-12 and max(abs(s.divergence(np.stack([du,dw,b]),g)).ravel())<1e-12,projection_factor=fac)
# amplitude scaling confirms linear-regime model; no imposed growth or heating.
t,a,y0,y,g=s.run('unstable',until=54,amplitude=.06)
ratio=float(a[-1,0])
check('small initial perturbation gives same normalized growth',abs(ratio-summary['unstable']['RMS_w_54']/summary['unstable']['RMS_w_0'])<1e-9,ratio54=ratio)
# explicit zero-buoyancy comparator keeps velocity constant, distinguishing the coupling.
Y0=s.initial(g);Q=Y0.copy()
for _ in range(100):Q=s.rk4(Q,.54,0.,g)
check('neutral no-buoyancy comparator keeps actual velocity unchanged',np.array_equal(Y0,Q))
# Preserve energy identity dKE/dt = <w b>, dAPE/dt = -<w b>, closed walls, using final physical fields.
for name in ('stable','unstable'):
    y=traces['end_'+name];N2=s.buoyancy_frequency(s.LAPSES[name]);g=s.make_grid();dy=s.rhs(y,N2,g);h=slice(0,g['nz']);u,w,b=y[:,h];du,dw,db=dy[:,h]
    transfer=float(np.mean(w*b));kin=float(np.mean(u*du+w*dw));pot=float(np.mean(b*db)/N2)
    check(name+' independent field energy transfer identity',abs(kin-transfer)<1e-10 and abs(pot+transfer)<1e-10 and abs(kin+pot)<1e-10,buoyancy_work_W_kg=transfer,KE_derivative_W_kg=kin,signed_APE_derivative_W_kg=pot)
np.savez_compressed(out/'traces.npz',**traces)
payload=dict(status='linear dry local Boussinesq benchmark only; not compressible or global atmosphere',passed=sum(x['passed'] for x in checks),total=len(checks),checks=checks,summary=summary,spatial=spatial,temporal=temporal,trace_sha256=hashlib.sha256((out/'traces.npz').read_bytes()).hexdigest(),source_sha256=hashlib.sha256((out/'solve.py').read_bytes()).hexdigest(),numpy=np.__version__)
(out/'review.json').write_text(json.dumps(payload,indent=2)+'\n')
print(json.dumps(payload,indent=2))
assert payload['passed']==payload['total']
