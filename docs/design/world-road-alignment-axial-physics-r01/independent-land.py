import numpy as np,json,pathlib
r=pathlib.Path(__file__).resolve().parents[1]; d=r/'w119-land-comparator'; a=np.load(d/'T21-remap.npz'); x=np.load(d/'land-smoke-core.npz')
w=a['weights']; wt=w/w.sum()
g=9.80665
# 'grnz' is model ground height m; 'sg' is model spectral surface geopotential m²/s².
s=x['sg'][0].astype('f8')/g; z=a['smoke_height']; land=a['binary_land'].astype(bool)
p=x['pr'].astype('f8');step=x['time'].tolist()
out={'land_fraction_area_weighted':float(np.sum(wt*a['land_fraction'])),'binary_land_area_weighted':float(np.sum(wt*land)),'mask_match':bool(np.all(x['lsm']==a['binary_land'])),'spectral_RMSE_m':float(np.sqrt(np.sum(wt*(s-z)**2))),'spectral_ocean_max_m':float(s[~land].max()),'steps':step,'all_finite':bool(all(np.isfinite(x[k]).all() for k in x.files)),'precip4_mm_daily_avg':float(np.sum(p*wt)*86400000)}
print(json.dumps(out,indent=2));(r/'w119-root/independent-land.json').write_text(json.dumps(out,indent=2)+'\n')
