import json,csv,numpy as np,hashlib
from pathlib import Path
P=Path('w141-hydro');q=json.load(open(P/'coupled-results.json'));r=list(csv.DictReader(open(P/'coupled-seasonal.csv')));clock=json.load(open(P/'clock-validation.json'))
checks=[];refine={}
for k,v in q['cases'].items():
 z=np.asarray(v['final_totals']);a=np.asarray(v['initial_totals']);s=[x for x in r if x['name']==k]
 if v['complete']:
  external=24*sum(float(x['SW_J_m2_mean'])-float(x['OLR_J_m2_mean']) for x in s)
  err=z-a-np.array([0.,0.,external]);rel=abs(err)/np.maximum(abs(a),1.)
  assert np.max(rel)<1e-9 and len(s)==4
 else:err=np.asarray(v['final_residual']);rel=abs(err)/np.maximum(abs(a),1.)
 checks.append(dict(case=k,complete=v['complete'],failure=v['failure'],independent_dry_relative=float(rel[0]),independent_water_relative=float(rel[1]),independent_energy_relative=float(rel[2]),numerical_gates=v['gates'],physical_acceptance=False,ledger_method='recomputed from four seasonal SW/OLR and final totals' if v['complete'] else 'reported last committed residual; partial season flux not independently re-summed'))
for label in [56,365]:
 a=q['cases'].get(f'{label}d_MUSCL_3600');b=q['cases'].get(f'{label}d_MUSCL_1800')
 if a and b and a['complete'] and b['complete']:
  e=abs(a['total_E_mm']-b['total_E_mm'])/max(.01,abs(b['total_E_mm']));p=abs(a['total_P_mm']-b['total_P_mm'])/max(.01,abs(b['total_P_mm']))
  T=np.r_[np.array(a['final_surface_temperature_C'])-b['final_surface_temperature_C'],np.array(a['final_lower_T_C'])-b['final_lower_T_C'],np.array(a['final_upper_T_C'])-b['final_upper_T_C']];rms=float(np.sqrt(np.mean(T*T)))
  refine[str(label)]=dict(annual_E_relative=e,annual_P_relative=p,final_all_columns_T_RMS_C=rms,gate_pass=bool(e<.05 and p<.05 and rms<1.))
 else:refine[str(label)]=dict(gate_pass=None,reason='one or both cases did not complete')
assert len(clock['negative_rejected'])==13 and all(x['state']['pending_integrator_steps']==0 for x in clock['results'])
(P/'audit.json').write_text(json.dumps(dict(cases=checks,refinement=refine,clock_negative_count=13,source_scope='independent summary+season ledger arithmetic; not independent new physical solver; no world climate adoption'),indent=2))
print(checks,refine)
