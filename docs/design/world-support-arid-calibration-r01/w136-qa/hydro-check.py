H=ROOT/'w136-hydro'
if (H/'validation.json').exists():
 h=read(H/'validation.json');prev=read(ROOT/'w134-hydro/validation.json');src=ROOT/'w134-hydro/source/seasonal-water.npz';atlas=ROOT/'w121-recovered/ecology-source/territorial-allocation-candidate.npz';hp=ROOT/'w121-recovered/terrain-base'
 ck('hydro exact old runoff source',sha(src)==h['old_source_sha256']==prev['source_sha256'])
 ck('hydro exact owner atlas',sha(atlas)==h['atlas_sha256']==prev['atlas_sha256'])
 for k,v in h['routing_sha256'].items():ck('hydro route source '+k,sha(hp/f'Hstrict-{k}.bin')==v==prev['routing_sha256'][k])
 land=np.fromfile(hp/'Hstrict-land.bin','u1').astype(bool);nxt=np.fromfile(hp/'Hstrict-next.bin','<i4');rank=np.fromfile(hp/'Hstrict-rank.bin','<i4');out=np.fromfile(hp/'Hstrict-out.bin','<i4')
 at=np.load(atlas);own=at['territorial_index_candidate'].ravel().copy().astype(np.int32);det=(at['allocation_status'].ravel()==6)&land;own[det]=0
 ii=np.flatnonzero(land);ed=ii[nxt[ii]>=0]
 ck('hydro graph and owners',len(ii)==1664541 and len(ed)==1631889 and np.count_nonzero(det)==697 and np.count_nonzero(np.isin(own[ii],np.arange(175,180)))==4043 and np.all(land[nxt[ed]]) and np.all(rank[ed]>rank[nxt[ed]]) and np.all(out[ed]==out[nxt[ed]]))
 x=np.load(src);a=np.load(H/'regional-bucket-arrays.npz');ix=a['indices'];wt=a['weight'];ci=(ii//3000//5)*600+(ii%3000//5);ar=4*np.pi*1250**2/len(land)
 ck('hydro active coarse cell weights',len(ix)==len(set(ix.tolist()))==h['active_coarse_cells'] and np.all((wt>0)&(wt<=1)) and int(np.count_nonzero(np.isin(ci,ix)))==h['altered_support_fine_land'])
 oldfields={'P':'land_P','E':'land_E','R':'runoff','delta':'net_storage'}
 csvrows=rows(H/'all-owner-closure.csv');rc=rows(H/'country-seasonal-calibration.csv');scens=list(h['scenarios'])
 ck('hydro 177*scenarios*seasons',len(rc)==177*4*len(scens) and set(r['country_id'] for r in rc)==set(country))
 for sc in scens:
  pf=a[sc+'_regional_P_mm'];ef=a[sc+'_regional_E_mm'];rf=a[sc+'_regional_R_mm'];df=a[sc+'_regional_delta_mm']
  ck(sc+' independent P-E-storage-runoff residual',np.max(abs(pf-ef-rf-df))<1e-7,float(np.max(abs(pf-ef-rf-df))))
  ck(sc+' regional nonnegative fields',(pf>=0).all() and (ef>=0).all() and (rf>=0).all())
  if sc!='L_baseline':
   soil=a[sc+'_soil_end_mm'];snow=a[sc+'_snow_end_mm'];gw=a[sc+'_ground_end_mm'];cap=a['cap_mm']
   ck(sc+' finite nonnegative seasonal reservoirs',np.isfinite(soil+snow+gw).all() and np.min(soil+snow+gw)>=0 and np.min(soil)>=0 and np.min(snow)>=0 and np.min(gw)>=0 and np.all(soil<=cap[:,None]+1e-8))
   sr=a[sc+'_local_surface_runoff_mm'];bf=a[sc+'_local_baseflow_mm'];localr=sr+bf
   oldR=a['L_baseline_regional_R_mm'];ck(sc+' blended local surface/baseflow reproduced',np.max(abs((1-wt[:,None])*oldR+wt[:,None]*localr-rf))<1e-7)
   # final year drift not necessarily equilibrated. For seasons 2-4, independently reconstruct blend storage change.
   diff=np.diff(soil+snow+gw,axis=1);oldD=a['L_baseline_regional_delta_mm'];ck(sc+' season2-4 reservoir changes',np.max(abs(((1-wt[:,None])*oldD[:,1:]+wt[:,None]*diff)-df[:,1:]))<1e-7)
  for k in range(4):
   gr=[r for r in csvrows if r['scenario']==sc and int(r['season'])==k]
   for kk,field in [('P','land_P_m3'),('E','land_E_m3'),('R','generated_m3'),('delta','net_storage_m3')]:
    raw=x[oldfields[kk]][k].ravel();full=np.divide(raw,x['land_fraction'].ravel(),out=np.zeros_like(raw),where=x['land_fraction'].ravel()>0);full[ix]=a[sc+'_regional_'+kk+'_mm'][:,k];vv=full[ci]*ar*1000;v=np.bincount(own[ii],weights=vv)
    ck(sc+' season'+str(k)+' independent owner '+field,all(abs(v[int(r['grid_index'])]-float(r[field]))<.2 for r in gr))
   ck(sc+' season'+str(k)+' all owner P/E/R/S and routing closure',max(abs(float(r['land_P_m3'])-float(r['land_E_m3'])-float(r['generated_m3'])-float(r['net_storage_m3'])) for r in gr)<.2 and max(abs(float(r['generated_m3'])+float(r['imports_gross_m3'])-float(r['exports_gross_m3'])-float(r['sea_terminal_m3'])-float(r['inland_terminal_m3'])) for r in gr)<.2)
   imp=math.fsum(float(r['imports_gross_m3']) for r in gr);ex=math.fsum(float(r['exports_gross_m3']) for r in gr);ck(sc+' season'+str(k)+' global gross transfers cancel',abs(imp-ex)<.2)
 c={(r['country_id'],r['season']):r for r in rows(ROOT/'w134-hydro/country-seasonal-water.csv')}
 for r in rc:
  if r['scenario']=='L_baseline':ck('hydro prior exact '+r['country_id']+' '+r['season'],abs(float(r['generated_m3'])-float(c[r['country_id'],r['season']]['generated_m3']))<.01)
  for days in ['14d','91_25d']:ck('hydro '+r['country_id']+' '+r['scenario']+' '+r['season']+' '+days+' demand lower bound',abs(float(r['minimum_other_source_'+days+'_m3'])-max(0,float(r['gross_demand_'+days+'_m3'])-float(r['generated_m3'])))<.01 and r['actual_capacity_m3']=='')
 for sc,r in h['scenarios'].items():
  if r['final_year_max_inventory_drift_mm'] is not None:pending(sc+' physical equilibrium not reached',{'max_annual_inventory_change_mm':r['final_year_max_inventory_drift_mm'],'note':'mass closure only, not annual equilibrium'})
 pending('hydro physical atmospheric coupling / actual water rights','regional multiplier and bounded bucket are candidates, no latest atmosphere coupling or actual extraction capacities; gross flow not unique source.')
