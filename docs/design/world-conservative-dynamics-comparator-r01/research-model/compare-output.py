import numpy as np,json,hashlib,shutil
from pathlib import Path
p=Path(__file__).parent; root=Path('/workspace/scratch/b46886e90ef6/w117-model-deps');sha=lambda f:hashlib.sha256(Path(f).read_bytes()).hexdigest()
report={'scope':'4 physical model days, cold-start aquaplanets; different radius+orbital year jointly; no climate equilibrium or precipitation comparison, no LIVS geography or calibration','cases':{},'selected_fields':['lat','lon','lev','levp','time','zdec','ta','ua','va','hus','ps','tas','ts','pr','evap','prw','wap','lsm','sic']}
for case in ['earth','livs']:
 d=root/f'{case}-smoke-v3';sf=d/'snapshots/MOST_SNAP.00000.npz';mf=d/'MOST_SNAP.00000_metadata.npz'; rf=d/'MOST.00000.npz'
 z=np.load(sf); m=np.load(mf);r=np.load(rf)
 assert np.array_equal(z['time'],[143,287,431,575]) and len(z['lat'])==32 and len(z['lon'])==64 and len(z['lev'])==10
 assert (z['lsm']==0).all()
 allfields={}
 for k in z.files:
  a=z[k]; allfields[k]={'shape':list(a.shape),'dtype':str(a.dtype),'sha256':hashlib.sha256(a.tobytes()).hexdigest(),'finite_count':int(np.isfinite(a).sum()),'total_count':a.size}
 chosen={k:z[k] for k in report['selected_fields']}
 assert all(np.isfinite(a).all() for a in chosen.values()) and (chosen['hus']>=0).all() and (chosen['ps']>0).all() and (chosen['pr']>=0).all()
 out=p/f'{case}-four-true-snapshots.npz'; np.savez_compressed(out,**chosen)
 # Gaussian quadrature for equal weighting by spherical area; high to low lat.
 nodes,ww=np.polynomial.legendre.leggauss(32);assert np.max(abs(np.sin(np.radians(z['lat']))-nodes[::-1]))<1e-6
 w=ww[::-1]/ww.sum()
 def mean(a):return float(np.sum(np.mean(a.astype('f8'),axis=-1)*w,axis=-1).mean())
 # mean across sampled level centres not pressure-weighted unless explicitly called.
 def pressureweighted(a):return float(np.sum(np.mean(a.astype('f8'),axis=-1)*w,axis=-1)@np.diff(z['levp']))
 daily=[]
 for i,step in enumerate(z['time']):
  u,v=z['ua'][i],z['va'][i]
  daily.append({'step':int(step),'elapsed_days_end_of_step':float((step+1)*10/1440),'T2m_area_mean_C':mean(z['tas'][i])-273.15,'surface_skin_area_mean_C':mean(z['ts'][i])-273.15,'surface_pressure_area_mean_hPa':mean(z['ps'][i]),'water_vapor_path_area_mean_kg_m2':mean(z['prw'][i]),'precip_snapshot_area_mean_mm_per_day_if_held_constant':mean(z['pr'][i])*86400*1000,'evap_snapshot_area_mean_mm_per_day_if_held_constant':-mean(z['evap'][i])*86400*1000,'wind_speed_sigma_mass_weighted_global_proxy_m_s':pressureweighted(np.hypot(u,v)),'max_wind_speed_m_s':float(np.hypot(u,v).max()),'w_omega_max_abs_Pa_s':float(np.abs(z['wap'][i]).max()),'solar_declination_deg':float(z['zdec'][i]),'sea_ice_fraction_area_mean':mean(z['sic'][i])})
 report['cases'][case]={'runtime':json.load(open(p/f'{case}-smoke-v3-runtime.json')),'snapshot_full_sha256':sha(sf),'regular_full_sha256':sha(rf),'metadata_sha256':sha(mf),'regular_time_resampled_not_independent':r['time'].tolist(),'selected_snapshot_sha256':sha(out),'selected_snapshot_bytes':out.stat().st_size,'all_decoded_fields':allfields,'units':{k:m[k].tolist() for k in report['selected_fields'] if k in m.files},'daily':daily}
 # Exact model diagnostic, namelists and metadata. No duplicate binary source.
 for key,path in [('planet-namelist',d/'planet_namelist'),('plasim-namelist',d/'plasim_namelist'),('diag',d/'MOST_DIAG.00000'),('snapshot-metadata.npz',mf)]:
  dest=p/f'{case}-{key}';shutil.copyfile(path,dest);report['cases'][case][key+'_sha256']=sha(dest)
 report['cases'][case]['restart_sha256']=sha(d/'MOST_REST.00000')
 report['cases'][case]['binary_sha256']=sha(d/'most_plasim_t21_l10_p1.x')
assert report['cases']['earth']['binary_sha256']==report['cases']['livs']['binary_sha256']
(p/'model-comparison.json').write_text(json.dumps(report,indent=2))
print(json.dumps({k:v['daily'] for k,v in report['cases'].items()},indent=2))
