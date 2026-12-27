H=ROOT/'w138-hydro'
if (H/'transport-validation.json').exists():
 h=read(H/'transport-validation.json');src=ROOT/'w137-hydro/source/climate-candidate.npz';ck('hydro exact archived climate source',sha(src)==h['source_climate_sha256'])
 # independently recompute closed water and phase-only thermal ledgers from all archived seasonal amount summaries.
 for label,logs in [('legacy_replay',h['legacy_replay'])]+list(h['cases'].items()):
  for z in logs:
   a=z['amounts'];q=z['vapor_delta_mm_cell_sum'];s=z['land_delta_mm_cell_sum'];terminal=z['terminal_reservoir_delta_mm_cell_sum'];name='hydro '+label+' y'+str(z['year'])+' s'+str(z['season'])
   air=a['land_E']+a['ocean_E']-a['precip']-q;landres=a['land_P']-a['land_E']-a['runoff']-s;ocean=a['ocean_P']+a['inland_P']-a['ocean_E']+a['runoff']
   ck(name+' independent water/partition closure',abs(air)<1e-5 and abs(landres)<1e-5 and abs(ocean-terminal)<1e-5 and abs(q+s+terminal)<1e-5 and abs(a['precip']-a['land_P']-a['ocean_P']-a['inland_P'])<1e-5)
   # thermal latent budget must distinguish unknown sensible heat and fixed temperatures.
   th=2.5e6*(a['land_E']+a['ocean_E']-a['precip'])+334000*(a['melt']-a['snowfall'])
   ck(name+' required latent heat arithmetic',abs(th-z['required_thermal_exchange_J_m2_cell_sum'])<1e-3 and abs(z['latent_energy_residual_J_m2_cell_sum'])<50)
 pending('hydro total sensible heat and dynamically coupled wind','archived wind/T and prescribed saturation & latent heating; arithmetic required thermal exchange not real energy flux or validated climate.')
S=H/'source/saturation-route'
if (H/'route-validation.json').exists() or (S/'route-validation.json').exists():
 if (H/'full-array-manifest.json').exists() and (H/'route-validation.json').exists(): S=H
 h=read(S/'route-validation.json');A=ROOT/'w121-recovered/ecology-source/territorial-allocation-candidate.npz';hp=ROOT/'w121-recovered/terrain-base';prior=read(ROOT/'w134-hydro/validation.json')
 ck('hydro prior W137 exact geography',sha(A)==h['atlas_sha256']==prior['atlas_sha256'] and sha(ROOT/'w137-hydro/country-seasonal-snowcoupling.csv')==h['w137_baseline_csv_sha256'])
 for k,v in h['routing_sha256'].items():ck('hydro exact routing '+k,sha(hp/f'Hstrict-{k}.bin')==v==prior['routing_sha256'][k])
 land=np.fromfile(hp/'Hstrict-land.bin','u1').astype(bool);nxt=np.fromfile(hp/'Hstrict-next.bin','<i4');rank=np.fromfile(hp/'Hstrict-rank.bin','<i4');out=np.fromfile(hp/'Hstrict-out.bin','<i4')
 at=np.load(A);own=at['territorial_index_candidate'].ravel().copy().astype(np.int32);det=(at['allocation_status'].ravel()==6)&land;own[det]=0
 ii=np.flatnonzero(land);ed=ii[nxt[ii]>=0]
 ck('hydro exact geography graph/owners',len(ii)==1664541 and len(ed)==1631889 and np.count_nonzero(det)==697 and np.count_nonzero(np.isin(own[ii],np.arange(175,180)))==4043 and np.all(land[nxt[ed]]) and np.all(rank[ed]>rank[nxt[ed]]) and np.all(out[ed]==out[nxt[ed]]))
 f=(H/'moist-transport-land-arrays.npz') if S==H else H/'source/saturation-snapshot.npz';ck('hydro exact transport-to-route source',sha(f)==h['source_sha256'])
 x=np.load(f);lf=x['land_fraction'].ravel();ci=(ii//3000//5)*600+ii%3000//5;area=4*np.pi*1250**2/len(land)
 csvrows=rows(S/'all-owner-closure.csv');rc=rows(S/'country-seasonal-moisture.csv');scens=list(h['cases']);ck('hydro complete 177*case*4',len(rc)==177*len(scens)*4 and set(z['country_id'] for z in rc)==set(country))
 for sc in scens:
  p=x[sc+'_land_P'];e=x[sc+'_land_E'];r=x[sc+'_runoff'];d=x[sc+'_net_storage']
  ck(sc+' exact original coarse P-E-R-storage',np.max(abs(p-e-r-d))<1e-7)
  for k in range(4):
   gr=[z for z in csvrows if z['scenario']==sc and int(z['season'])==k]
   for kk,field in [('land_P','land_P_m3'),('land_E','land_E_m3'),('runoff','generated_m3'),('net_storage','net_storage_m3')]:
    raw=x[sc+'_'+kk][k].ravel();vv=raw[ci]/lf[ci]*area*1000;v=np.bincount(own[ii],weights=vv)
    ck(sc+' season'+str(k)+' independent owner '+field,all(abs(v[int(z['grid_index'])]-float(z[field]))<.2 for z in gr))
   ck(sc+' season'+str(k)+' regional land water/route closure',max(abs(float(z['land_P_m3'])-float(z['land_E_m3'])-float(z['generated_m3'])-float(z['net_storage_m3'])) for z in gr)<.2 and max(abs(float(z['generated_m3'])+float(z['imports_gross_m3'])-float(z['exports_gross_m3'])-float(z['sea_terminal_m3'])-float(z['inland_terminal_m3'])) for z in gr)<.2)
   ck(sc+' season'+str(k)+' global gross crossings cancel',abs(math.fsum(float(z['imports_gross_m3'])-float(z['exports_gross_m3']) for z in gr))<.2)
 prev={(z['country_id'],z['season']):z for z in rows(ROOT/'w137-hydro/country-seasonal-snowcoupling.csv') if z['scenario']=='T_phase_and_melt_14d'}
 for z in rc:
  if z['scenario']=='W137_baseline':
   p=prev[z['country_id'],z['season']];ck('hydro W137 unchanged '+z['country_id']+' '+z['season'],all(abs(float(z[k])-float(p[k]))<.01 for k in ['land_P_m3','land_E_m3','generated_m3','net_storage_m3','imports_gross_m3','exports_gross_m3']))
  ck('hydro '+z['country_id']+' '+z['scenario']+' '+z['season']+' conditional other source lower bound',all(abs(float(z['minimum_other_source_'+d+'_m3'])-max(0,float(z['gross_demand_'+d+'_m3'])-float(z['generated_m3'])))<.01 for d in ['14d','91_25d']) and z['actual_capacity_m3']=='')
 pending('hydro actual country water capacity','water generated, transit, rights, withdrawal, donor and actual weather remain separate.')
else:
 pending('hydro global route evidence','route final files absent at this execution')
