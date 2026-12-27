import csv,json
from pathlib import Path
P=Path('w137-hydro');d=json.loads((P/'validation.json').read_text());rows=[];globalrows=[]
for sc,q in d['scenarios'].items():
 av=q['regional_atmospheric_interface_m3_fractions_0_25_60']
 for i,frac in enumerate([0,.25,.60]):
  for s in range(4):
   v={k:vals[i][s] for k,vals in av.items()}
   res=v['evap_input']+v['external_in']-v['export']-v['precip']-v['atmos_storage_delta']
   assert abs(res)<.1
   rows.append(dict(scenario=sc,recycle_fraction=frac,season=s,**{k+'_m3':n for k,n in v.items()},residual_m3=res))
 for s in range(4):
  a=q['old_atmosphere_global_vapor_delta_m3'][s];b=q['new_required_global_vapor_delta_m3'][s]
  globalrows.append(dict(scenario=sc,season=s,old_actual_model_vapor_delta_m3=a,required_vapor_delta_if_ocean_and_other_land_fixed_m3=b,change_m3=b-a,actual_new_atmosphere_solution=None))
for file,rr in [('regional-vapor-boundary.csv',rows),('global-vapor-required-delta.csv',globalrows)]:
 with (P/file).open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(rr[0]));w.writeheader();w.writerows(rr)
