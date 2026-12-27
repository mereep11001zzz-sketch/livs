H=ROOT/'w137-hydro'
if (H/'validation.json').exists():
 h=read(H/'validation.json');prev=read(ROOT/'w134-hydro/validation.json');src=ROOT/'w134-hydro/source/seasonal-water.npz';atlas=ROOT/'w121-recovered/ecology-source/territorial-allocation-candidate.npz';hp=ROOT/'w121-recovered/terrain-base'
 ck('hydro exact old runoff source',sha(src)==h['old_source_sha256']==prev['source_sha256'])
 ck('hydro exact W109 climate source',sha(H/'source/climate-candidate.npz')==h['climate_archive_sha256'])
 ck('hydro exact W136 regional input',sha(ROOT/'w136-hydro/country-seasonal-calibration.csv')==h['w136_input_sha256'])
 ck('hydro exact owner atlas',sha(atlas)==h['atlas_sha256']==prev['atlas_sha256'])
 for k,v in h['routing_sha256'].items():ck('hydro route source '+k,sha(hp/f'Hstrict-{k}.bin')==v==prev['routing_sha256'][k])
 land=np.fromfile(hp/'Hstrict-land.bin','u1').astype(bool);nxt=np.fromfile(hp/'Hstrict-next.bin','<i4');rank=np.fromfile(hp/'Hstrict-rank.bin','<i4');out=np.fromfile(hp/'Hstrict-out.bin','<i4')
 at=np.load(atlas);own=at['territorial_index_candidate'].ravel().copy().astype(np.int32);det=(at['allocation_status'].ravel()==6)&land;own[det]=0
 ii=np.flatnonzero(land);ed=ii[nxt[ii]>=0]
 ck('hydro graph and owners',len(ii)==1664541 and len(ed)==1631889 and np.count_nonzero(det)==697 and np.count_nonzero(np.isin(own[ii],np.arange(175,180)))==4043 and np.all(land[nxt[ed]]) and np.all(rank[ed]>rank[nxt[ed]]) and np.all(out[ed]==out[nxt[ed]]))
 x=np.load(src);a=np.load(H/'regional-snow-arrays.npz');ix=a['indices'];wt=a['weight'];ci=(ii//3000//5)*600+(ii%3000//5);ar=4*np.pi*1250**2/len(land);cx=np.load(H/'source/climate-candidate.npz');lf=x['land_fraction']
 ck('hydro active coarse cell weights',len(ix)==len(set(ix.tolist()))==h['active_coarse_cells'] and np.all((wt>0)&(wt<=1)) and int(np.count_nonzero(np.isin(ci,ix)))==h['altered_support_fine_land'])
 temp=cx['land_temperature'].reshape(4,-1).T[ix];phase=np.clip((1-temp)/3,0,1)
 ck('hydro exact temperature phase from held climate',np.array_equal(temp,a['temperature_C']) and np.allclose(phase,a['phase'],atol=1e-12) and np.allclose(cx['snowfall'],cx['land_P']*np.clip((1-cx['land_temperature'])/3,0,1),atol=2e-12))
 ck('hydro exact original potential distinct realized melt',np.allclose(a['original_potential_mm_per_step'],np.maximum(temp,0)*.22) and np.any(abs(a['original_potential_mm_per_step']-a['old_actual_melt_mm_per_step'])>1e-6))
 for ds,k in [(14,'14'),(91.25,'91')]:
  e=1361*a['insolation_factor']*.25*.65*.4*ds*86400/128; deg=np.maximum(temp,0)*3*ds/128
  ck('hydro '+k+' thermal potential recomputation',np.allclose(a['energy'+k+'_J_m2_per_step'],e,rtol=1e-12) and np.allclose(a['limit'+k+'_mm_per_step'],np.minimum(deg,e/334000),rtol=1e-12))
 oldfields={'P':'land_P','E':'land_E','R':'runoff','delta':'net_storage'}
 csvrows=rows(H/'all-owner-closure.csv');rc=rows(H/'country-seasonal-snowcoupling.csv');scens=list(h['scenarios']);ck('hydro 177*5*4',len(rc)==177*4*len(scens) and set(r['country_id'] for r in rc)==set(country))
 for sc in scens:
  pf=a[sc+'_regional_P_mm'];ef=a[sc+'_regional_E_mm'];rf=a[sc+'_regional_R_mm'];df=a[sc+'_regional_delta_mm']
  ck(sc+' independent regional P/E/R/storage closure',np.max(abs(pf-ef-rf-df))<1e-7)
  soil=a[sc+'_soil_end_mm'];snow=a[sc+'_snow_end_mm'];gw=a[sc+'_ground_end_mm'];ck(sc+' nonnegative reservoirs',np.isfinite(soil+snow+gw).all() and np.min(soil)>=0 and np.min(snow)>=0 and np.min(gw)>=0)
  # annual storage deltas by same cell, no assumption about numerical steady state
  drift=a[sc+'_soil_annual_drift_mm']+a[sc+'_snow_annual_drift_mm']+a[sc+'_ground_annual_drift_mm']
  ck(sc+' cycle inventory max independent drift',abs(np.max(abs(drift))-h['scenarios'][sc]['final_year_max_inventory_drift_mm'])<1e-7)
  snowin=a[sc+'_regional_snowfall_mm'];melt=a[sc+'_regional_melt_mm'];ck(sc+' snow phase mass storage drift',np.max(abs(snowin.sum(1)-melt.sum(1)-a[sc+'_snow_annual_drift_mm']))<1e-7)
  if sc.endswith('14d') or sc.endswith('91_25d'):
   k='14' if sc.endswith('14d') else '91';energy=a['energy'+k+'_J_m2_per_step']*128
   ck(sc+' snow melt energy cap',np.max(a[sc+'_melt_energy_J_m2']-energy)<1e-4 and np.max(abs(a[sc+'_melt_energy_J_m2']-melt*334000))<1e-4)
  for k in range(4):
   gr=[r for r in csvrows if r['scenario']==sc and int(r['season'])==k]
   for kk,field in [('P','land_P_m3'),('E','land_E_m3'),('R','generated_m3'),('delta','net_storage_m3')]:
    raw=x[oldfields[kk]][k].ravel();full=np.divide(raw,lf.ravel(),out=np.zeros_like(raw),where=lf.ravel()>0);full[ix]=a[sc+'_regional_'+kk+'_mm'][:,k];vv=full[ci]*ar*1000;v=np.bincount(own[ii],weights=vv)
    ck(sc+' season'+str(k)+' independent owner '+field,all(abs(v[int(r['grid_index'])]-float(r[field]))<.2 for r in gr))
   ck(sc+' season'+str(k)+' all owner P/E/R/S and routing closure',max(abs(float(r['land_P_m3'])-float(r['land_E_m3'])-float(r['generated_m3'])-float(r['net_storage_m3'])) for r in gr)<.2 and max(abs(float(r['generated_m3'])+float(r['imports_gross_m3'])-float(r['exports_gross_m3'])-float(r['sea_terminal_m3'])-float(r['inland_terminal_m3'])) for r in gr)<.2)
   ck(sc+' season'+str(k)+' global gross transfers cancel',abs(math.fsum(float(r['imports_gross_m3'])-float(r['exports_gross_m3']) for r in gr))<.2)
  atmo={k:np.array(v) for k,v in h['scenarios'][sc]['regional_atmospheric_interface_m3_fractions_0_25_60'].items()}
  ck(sc+' regional vapor interface supply balance',np.max(abs(atmo['evap_input']+atmo['external_in']-atmo['export']-atmo['precip']-atmo['atmos_storage_delta']))<.05 and np.min(atmo['export']-(atmo['evap_input']-atmo['recycled']))>-.05)
  pending(sc+' actual equilibrium weather coupling',{'max_inventory_drift_mm':h['scenarios'][sc]['final_year_max_inventory_drift_mm'],'note':'prescribed P/T/solar, vapor storage and external input ledger; no coupled momentum/water source proof'})
 for r in rc:
  ck('hydro country '+r['country_id']+' '+r['scenario']+' '+r['season']+' actual capacity null and demand bounds',all(abs(float(r['minimum_other_source_'+days+'_m3'])-max(0,float(r['gross_demand_'+days+'_m3'])-float(r['generated_m3'])))<.01 for days in ['14d','91_25d']) and r['actual_capacity_m3']=='')
