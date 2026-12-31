from pathlib import Path
import numpy as np,json,csv,zipfile,hashlib
P=Path(__file__).resolve().parent; B=P.parent
names=['BASE','DRY_EVAP','ICE_DEEP']; fields=['air_ref_C','land_surface_C','water_skin_C','ice_equivalent_m','land_precip_kg_m2_grid','land_runoff_kg_m2_grid','land_ET_kg_m2_grid','snow_avg_kg_m2_grid','soil_avg_kg_m2_grid','water_precip_kg_m2_grid','water_evap_kg_m2_grid','absorbed_SW_W_m2','OLR_W_m2','vapor_avg_kg_m2_grid']
def read(p):return list(csv.DictReader(p.open(encoding='utf8'),delimiter='\t'))
audit={}; text=[]
for x in names:
 a=json.loads((P/f'{x}-audit.json').read_text()); r=json.loads((P/f'{x}-routing-audit.json').read_text()); v=np.load(P/f'{x}-monthly.npz'); m=v['fields']; s=v['sea'];L=v['land']; w=1-L
 # Check physical capacity diagnostic at monthly averages; peak time step could be worse.
 a['physical_diagnostics']={'monthly_max_ice_equivalent_m':float(np.max(m[:,3][:,w>.05])),'monthly_cells_ice_above_mixed_layer_mass':int(np.sum((m[:,3]*917>25*1025)&(w>.05))),'monthly_water_skin_max_C':float(np.max(m[:,2][:,w>.05])),'monthly_water_skin_min_C':float(np.min(m[:,2][:,w>.05])),'monthly_temperature_variation_C':float(np.max(m[:,0])-np.min(m[:,0])),'monthly_sea_ice_seasonal_decrease_cells':int(np.sum((np.max(m[:,3],axis=0)-np.min(m[:,3],axis=0)>.1)&(s>.05)))}
 num={'heat_step':a['max_step_energy_residual_Jm2']<=.01,'water_step':a['max_step_water_residual_mm']<=1e-7,'heat_end':abs(a['annual'][-1]['energy_drift_from_start_Jm2'])<=.1,'water_end':abs(a['annual'][-1]['water_drift_from_start_mm'])<=1e-5,'solar':abs(a['sun_annual_global_Wm2']-1361/4)/(1361/4)<=.002,'divergence':a['ocean_face_divergence_max']<1e-12,'route_mass':r['relative_routing_residual']<1e-9}
 climate={'air_rms_periodic':a['last_year_air_map_rms_change_C']<=.2,'TOA_annual':abs(a['annual'][-1]['net_TOA_Wm2'])<=1,'mixed_layer_mass_limit_monthly':a['physical_diagnostics']['monthly_cells_ice_above_mixed_layer_mass']==0,'observational_calibration':False,'time_grid_refinement':False,'full_atmosphere_ocean_dynamics':False,'species_biomass':False}
 audit[x]={'model':a,'routing':r,'numeric_tests':num,'physical_tests':climate,'accept_climate':False}
 for part,indices in enumerate([list(range(7)),list(range(7,14))],1):
  path=P/f'{x}-field-part{part}.npz'
  payload={'fields':m[:,indices],'field_index':np.array(indices),'field_names':np.array([fields[i] for i in indices])}
  if part==1:payload.update({k:v[k] for k in v.files if k!='fields'})
  np.savez_compressed(path,**payload)
  # Exact rejoin test (byte consistent float32 fields, not rederived).
  chk=np.load(path); assert np.array_equal(chk['fields'],m[:,indices])
  assert path.stat().st_size<20_000_000
 text.append((x,a,r))
(P/'integration-audit.json').write_text(json.dumps(audit,indent=2))
for x,a,r in text:
 print(x, a['annual'][-1], a['physical_diagnostics'], r['countries_annual_net_gap'],r['annual_net_gap_m3'],r['annual_land_runoff_m3'],r['max_month_routing_residual_m3'])
# Source code and data ledger separate from raw fields. All original NPZ data remain retained.
core=['README.md','model.py','model_ice_deep.py','route.cpp','assess.py','tests.py','draw.py','package.py','qualification-plan.tsv','source-hashes.json','unit-tests.json','integration-audit.json','base.log','dry.log','ice-deep.log','assess-base.log','assess-base-replay.log','assess-dry.log','assess-ice-deep.log','LIVS-365日制気候・海洋・流域・生態系-物理基盤-R01.txt','LIVS-365日気候物理比較.png','LIVS-365日気候物理試算.png','LIVS-海氷候補比較.png','LIVS-海洋輸送と南凪気候.png']
for x in names:
 core += [f'{x}-audit.json',f'{x}-routing-audit.json',f'{x}-country-month.tsv',f'{x}-country-annual.tsv',f'{x}-island-month.tsv',f'{x}-intake-month.tsv',f'{x}-terrestrial-habitat.tsv',f'{x}-water-habitat.tsv',f'{x}-basin-month.tsv']
manifest={n:{'sha256':hashlib.sha256((P/n).read_bytes()).hexdigest(),'bytes':(P/n).stat().st_size} for n in core}
for x in names:
 for y in [1,2]:
  n=f'{x}-field-part{y}.npz';manifest[n]={'sha256':hashlib.sha256((P/n).read_bytes()).hexdigest(),'bytes':(P/n).stat().st_size}
(P/'manifest.json').write_text(json.dumps(manifest,indent=2))
with zipfile.ZipFile(B/'LIVS-physical-climate-r01-design.zip','w',zipfile.ZIP_DEFLATED,compresslevel=6) as f:
 for n in core+['manifest.json']:f.write(P/n,P.name+'/'+n)
# Bundle pairs if size below 20MB, otherwise individual field files remain.
for x in names:
 aa=[P/f'{x}-field-part{i}.npz' for i in [1,2]]
 if sum(a.stat().st_size for a in aa)<19_000_000:
  with zipfile.ZipFile(B/f'LIVS-{x}-physical-climate-fields.zip','w',zipfile.ZIP_STORED) as f:
   for p in aa:f.write(p,p.name)
