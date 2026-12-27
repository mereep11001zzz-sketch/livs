import csv,json,numpy as np,hashlib
from pathlib import Path
P=Path('w138-hydro');d=json.loads((P/'transport-validation.json').read_text());x=np.load(P/'moist-transport-land-arrays.npz');cellarea=4*np.pi*1250**2/(300*600)
rr=[]
for name,logs in [('legacy_replay',d['legacy_replay'])]+list(d['cases'].items()):
 last=max(z['year'] for z in logs)
 for q in logs:
  if q['year']!=last:continue
  v=q['amounts'];rr.append(dict(scenario=name,season=q['season'],**{k+'_km3':z*cellarea/1e6 for k,z in v.items()},vapor_delta_km3=q['vapor_delta_mm_cell_sum']*cellarea/1e6,land_delta_km3=q['land_delta_mm_cell_sum']*cellarea/1e6,terminal_reservoir_delta_km3=q['terminal_reservoir_delta_mm_cell_sum']*cellarea/1e6,whole_residual_m3=q['total_water_residual_mm_cell_sum']*cellarea*1000,thermal_required_J=q['required_thermal_exchange_J_m2_cell_sum']*cellarea*1e6,latent_residual_J_m2_cell_sum=q['latent_energy_residual_J_m2_cell_sum']))
with (P/'global-moisture-budget.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(rr[0]));w.writeheader();w.writerows(rr)
refinement={}
if 'saturation_transport_joint_land_refined' in d['cases']:
 for k in ['precip','land_P','land_E','runoff','net_storage']:
  a=x['saturation_transport_joint_land_'+k];b=x['saturation_transport_joint_land_refined_'+k];refinement[k]=dict(RMS_mm_column=float(np.sqrt(np.mean((a-b)**2))),max_abs_mm_column=float(np.max(np.abs(a-b))),global_sum_km3_coarse=float(a.sum()*cellarea/1e6),global_sum_km3_refined=float(b.sum()*cellarea/1e6))
summary={name:dict(vapor_annual_delta_km3=sum(q['vapor_delta_km3'] for q in rr if q['scenario']==name),land_annual_delta_km3=sum(q['land_delta_km3'] for q in rr if q['scenario']==name),global_precip_km3=sum(q['precip_km3'] for q in rr if q['scenario']==name),global_runoff_km3=sum(q['runoff_km3'] for q in rr if q['scenario']==name),max_abs_water_residual_m3=max(abs(q['whole_residual_m3']) for q in rr if q['scenario']==name),max_abs_latent_resid_J_m2_cell_sum=max(abs(q['latent_residual_J_m2_cell_sum']) for q in rr if q['scenario']==name)) for name in sorted({q['scenario'] for q in rr})}
(P/'audit-summary.json').write_text(json.dumps(dict(summary=summary,refinement=refinement,refinement_scope='two step sizes only, not convergence proof; one model year; fixed old T/wind',related_W137_required_annual_vapor_change_km3=35.683455479206906,actual_global_Euler_coupling=False),indent=2))
print(summary,refinement)
