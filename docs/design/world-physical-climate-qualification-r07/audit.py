"""Independent readback of previously calculated outputs. No production authorization."""
import json, numpy as np
from pathlib import Path
p=Path(__file__).parent
def load(f):return json.loads((p/f).read_text())
D=load('dynamics-results.json');S=load('sphere-results.json');R=load('radiation-results.json');V=load('vertical-results.json')
def get(r,**kw):
 return [x for x in r if all(x.get(k)==v for k,v in kw.items())]
checks={}
def c(k,v):checks[k]=bool(v)
c('dry_ring126_rows',len(D)==126)
c('sphere24_rows',len(S)==24)
c('vertical12_rows',len(V)==12)
c('all_dry_ring_finite',all(all(np.isfinite(v) for v in d.values() if type(v) in (int,float)) for d in D))
c('dry_ring_shared_conservation',max(abs(x[k]) for x in D for k in ('mass_mean_rel','momentum_mean_normalized','energy_mean_rel'))<1e-12)
c('uniform_rest_exact',max(x['max_speed_m_s'] for x in D if x['case']=='rest')==0)
c('r06_contact_non_equilibrium_detected',all(x['pressure_max_ppm']>1 and x['max_speed_m_s']>0 for x in D if x['case']=='contact' and x['method']=='r06'))
c('HLLC_contact_exact',all(x['pressure_max_ppm']<1e-6 and x['mass_relative_shape_l2']<1e-12 for x in D if x['case']=='contact' and x['method']!='r06'))
c('pressure_bump_responds',all(x['max_speed_m_s']>0 for x in D if x['case']=='bump'))
for radius in [1250000.,6371220.]:
 for n in [20,40,80,160]:
  a=get(D,radius_m=radius,n=n,case='wave')
  # first run per method, not separately halved time step
  vals={name:next(x['wave_pressure_l2'] for x in a if x['method']==name) for name in ('r06','hllc','muscl')}
  c(f'MUSCL_wave_error_lower_{radius}_{n}',vals['muscl']<vals['r06'] and vals['muscl']<vals['hllc'])
c('sphere_mass_conservation',max(abs(x['mass_rel']) for x in S)<1e-12)
c('sphere_rest_and_bump',max(x['v_max_m_s'] for x in S if x['case']=='rest')<1e-10 and min(x['v_max_m_s'] for x in S if x['case']=='bump')>0)
for n in [32,64,128,256]:
 a=get(S,n=n,case='steady')
 c(f'sphere_4th_smaller_error_{n}',next(x['height_max_abs_m'] for x in a if x['order']==4)<next(x['height_max_abs_m'] for x in a if x['order']==2))
c('radiation_r06_parity',max(R['r06_exact_parity_max_Wm2'].values())<1e-9)
c('radiation_18x100_x8',R['sites']==100 and R['experiments']==18 and len(R['comparisons'])==8 and all(len(v)==18 for v in R['comparisons'].values()))
c('radiation_external_baseline_close_to_lbl',max(abs(x) for x in R['lbl_global_mean']['comparisons']['RTE-RRTMGP-reference']['PD_error'])<1)
c('radiation_baseline_large_bias_detected',abs(R['lbl_global_mean']['comparisons']['band-3-original']['PD_error'][0])>50)
c('vertical_neutral_and_unstable_mismatch_detected',any(x['relative_exponent']==1 and max(x['r06_exchange_mass_kg_m2'])>0 for x in V) and all(x['r06_exchange_mass_kg_m2'][1]==0 for x in V if x['relative_exponent']==1.2))
c('vertical_ledger',max(abs(x['r06_total_sensible_error_J_m2']) for x in V)<1.e-5)
f=np.load(p/'radiation-full-predictions.npz');q=np.load(p/'radiation-site-predictions.npz')
c('raw_prediction_arrays_complete',len(f.files)==8 and len(q.files)==8 and all(f[k].shape==(18,100,4 if '-3-' in k else 61,2) and q[k].shape==(18,100,5) for k in f.files))
c('raw_endpoints_match',all(np.array_equal(f[k][:,:,0,1],q[k][:,:,0]) and np.array_equal(f[k][:,:,-1,0],q[k][:,:,1]) for k in f.files))
out={'scope':'readback/invariants; thresholds are diagnostics not frozen future production gates','checks':checks,'passed':sum(checks.values()),'failed':[k for k,v in checks.items() if not v]}
(p/'audit-results.json').write_text(json.dumps(out,indent=2)+'\n');print(out)
if out['failed']:raise SystemExit(1)
