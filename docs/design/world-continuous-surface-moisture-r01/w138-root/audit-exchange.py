from pathlib import Path
import subprocess,sys,io,hashlib,json,csv
import numpy as np
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0,str(Path('w129-air').resolve()));import moist125 as m
P=Path('w138-root'); exe='/tmp/livs-w138-moist-exchange'
subprocess.run(['g++','-std=c++17','-O2',str(P/'moist-exchange.cpp'),'-o',exe],check=True)
# Independently validate scalar C++ EOS through original W129 exact implementation.
rng=np.random.default_rng(138)
N=144;d=rng.uniform(.7,1.3,N);T=rng.uniform(245,310,N);w=rng.uniform(.0002,.033,N)
v=np.minimum(w,m.rsat(T)); c=w-v;l=np.where(T>=m.T0,c,0);i=c-l;U=m.internal(T,d,v,l,i)
# Explicit freezing plateau cases with both phases.
d=np.r_[d,np.ones(12)]; w=np.r_[w,np.full(12,.02)]; v=np.minimum(.02,float(m.rsat(m.T0))); l=np.linspace(0,.02-v,12); i=.02-v-l; U=np.r_[U,m.internal(m.T0,1,v,l,i)]
a=np.column_stack((d,w,U));f=io.StringIO();np.savetxt(f,a,fmt='%.17g')
raw=subprocess.check_output([exe,'eos'],input=f.getvalue(),text=True);out=np.loadtxt(io.StringIO(raw),delimiter=',')
ref=m.equilibrium(d,w,U);old=np.column_stack([ref[k] for k in ['T','v','l','i','p','RH','U']]);err=np.max(abs(out-old),axis=0);assert np.allclose(out,old,rtol=1e-9,atol=1e-8)
# Negative EOS rejects nonpositive dry mass; subprocess diagnostic only.
bad=subprocess.run([exe,'eos'],input='0 0 0\n',text=True,capture_output=True,cwd='/tmp');assert bad.returncode!=0
subprocess.run([exe],check=True)
rows=list(csv.DictReader((P/'box-summary.csv').open()))
for r in rows:
 assert float(r['max_local_water_error_mm'])<1e-8 and float(r['max_local_energy_error_J_m2'])<1e-4
fig,ax=plt.subplots(1,2,figsize=(11,4.8),layout='constrained')
for sy,lab,c in [('0','ordered split','#517db5'),('1','symmetric split','#b8563d')]:
 r=[x for x in rows if x['symmetric']==sy];dt=np.array([float(x['dt_h']) for x in r]);pr=np.array([float(x['highland_P_mm']) for x in r]); ax[0].plot(dt,pr,marker='o',label=lab,color=c);ax[1].plot(dt[:-1],abs(pr[:-1]-pr[1:])/pr[1:]*100,marker='o',label=lab,color=c)
for a in ax:a.set_xscale('log',base=2);a.set_xlabel('Time step (physical h)');a.grid(alpha=.2);a.legend()
ax[0].set_ylabel('Highland cumulative P (mm)');ax[1].set_ylabel('Change vs next finer step (%)');fig.suptitle('WORLD138 | Conservative moisture & heat transfer; idealized three boxes')
fig.savefig(P/'WORLD138-splitting-convergence.png',dpi=150)
r=dict(scope='W129 moist EOS scalar C++ matched to prior, prescribed cyclic transport and thermal reference; symmetric operation comparison, not weather solver',eos_checks=len(out),eos_max_abs_errors=dict(zip(['T','v','l','i','p','RH','U'],err.tolist())),invalid_eos_rejected=True,source_sha256=hashlib.sha256(Path('w129-air/moist125.py').read_bytes()).hexdigest(),cases=len(rows),checks={'all_case_local_and_global_ledger':True,'all_EOS_match':True,'negative_reject':True},results=rows)
(P/'box-results.json').write_text(json.dumps(r,indent=2))
print(json.dumps(r,indent=2))
