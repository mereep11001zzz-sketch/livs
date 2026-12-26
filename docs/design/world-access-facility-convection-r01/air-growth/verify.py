import json,hashlib
from pathlib import Path
import numpy as np
import air124 as a
P=Path(__file__).resolve().parent
d=json.loads((P/'review.json').read_text());z=np.load(P/'traces.npz')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(P/'traces.npz')==d['trace_sha256']
assert all(sha(P/k)==v for k,v in d['source_sha256'].items())
err=0.;closure=0.;check=0;domain_checks=[]
for r in d['trials']:
    k=r['key'];s=z[k+'_series'];assert np.isfinite(s).all() and s.shape[0]>=2
    assert s[0,0]==0 and abs(s[-1,0]-r['duration'])<1e-10
    assert abs(s[0,1]-r['rms_w_start'])<1e-14 and abs(s[-1,1]-r['rms_w_end'])<1e-14 and abs(s[-1,2]-r['mode_end'])<1e-14
    # Whole-trajectory conservation of energy, not just final sum.
    closure=max(closure,float(np.max(abs(s[:,8]-s[0,8]))/abs(s[0,8])))
    if k+'_end' not in z.files:continue
    lap={'stable':.0065,'neutral':a.G/a.CP,'unstable':.013}[r['label']]
    R=a.refs(r['nz'],r['nx'],dx=4800/r['nx'],dz=2400/r['nz'],lapse=lap);init=z[k+'_initial'];end=z[k+'_end'];x=a.initial_wave(R)
    assert np.array_equal(init,x)
    t0=a.totals(init,R);t1=a.totals(end,R);p0=a.primitive(init,R['zc'][:,None]);p1=a.primitive(end,R['zc'][:,None])
    actual=np.sqrt(np.mean(p1[2]**2));projection=float(np.sum(p1[2]*p0[2])/np.sum(p0[2]**2))
    err=max(err,abs(actual-r['rms_w_end']),abs(projection-r['mode_end']))
    domain_checks.append(dict(key=k,positive_rho_p=bool(p1[0].min()>0 and p1[3].min()>0),tag_bounds=[float(p1[4].min()),float(p1[4].max())],mass_rel=abs(t1['mass']-t0['mass'])/t0['mass'],tracer_rel=abs(t1['tracer']-t0['tracer'])/t0['tracer'],energy_rel=abs(t1['E']-t0['E'])/t0['E'],component_closure=abs((t1['internal']+t1['gravity']+t1['kinetic'])-t1['E'])/t1['E']))
    check+=1
assert err<1e-13 and closure<1e-12 and check==6
v=dict(source_hash_identical=True,trace_hash_identical=True,series_verified=len(d['trials']),saved_state_pairs_verified=check,max_series_E_rel=closure,max_reconstructed_metrics_error=err,domains=domain_checks)
(P/'independent-audit.json').write_text(json.dumps(v,indent=2)+'\n')
print(json.dumps(v,indent=2))
