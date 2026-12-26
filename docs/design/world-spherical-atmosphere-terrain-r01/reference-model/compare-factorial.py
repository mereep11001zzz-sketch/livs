import numpy as np,json,hashlib,shutil
from pathlib import Path
P=Path(__file__).parent;days=int(__import__('sys').argv[1]) if len(__import__('sys').argv)>1 else 14;sha=lambda f:hashlib.sha256(Path(f).read_bytes()).hexdigest()
O=P/'comparison';O.mkdir(exist_ok=True);freeze=json.load(open(P/'design-freeze.json'))
report={'scope':'Warm analytic SST initialized, native dry atmosphere; new-start transient aquaplanet 2×2 radius/year factorial, not equilibrium or real LIVS terrain/precipitation validation','design':freeze,'cases':{},'notes':['Daily mean regular precipitation/evaporation from nlowio accumulation, source outmod averages by naccuout; physical time conversion 10min×144/day; snapshot instantaneous fields separately.','Regular and snapshot timestamps are model step indices; calendar labels are not authoritative for short year.','No empirical precipitation correction or tuned country masks. Air starts dry; no warm wet restart.']}
for c in ('EE','LE','EL','LL'):
 d=P/f'{c}-{days}d'; sf=d/'snapshots/MOST_SNAP.00000.npz'; mf=d/'MOST_SNAP.00000_metadata.npz';rf=d/'MOST.00000.npz';rm=d/'MOST.00000_metadata.npz'
 z=np.load(sf);r=np.load(rf); m=np.load(mf);rmeta=np.load(rm)
 assert len(z['lat'])==32 and len(z['lon'])==64 and len(z['lev'])==10
 steps=np.arange(1,days+1)*144-1
 assert np.array_equal(z['time'],steps),(c,z['time'],steps)
 assert np.array_equal(r['time'],steps),(c,r['time'],steps)
 assert (z['lsm']==0).all() and (r['lsm']==0).all()
 assert (z['ps']>0).all() and np.min(z['hus'])>=-1e-8
 # Precipitation should be nonnegative; preserve exact source and record tolerance.
 assert r['pr'].min()>=-1e-11
 selected=['lat','lon','lev','levp','time','zdec','ta','ua','va','hus','ps','tas','ts','pr','evap','prw','wap','lsm','sic','tso','prl','prc','hfls','hfss','rlut','rsut']
 for k in selected:assert k in z.files and k in r.files and np.isfinite(z[k]).all() and np.isfinite(r[k]).all(),(c,k)
 # Original global Gaussian grid, exact quadrature area weighting.
 nodes,w=np.polynomial.legendre.leggauss(32);assert np.max(abs(np.sin(np.radians(z['lat']))-nodes[::-1]))<1e-6
 w=w[::-1]/w.sum()
 def gmean(a):return float(np.sum(np.mean(a.astype('f8'),axis=-1)*w,axis=-1).mean())
 def vmean(a):return float(np.sum(np.mean(a.astype('f8'),axis=-1)*w,axis=-1)@np.diff(z['levp']))
 daily=[]
 for i,step in enumerate(steps):
  u,v=z['ua'][i],z['va'][i]; pr=r['pr'][i]*86400*1000; ev=-r['evap'][i]*86400*1000
  daily.append({'step':int(step),'elapsed_day':i+1,'T2m_daily_mean_C':gmean(r['tas'][i])-273.15,'surface_daily_mean_C':gmean(r['ts'][i])-273.15,'surface_skin_snapshot_C':gmean(z['ts'][i])-273.15,'water_path_snapshot_kg_m2':gmean(z['prw'][i]),'daily_precip_mm':gmean(pr),'daily_precip_max_cell_mm':float(pr.max()),'daily_precip_positive_cells':int(np.sum(pr>0)),'daily_evap_mm':gmean(ev),'wind_speed_sigma_mass_weighted_proxy_m_s':vmean(np.hypot(u,v)),'max_wind_speed_m_s':float(np.hypot(u,v).max()),'mean_ps_hPa':gmean(z['ps'][i]),'max_abs_omega_Pa_s':float(np.abs(z['wap'][i]).max()),'solar_declination_snapshot_deg':float(z['zdec'][i]),'sea_ice_fraction_snapshot':gmean(z['sic'][i])})
 # Daily regular hydrology all 14 days, full-resolution pressure/temperature; four exact 3D snapshots.
 keys=['lat','lon','lev','levp','time','zdec','ps','tas','ts','pr','evap','prw','lsm','sic','prl','prc','tso','hfls','hfss','rlut','rsut']
 out1=O/f'{c}-daily-regular.npz';np.savez_compressed(out1,**{k:r[k] for k in keys})
 idx=np.unique(np.array([0,min(3,days-1),min(6,days-1),days-1]))
 out2=O/f'{c}-four-snapshots.npz';small={}
 for k in selected:
  small[k]=z[k] if k in ('lat','lon','lev','levp') else z[k][idx]
 np.savez_compressed(out2,**small)
 def logall(f):
  q=np.load(f);return {k:{'shape':list(q[k].shape),'dtype':str(q[k].dtype),'sha256':hashlib.sha256(q[k].tobytes()).hexdigest(),'finite_count':int(np.isfinite(q[k]).sum()),'n':q[k].size} for k in q.files}
 assert (d/'N032_surf_0169.sra').read_bytes()==(P/'N032_surf_0169.sra').read_bytes()
 diag=d/'MOST_DIAG.00000';dt=diag.read_text(errors='replace');assert 'Read yclsst' in dt and 'Timesteps / write :     144' in dt
 files={}
 for label,path in [('planet-namelist',d/'planet_namelist'),('plasim-namelist',d/'plasim_namelist'),('diag.txt',diag),('regular-metadata.npz',rm),('snapshot-metadata.npz',mf)]:
  dest=O/f'{c}-{label}';shutil.copyfile(path,dest);files[dest.name]=sha(dest)
 summary={'P_total_mm':sum(q['daily_precip_mm'] for q in daily),'E_total_mm':sum(q['daily_evap_mm'] for q in daily),'P_first_positive_day':next((q['elapsed_day'] for q in daily if q['daily_precip_mm']>0),None),'q_path_final_kg_m2':daily[-1]['water_path_snapshot_kg_m2'],'T2m_final_daily_C':daily[-1]['T2m_daily_mean_C'],'wind_max_final_m_s':daily[-1]['max_wind_speed_m_s'],'wind_massweighted_final_proxy_m_s':daily[-1]['wind_speed_sigma_mass_weighted_proxy_m_s'],'omega_max_final_Pa_s':daily[-1]['max_abs_omega_Pa_s'],'warm_sst_first_day_C':daily[0]['surface_skin_snapshot_C'],'positive_precip_cells_final':daily[-1]['daily_precip_positive_cells']}
 # Global water path vs E-P indicative residual; model q initial exactly zero and cloud water not included, don't claim closure.
 summary['E_minus_P_minus_final_vapour_proxy_mm']=summary['E_total_mm']-summary['P_total_mm']-summary['q_path_final_kg_m2']
 report['cases'][c]={'runtime':json.load(open(P/f'{c}-{days}d-runtime.json')),'summary':summary,'daily':daily,'binary_sha256':sha(d/'most_plasim_t21_l10_p1.x'),'full_source_sha':{'snapshot':sha(sf),'regular':sha(rf),'snapshot_raw':sha(d/'snapshots/MOST_SNAP.00000') if (d/'snapshots/MOST_SNAP.00000').exists() else None,'regular_raw':sha(d/'MOST.00000') if (d/'MOST.00000').exists() else None,'restart':sha(d/'MOST_REST.00000')},'decoded_snapshot':logall(sf),'decoded_regular':logall(rf),'selected_daily_sha':sha(out1),'selected_snapshot_sha':sha(out2),'selected_snapshot_days':(idx+1).tolist(),'selected_daily_bytes':out1.stat().st_size,'selected_snapshot_bytes':out2.stat().st_size,'selected_units':{k:m[k].tolist() for k in selected if k in m.files},'actual_files_sha':files}
print('all verified',flush=True)
assert len({v['binary_sha256'] for v in report['cases'].values()})==1
# Factorial effect, finite sample diagnostic from fixed initial condition, not equilibrium.
metrics=['P_total_mm','E_total_mm','q_path_final_kg_m2','T2m_final_daily_C','wind_max_final_m_s','wind_massweighted_final_proxy_m_s','omega_max_final_Pa_s']
effects={}
for k in metrics:
 a,b,c,d=[report['cases'][x]['summary'][k] for x in ['EE','LE','EL','LL']]
 effects[k]={'radius_main':((b-a)+(d-c))/2,'year_main':((c-a)+(d-b))/2,'interaction_difference_of_differences':d-b-c+a,'raw_EE_LE_EL_LL':[a,b,c,d]}
report['factorial_effects']=effects
(O/'model-factorial-review.json').write_text(json.dumps(report,indent=2)); print(json.dumps({'summaries':{c:x['summary'] for c,x in report['cases'].items()},'effects':effects},indent=2))
