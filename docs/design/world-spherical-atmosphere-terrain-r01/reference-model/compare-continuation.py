import numpy as np,json,hashlib,shutil,re
from pathlib import Path
P=Path(__file__).parent;O=P/'comparison56';O.mkdir(exist_ok=True)
sha=lambda f:hashlib.sha256(Path(f).read_bytes()).hexdigest()
prior=json.load(open(P/'comparison/model-factorial-review.json'))
report={'scope':'56 physical day continuation, 14+42 days each same case own restart, matched warm-start transient aquaplanet factor comparison, not equilibrium or LIVS terrain. Full source arrays saved in persistent scratch; compact files are exact extracts.','design':prior['design'],'cases':{},'notes':['Regular daily accumulated means, positive evaporation converted from negative evap variable. Snapshot field daily endpoints. Continuation native time labels reset to 143…6047; derived elapsed step adds verified +2016 restart offset. No calendar labels inferred from plot.','Model 56-day calendar diagnostic strings abnormal: absolute start and actual timestep-of-year output remain independent evidence; never substitute calendar labels.','Water closure proxy uses atmospheric water vapor only, excludes cloud liquid and other stores; do not declare strict global balance.']}
def all_hash(f):
 z=np.load(f);out={}
 for k in z.files:
  a=z[k];out[k]={'sha256':hashlib.sha256(a.tobytes()).hexdigest(),'shape':list(a.shape),'dtype':str(a.dtype),'finite_count':int(np.isfinite(a).sum()),'n':a.size}
 return out
