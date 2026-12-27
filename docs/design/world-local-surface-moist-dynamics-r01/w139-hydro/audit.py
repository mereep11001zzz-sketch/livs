import numpy as np,json,csv,hashlib,sys
from pathlib import Path
P=Path('w139-hydro');DEST=Path(sys.argv[2]) if len(sys.argv)>2 else P;DEST.mkdir(exist_ok=True,parents=True)
npz=Path(sys.argv[1]) if len(sys.argv)>1 else P/'moist-enthalpy-land-arrays.npz';x=np.load(npz);d=json.loads((P/'enthalpy-validation.json').read_text());area=4*np.pi*1250**2/(300*600);N=180000
rows=[];summary={}
for name,q in d['cases'].items():
 if name+'_land_P' not in x:continue
 for r in q['seasons']:
  v=r['amounts'];sec=14*86400;rows.append(dict(scenario=name,season=r['season'],precip_km3=v['precip']*area/1e6,runoff_km3=v['runoff']*area/1e6,vapor_delta_km3=r['vapor_delta_mm_cells']*area/1e6,land_delta_km3=r['land_delta_mm_cells']*area/1e6,terminal_delta_km3=r['terminal_delta_mm_cells']*area/1e6,global_water_residual_m3=r['total_water_residual_mm_cells']*area*1000,required_radiative_relaxation_W_m2_globalmean=v['external_heat_J_m2']/N/sec,required_extra_cap_heat_W_m2_globalmean=v['cap_heat_J_m2']/N/sec,evap_boundary_energy_W_m2_globalmean=v['evap_energy_J_m2']/N/sec,precip_boundary_energy_W_m2_globalmean=v['precip_energy_J_m2']/N/sec,air_heat_residual_J_m2_cells=r['air_heat_residual_J_m2_cells'],relative_heat_residual=r['relative_heat_residual'],T_min_C=r['T_min'],T_max_C=r['T_max'],vapor_max_mm=r['vapor_max_mm']))
 summary[name]=dict(steps=q['steps_per_season'],advective_subcycles=q.get('advective_subcycles'),max_post_saturation_excess_mm=q['max_post_saturation_excess_mm'],cap_cell_steps=q['cap_cell_steps'],cap_cell_step_fraction=q['cap_cell_steps']/(4*q['steps_per_season']*N),max_pre_excess=q['max_pre_excess_location'],annual_vapor_delta_km3=sum(r['vapor_delta_mm_cells'] for r in q['seasons'])*area/1e6,annual_land_delta_km3=sum(r['land_delta_mm_cells'] for r in q['seasons'])*area/1e6,annual_precip_km3=float(x[name+'_precip'].sum()*area/1e6),max_abs_water_residual_m3=max(abs(r['total_water_residual_mm_cells']) for r in q['seasons'])*area*1000,max_relative_heat_residual=max(r['relative_heat_residual'] for r in q['seasons']),annual_cap_heat_W_m2_globalmean=sum(r['amounts']['cap_heat_J_m2'] for r in q['seasons'])/N/(56*86400),annual_relaxation_heat_W_m2_globalmean=sum(r['amounts']['external_heat_J_m2'] for r in q['seasons'])/N/(56*86400))
with (DEST/'global-enthalpy-water-budget.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
refine={}
if 'enthalpy_balanced_64' in summary:
 for k in ['precip','land_P','land_E','runoff','net_storage','temperature','vapor_end']:
  a=x['enthalpy_balanced_32_'+k];b=x['enthalpy_balanced_64_'+k];refine[k]=dict(RMS=float(np.sqrt(np.mean((a-b)**2))),max_abs=float(np.max(np.abs(a-b))),global_sum_coarse=float(a.sum()),global_sum_fine=float(b.sum()),unit='Celsius' if k=='temperature' else 'mm column water')
(DEST/'audit-summary.json').write_text(json.dumps(dict(cases=summary,refinement=refine,full_array_sha256=hashlib.sha256(npz.read_bytes()).hexdigest(),scope='prescribed old/projection wind, finite column, imposed external heat, one simulated year; not a full atmosphere model'),indent=2))
print(summary,refine)
