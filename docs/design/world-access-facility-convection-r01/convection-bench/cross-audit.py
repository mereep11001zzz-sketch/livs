"""Independent reread of W124 HLLC growth archive, no import of gas solver."""
from pathlib import Path
import hashlib,json,numpy as np
P=Path(__file__).resolve().parent
gas=P.parent/'w124-air-growth'; old=P.parent/'w123-air-column'
review=json.loads((gas/'review.json').read_text()); B=json.loads((P/'review.json').read_text())
data=np.load(gas/'traces.npz'); sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(gas/'traces.npz')==review['trace_sha256']
assert all(sha(gas/k)==v for k,v in review['source_sha256'].items())
assert sha(gas/'w123_air.py')==sha(old/'air.py')
G=9.81;R=287.05;CP=1004.;gamma=CP/(CP-R)
records=[]
for row in review['trials']:
    key=row['key']; t=data[key+'_series']; assert np.isfinite(t).all()
    if key+'_end' not in data.files:continue
    nz,nx=row['nz'],row['nx']; dz=2400/nz; dx=4800/nx; z=(np.arange(nz)+.5)*dz
    names=['initial','end']; states=[data[key+'_'+q] for q in names]
    def metrics(U):
        rho,mx,mz,E,Q=np.moveaxis(U,-1,0);u=mx/rho;w=mz/rho;K=.5*rho*(u*u+w*w);PE=rho*G*z[:,None];IE=E-PE-K;p=(gamma-1)*IE
        assert min(rho.min(),p.min())>0 and np.min(Q)>=0 and np.max(Q-rho)<=1e-10
        sums=np.array([np.sum(q)*dx*dz for q in [rho,Q,E,K,PE,IE,mx,mz]])
        return sums,u,w,p
    a,ui,wi,pi=metrics(states[0]); b,uf,wf,pf=metrics(states[1])
    # actual conserved fields, not the saved diagnostic table
    err=float(np.max(abs((b[:3]-a[:3])/a[:3])))
    rms=float(np.sqrt(np.mean(wf**2)));proj=float(np.sum(wf*wi)/np.sum(wi*wi))
    assert abs(rms-row['rms_w_end'])<1e-13 and abs(proj-row['mode_end'])<1e-13
    assert abs(rms-t[-1,1])<1e-13 and abs(proj-t[-1,2])<1e-13
    assert err<1e-11
    bench=B['summary'][row['label']]
    # approximate Boussinesq comparison with different equations, not an acceptance tolerance
    tau=row['duration']; rate=bench['frequency_or_growth_s1']; N2=bench['N2_s2']
    analytic=(np.cos(rate*tau) if N2>0 else np.cosh(rate*tau) if N2<0 else 1)
    d=b-a; exchange=abs(d[3]+d[4]+d[5])/max(abs(d[3])+abs(d[4])+abs(d[5]),1)
    records.append(dict(key=key,numerical_rms_w=rms,numerical_projected_amp=proj,Boussinesq_local_analytic_projected_amp_at_same_t=float(analytic),mode_difference=float(proj-analytic),mass_tracer_energy_relative_max=err,KE_delta_J=float(d[3]),G_delta_J=float(d[4]),U_delta_J=float(d[5]),energy_exchange_relative_residual=float(exchange)))
assert len(records)==6
payload=dict(scope='Independent reread of 6 archived compressible gas states using NumPy only, not imported gas solver; Boussinesq curves are a different equation and diagnostic approximation',gas_trace_sha=sha(gas/'traces.npz'),gas_review_sha=sha(gas/'review.json'),Boussinesq_review_sha=sha(P/'review.json'),W123_source_exact_match=True,rows=records,max_relative_closed_mass_tracer_energy=max(q['mass_tracer_energy_relative_max'] for q in records))
(P/'cross-audit.json').write_text(json.dumps(payload,indent=2)+'\n');print(json.dumps(payload,indent=1))
