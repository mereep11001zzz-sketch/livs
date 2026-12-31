"""Stress original W142 with a fixed 56-day solar year, continuous state, not a climate model approval."""
import importlib.util, pathlib, numpy as np, csv, json, hashlib
P=pathlib.Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("ice", "w142-climate/coupled-ice.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
old=json.load(open('w142-climate/final-run/coupled-results.json'))['cases']
if isinstance(old,list): old={x['name']:x for x in old}
rows=[]; result={}
for dt in [3600,1800]:
 s=m.initialise();base=m.totals(s);prev=None;maxres=np.zeros(3);sat=0;failure=None; prev_e=prev_p=prev_ro=prev_ice=prev_sw=prev_olr=0.
 for i in range(8*56*86400//dt):
  saved={k:v.copy() if isinstance(v,np.ndarray) else v for k,v in s.items()}
  try: q=m.step(s,dt,56*m.DAY,5,-3)
  except (RuntimeError,AssertionError) as e:
   s=saved;failure={'day':s['time']/m.DAY,'reason':str(e)};break
  z=m.totals(s);res=z-base-np.array([0.,0.,s['SW']-s['OLR']]);maxres=np.maximum(maxres,np.abs(res)/np.maximum(np.abs(base),1));sat=max(sat,q['max_saturation_excess_mm'])
  if s['time']%(56*m.DAY)==0:
   ts,l,ice=m.phase(s['W'],s['HS'],m.CB); E=float(s['ev'].mean()); R=float(s['rain'].mean()); ro=float(s['ro'].mean()); melt=float(s['melt'].mean()); SW=s['SW']/m.N; OLR=s['OLR']/m.N
   row=dict(dt_s=dt,year=int(s['time']/(56*m.DAY)),physical_day=s['time']/m.DAY,SST=float(ts[m.sea].mean()),land_T=float(ts[m.land].mean()),ice_sea_mm=float(ice[m.sea].mean()),ice_land_mm=float(ice[m.land].mean()),E_mm=E-prev_e,P_mm=R-prev_p,runoff_vault_mm=ro-prev_ro,melt_mm=melt-prev_ice,net_radiation_J_m2=(SW-prev_sw)-(OLR-prev_olr),surface_water_mm=float(s['W'].mean()),same_phase_surface_rms_K=None if prev is None else float(np.sqrt(np.mean((ts-prev)**2))),max_water_residual=float(maxres[1]),max_energy_residual=float(maxres[2]),max_saturation_excess_mm=sat)
   if row['year']==1:
    r=old[f'56d_MUSCL_{dt}'];assert E==r['total_E_mm'] and R==r['total_P_mm'] and np.array_equal(ts,r['final_surface_temperature_C'])
   prev=ts.copy();prev_e=E;prev_p=R;prev_ro=ro;prev_ice=melt;prev_sw=SW;prev_olr=OLR
   rows.append(row);print(row,flush=True)
 result[str(dt)]={'completed_days':s['time']/m.DAY,'failure':failure,'max_relative_residual':maxres.tolist(),'first_year_exact':any(r['dt_s']==dt and r['year']==1 for r in rows)}
with (P/'cycles.csv').open('w') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
(P/'cycle-diagnostic.json').write_text(json.dumps(result,indent=2))
