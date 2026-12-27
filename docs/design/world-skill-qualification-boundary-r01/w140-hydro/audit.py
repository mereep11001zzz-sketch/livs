import csv,json,numpy as np,hashlib
from pathlib import Path
P=Path('w140-hydro');c=list(csv.DictReader(open(P/'representative-columns.csv')));r=list(csv.DictReader(open(P/'column-seasonal-budget.csv')));v=json.load(open(P/'validation.json'));g=9.80665
dp=[]
for q in c:
 mass=sum(float(q[k]) for k in ['lower_dry_mass_kg_m2','upper_dry_mass_kg_m2','omitted_top_dry_mass_kg_m2']);dp.append(abs(mass*g-float(q['surface_pressure_assumed_Pa'])))
assert max(dp)<1e-9
wat=[];heat=[];bound=[]
for q in r:
 w=float(q['whole_water_delta_mm'])+float(q['runoff']);e=float(q['energy_delta_J_m2'])-float(q['SW_absorbed_J'])+float(q['OLR_J'])+float(q['runoff_enthalpy_J'])
 wat.append(abs(w));heat.append(abs(e));bound.append(max(float(q['E_actual'])-float(q[k]) for k in ['E_old_demand','E_humidity_limit','E_energy_limit']))
assert max(wat)<1e-6 and max(heat)<1. and max(bound)<1e-8
q0={(z['sample'],z['season']):z for z in r if z['scenario']=='physical14d_3h'};q1={(z['sample'],z['season']):z for z in r if z['scenario']=='physical14d_1p5h'}
assert set(q0)==set(q1) and len(q0)==27*4
keys=['E_actual','P_local_condensation','mean_surface_T_C','mean_lower_T_C','mean_upper_T_C','surface_water_end_mm','vapor_lower_end_mm','vapor_upper_end_mm']
refine={}
for k in keys:
 a=np.array([float(q0[n][k]) for n in q0]);b=np.array([float(q1[n][k]) for n in q0]);refine[k]=dict(RMS=float(np.sqrt(np.mean((a-b)**2))),max_abs=float(np.max(np.abs(a-b))),mean_coarse=float(a.mean()),mean_fine=float(b.mean()))
# annual per sample; incomplete scenarios explicitly not full annual.
annual=[]
for sc in v['scenarios']:
 for key in [q['sample'] for q in c]:
  rr=[z for z in r if z['scenario']==sc and z['sample']==key]
  if not rr:continue
  annual.append(dict(scenario=sc,sample=key,completed_seasons=len(rr),old_E_demand_mm=sum(float(z['E_old_demand']) for z in rr),energy_bounded_E_actual_mm=sum(float(z['E_actual']) for z in rr),old_P_reference_mm=sum(float(z['old_P_mm']) for z in rr),isolated_condensation_mm=sum(float(z['P_local_condensation']) for z in rr),SW_absorbed_J_m2=sum(float(z['SW_absorbed_J']) for z in rr),OLR_J_m2=sum(float(z['OLR_J']) for z in rr),surface_water_final_mm=float(rr[-1]['surface_water_end_mm']),mean_air_lower_T_C=np.mean([float(z['mean_lower_T_C']) for z in rr]),status='complete isolated test' if len(rr)==4 else 'partial; not annual'))
with (P/'column-annual-summary.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(annual[0]));w.writeheader();w.writerows(annual)
(P/'audit.json').write_text(json.dumps(dict(rows_checked=len(r),dry_column_pressure_budget_max_Pa=max(dp),water_ledger_max_mm=max(wat),energy_ledger_max_J_m2=max(heat),E_constraint_max_excess_mm=max(0,max(bound)),refinement_14d_3h_vs_1p5h=refine,old17_new5=22,additional_controls=5,actual_climate_gate=False,notes='native representative locations not calibrated regional climates, no horizontal moisture, no snow/glacier coupling, no real water capacity'),indent=2))
print(json.dumps(dict(rows=len(r),refinement=refine),indent=2))
