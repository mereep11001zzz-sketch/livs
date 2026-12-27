import numpy as np,csv,json,hashlib
from pathlib import Path
P=Path('w137-hydro');x=np.load(P/'regional-snow-arrays.npz');z=np.fromfile('w121-recovered/terrain-base/Hstrict-z.bin','<i2').reshape(1500,3000);land=np.fromfile('w121-recovered/terrain-base/Hstrict-land.bin','u1').reshape(1500,3000).astype(bool);old=np.load('w136-hydro/regional-bucket-arrays.npz')
r=list(csv.DictReader(open(P/'country-seasonal-snowcoupling.csv')))
names=['W136_baseline','fixed_actual_melt_16cycle','T_original_melt_potential','T_phase_and_melt_14d','T_phase_and_melt_91_25d']
out=[];control=np.where(x['indices']==47172)[0][0]
for name in names:
 s=x[name+'_soil_annual_drift_mm'];n=x[name+'_snow_annual_drift_mm'];g=x[name+'_ground_annual_drift_mm'];u=s+n+g;i=np.argmax(np.abs(u));cell=int(x['indices'][i]);y,c=divmod(cell,600)
 h=z[y*5:y*5+5,c*5:c*5+5];l=land[y*5:y*5+5,c*5:c*5+5]
 out.append(dict(scenario=name,original_failure_snow_drift_mm=float(n[control]),original_failure_total_drift_mm=float(u[control]),max_cell=cell,lon_deg=(c+.5)*.6-180,lat_deg=float(np.degrees(np.arcsin(1-2*(y+.5)/300))),height_m=float(h[l].mean()),max_total_drift_mm=float(u[i]),max_location_snow_drift_mm=float(n[i]),max_location_soil_drift_mm=float(s[i]),max_location_ground_drift_mm=float(g[i]),cells_gt_1mm=int(np.count_nonzero(np.abs(u)>1)),cells_gt_10mm=int(np.count_nonzero(np.abs(u)>10)),cells_gt_50mm=int(np.count_nonzero(np.abs(u)>50)),original_cell_melt_mm=float(x[name+'_regional_melt_mm'][control].sum()),original_cell_snowfall_mm=float(x[name+'_regional_snowfall_mm'][control].sum())))
with (P/'snow-drift-audit.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
# Country adjacency / downstream influence, distinguish generating change vs routing change.
prior={(q['country_id'],q['season']):q for q in r if q['scenario']=='W136_baseline'}
w136={(q['country_id'],q['season']):q for q in csv.DictReader(open('w136-hydro/country-seasonal-calibration.csv')) if q['scenario']=='P_ET_bucket_joint'}
assert len(prior)==len(w136)==708
for key,q in prior.items():
 for column in ['land_P_m3','land_E_m3','generated_m3','net_storage_m3','imports_gross_m3','exports_gross_m3']:
  assert abs(float(q[column])-float(w136[key][column]))<.01,(key,column)
delta=[]
for q in r:
 if q['scenario']=='W136_baseline':continue
 b=prior[(q['country_id'],q['season'])]
 delta.append(dict(country_id=q['country_id'],scenario=q['scenario'],season=q['season'],generated_delta_m3=float(q['generated_m3'])-float(b['generated_m3']),imports_delta_m3=float(q['imports_gross_m3'])-float(b['imports_gross_m3']),exports_delta_m3=float(q['exports_gross_m3'])-float(b['exports_gross_m3']),P_delta_m3=float(q['land_P_m3'])-float(b['land_P_m3']),E_delta_m3=float(q['land_E_m3'])-float(b['land_E_m3'])))
assert max(abs(q['P_delta_m3']) for q in delta)<1e-3
with (P/'country-downstream-deltas.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(delta[0]));w.writeheader();w.writerows(delta)
summary={}
for name in names[1:]:
 q=[d for d in delta if d['scenario']==name];g={d['country_id'] for d in q if abs(d['generated_delta_m3'])>.01};b={d['country_id'] for d in q if abs(d['imports_delta_m3'])>.01 or abs(d['exports_delta_m3'])>.01}
 summary[name]=dict(generation_changed_countries=sorted(g),boundary_changed_countries=sorted(b),downstream_only_changed=sorted(b-g))
(P/'country-downstream-summary.json').write_text(json.dumps(summary,indent=2))