for c in ('EE','LE','EL','LL'):
 a=P/f'{c}-14d'; b=P/f'{c}-cont42d';t=json.load(open(P/f'{c}-cont42d-runtime.json'));assert t['restart_sha256']==sha(a/'MOST_REST.00000')==prior['cases'][c]['full_source_sha']['restart']
 a0=a/'MOST_DIAG.00000';b0=b/'MOST_DIAG.00000'
 start=lambda f:int(re.findall(r'Initial step number\s*:\s*(\d+)',f.read_text(errors='replace'))[-1])
 start1,start2=start(a0),start(b0);assert start2-start1==2016,(c,start1,start2)
 sf=b/'snapshots/MOST_SNAP.00000.npz';rf=b/'MOST.00000.npz';sm=b/'MOST_SNAP.00000_metadata.npz';rm=b/'MOST.00000_metadata.npz'
 rr=np.load(rf);zz=np.load(sf);prevR=np.load(a/'MOST.00000.npz');prevZ=np.load(a/'snapshots/MOST_SNAP.00000.npz')
 # Actual pyburn time values reset per output segment; keep raw arrays. Derive elapsed step by +2016 using verified absolute restart offset.
 expected=np.arange(1,43)*144-1
 assert np.array_equal(rr['time'],expected),(c,rr['time'],expected)
 assert np.array_equal(zz['time'],expected),(c,zz['time'],expected)
 assert np.array_equal(prevR['time'],np.arange(1,15)*144-1) and np.array_equal(prevZ['time'],np.arange(1,15)*144-1)
 for k in ['lat','lon','lev','levp']:assert np.array_equal(rr[k],prevR[k]) and np.array_equal(zz[k],prevZ[k])
 assert (rr['lsm']==0).all() and (zz['lsm']==0).all() and (zz['ps']>0).all() and rr['pr'].min()>=-1e-11 and np.isfinite(zz['hus']).all()
 nodes,w=np.polynomial.legendre.leggauss(32);w=w[::-1]/w.sum()
 def gm(x):return float(np.sum(np.mean(x.astype('f8'),axis=-1)*w,axis=-1).mean())
 def vm(x):return float(np.sum(np.mean(x.astype('f8'),axis=-1)*w,axis=-1)@np.diff(zz['levp']))
 daily=list(prior['cases'][c]['daily'])
 for i,step in enumerate(zz['time']):
  u,v=zz['ua'][i],zz['va'][i];pr=rr['pr'][i]*86400*1000;ev=-rr['evap'][i]*86400*1000
  daily.append({'step':int(step)+2016,'segment_local_step':int(step),'elapsed_day':i+15,'T2m_daily_mean_C':gm(rr['tas'][i])-273.15,'surface_daily_mean_C':gm(rr['ts'][i])-273.15,'surface_skin_snapshot_C':gm(zz['ts'][i])-273.15,'water_path_snapshot_kg_m2':gm(zz['prw'][i]),'daily_precip_mm':gm(pr),'daily_precip_max_cell_mm':float(pr.max()),'daily_precip_positive_cells':int(np.sum(pr>0)),'daily_evap_mm':gm(ev),'wind_speed_sigma_mass_weighted_proxy_m_s':vm(np.hypot(u,v)),'max_wind_speed_m_s':float(np.hypot(u,v).max()),'mean_ps_hPa':gm(zz['ps'][i]),'max_abs_omega_Pa_s':float(np.abs(zz['wap'][i]).max()),'solar_declination_snapshot_deg':float(zz['zdec'][i]),'sea_ice_fraction_snapshot':gm(zz['sic'][i])})
 assert [x['elapsed_day'] for x in daily]==list(range(1,57))
 chunks=[]
 keys=['lat','lon','lev','levp','time','zdec','ps','tas','ts','pr','evap','prw','lsm','sic','prl','prc','tso','hfls','hfss','rlut','rsut']
 for i in range(3):
  lo=i*14;hi=(i+1)*14;out=O/f'{c}-days{15+lo:02d}-{14+hi:02d}-regular.npz'
  np.savez_compressed(out,**{k:rr[k] if k in ('lat','lon','lev','levp') else rr[k][lo:hi] for k in keys});chunks.append({'file':out.name,'sha256':sha(out),'bytes':out.stat().st_size,'days':[15+lo,14+hi]})
 # Three additional exact full 3D snapshots at 28/42/56 to combine with prior 1/4/7/14.
 keys=['lat','lon','lev','levp','time','zdec','ta','ua','va','hus','ps','tas','ts','pr','evap','prw','wap','lsm','sic','tso','prl','prc','hfls','hfss','rlut','rsut']; idx=[13,27,41]
 out=O/f'{c}-days28-42-56-snapshots.npz';np.savez_compressed(out,**{k:zz[k] if k in ('lat','lon','lev','levp') else zz[k][idx] for k in keys});chunks.append({'file':out.name,'sha256':sha(out),'bytes':out.stat().st_size,'days':[28,42,56]})
 summary={'P_total_mm':sum(q['daily_precip_mm'] for q in daily),'E_total_mm':sum(q['daily_evap_mm'] for q in daily),'P_days15_56_mm':sum(q['daily_precip_mm'] for q in daily[14:]),'E_days15_56_mm':sum(q['daily_evap_mm'] for q in daily[14:]),'q_path_final_kg_m2':daily[-1]['water_path_snapshot_kg_m2'],'T2m_final_daily_C':daily[-1]['T2m_daily_mean_C'],'wind_max_final_m_s':daily[-1]['max_wind_speed_m_s'],'wind_massweighted_final_proxy_m_s':daily[-1]['wind_speed_sigma_mass_weighted_proxy_m_s'],'omega_max_final_Pa_s':daily[-1]['max_abs_omega_Pa_s'],'positive_precip_cells_final':daily[-1]['daily_precip_positive_cells']}
 summary['E_minus_P_minus_final_vapour_proxy_mm']=summary['E_total_mm']-summary['P_total_mm']-summary['q_path_final_kg_m2']
 actual_files={}
 for name,path in [('planet-namelist',b/'planet_namelist'),('plasim-namelist',b/'plasim_namelist'),('diag.txt',b0),('regular-metadata.npz',rm),('snapshot-metadata.npz',sm)]:
  dst=O/f'{c}-{name}';shutil.copyfile(path,dst);actual_files[dst.name]=sha(dst)
 report['cases'][c]={'runtime':t,'summary':summary,'daily':daily,'initial_step_14d':start1,'initial_step_cont':start2,'exact_restart_sha256':t['restart_sha256'],'binary_sha256':sha(b/'most_plasim_t21_l10_p1.x'),'full_source_sha':{'snapshot':sha(sf),'regular':sha(rf),'regular_raw':sha(b/'MOST.00000') if (b/'MOST.00000').exists() else None,'snapshot_raw':sha(b/'MOST_SNAP.00000') if (b/'MOST_SNAP.00000').exists() else None,'restart':sha(b/'MOST_REST.00000')},'decoded_snapshot':all_hash(sf),'decoded_regular':all_hash(rf),'compact_chunks':chunks,'actual_files_sha':actual_files}
 assert report['cases'][c]['binary_sha256']==prior['cases'][c]['binary_sha256']
 print('verified',c,summary,flush=True)
effects={}
for k in ['P_total_mm','E_total_mm','q_path_final_kg_m2','T2m_final_daily_C','wind_max_final_m_s','wind_massweighted_final_proxy_m_s','omega_max_final_Pa_s']:
 a,b,c,d=[report['cases'][x]['summary'][k] for x in ['EE','LE','EL','LL']];effects[k]={'radius_main':((b-a)+(d-c))/2,'year_main':((c-a)+(d-b))/2,'interaction':d-b-c+a,'raw_EE_LE_EL_LL':[a,b,c,d]}
report['factorial_effects']=effects
(O/'model-56d-review.json').write_text(json.dumps(report,indent=2));print(json.dumps(effects,indent=2))
