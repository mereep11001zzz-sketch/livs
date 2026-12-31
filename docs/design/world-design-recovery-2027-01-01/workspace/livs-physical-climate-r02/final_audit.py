from pathlib import Path
import numpy as np,json
P=Path(__file__).resolve().parent
def load(n):return json.loads((P/n).read_text())
def logrows(f):
 a=[]
 for l in (P/f).read_text().splitlines():
  try:o,_=json.JSONDecoder().raw_decode(l[l.index('{'):]);a.append(o)
  except:pass
 return a
r=load('integration-audit.json'); cases=r['cases']; matched=r['matched_comparisons'];allstats={}
for c in cases:
 a=load(c+'-audit.json');f=np.load(P/(c+'-monthly.npz'));data=f['fields'];s=f['sea'];wet=s>.03; ice=data[:,5];sat=data[:,16]
 allstats[c]={'years':a['years'],'completed_steps':a['years']*365*a['steps_per_day'],'year_end':a['annual'][-1],'max_actual_ice_thickness_m':a['max_sea_ice_m'],'monthly_max_ice_m':float(np.max(ice[:,wet])),'seasonally_open_and_ice_cells':int(np.sum((ice.max(0)>.05)&(ice.min(0)<.01)&wet)),'max_salinity_gkg_candidate':a['max_salinity_psu'],'global_annual_radiation_residual_Wm2':a['annual'][-1]['net_TOA_Wm2'],'max_step_energy_error_Jm2':a['max_step_heat_residual_Jm2'],'max_step_water_error_mm':a['max_step_water_residual_mm'],'salt_residual_kg_m2':a['max_salt_residual_kg_m2'],'regional_model_status':'UNQUALIFIED'}
for key,b,threshold1,threshold2 in [('half_time_2y','RADIATIVE_HALF75',.3,.05),('grid_2y','RADIATIVE_FINE150',1.,.10)]:
 if key in matched:
  base=load('RADIATIVE75-audit.json')['annual'][1] if (P/'RADIATIVE75-audit.json').exists() else logrows('radiative75.log')[1]
  comp=load(b+'-audit.json')['annual'][1]
  m=matched[key];m['rain_relative_change']=abs(comp['land_rain_mm']-base['land_rain_mm'])/base['land_rain_mm']; m['runoff_relative_change']=abs(comp['land_runoff_mm']-base['land_runoff_mm'])/base['land_runoff_mm'];m['air_RMS_threshold_C']=threshold1;m['flux_relative_threshold']=threshold2;m['numeric_sensitivity_pass']=m['air_C']['rms']<=threshold1 and m['rain_relative_change']<=threshold2 and m['runoff_relative_change']<=threshold2
if 'warm_cold_6y' in matched:
 m=matched['warm_cold_6y']; f=np.load(P/'RADIATIVE75-monthly.npz'); s=f['sea'].astype(float)
 a=np.load(P/'RADIATIVE75-year6.npz');b=np.load(P/'RADIATIVE_COLD75-year6.npz')
 m['sea_weighted_RMS_C']=float(np.sqrt(np.sum(s*(a['sea_C']-b['sea_C'])**2)/s.sum()));m['air_RMS_threshold_C']=.5;m['sea_RMS_threshold_C']=.5;m['finite_initial_state_sensitivity_pass']=m['air_C']['rms']<=.5 and m['sea_weighted_RMS_C']<=.5
current=load('current-audit.json');air=load('air-audit.json')
fixtures={'region_ocean':{'closed_boundary':all(c['max_closed_face_velocity']==0 for c in current['cases']),'mass_relative':max(c['relative_volume_residual'] for c in current['cases']),'rest_exact':current['cases'][0]['max_speed_m_s']==0,'reverse_linear':current['reverse_wind_linearity_eta_RMS_m']==0,'dt_half_eta_rms_m':current['wind20_vs_10_eta_RMS_m'],'dt_half_velocity_rms_mps':current['wind20_vs_10_u_RMS_mps'],'global_climate_coupled':False},'global_dry_atmosphere':{'rest_exact':air['cases'][0]['max_speed_mps']==0,'mass_relative':max(c['relative_volume_residual'] for c in air['cases']),'dt_half_eta_rms_m':air['time_refinement_eta_RMS_m'],'dt_half_velocity_rms_mps':air['time_refinement_u_RMS_mps'],'rotation_effect_eta_rms_m':air['rotation_effect_eta_RMS_m'],'moist_atmosphere_coupled':False}}
result={'cases':cases,'statistics':allstats,'matched_comparisons':matched,'fixtures':fixtures,'unit':load('unit-tests.json'),'prior_stopped':{s:logrows(s) for s in ['warm75.log','cold75.log','bulk75.log','half75.log','fine150.log']},'accepted_global_climate':False,'production_authorization':False,'food_supply_recomputed':False}
(P/'final-audit.json').write_text(json.dumps(result,indent=2))
print(json.dumps({'statistics':allstats,'matched_comparisons':matched,'fixtures':fixtures},ensure_ascii=False))
