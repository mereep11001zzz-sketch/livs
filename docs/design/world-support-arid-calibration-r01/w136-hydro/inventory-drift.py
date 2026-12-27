import json,csv,numpy as np
from pathlib import Path
P=Path('w136-hydro');x=np.load(P/'regional-bucket-arrays.npz');old=np.load('w134-hydro/source/seasonal-water.npz');h=np.fromfile('w121-recovered/terrain-base/Hstrict-z.bin','<i2').reshape(1500,3000);l=np.fromfile('w121-recovered/terrain-base/Hstrict-land.bin','u1').astype(bool).reshape(1500,3000)
rows=[]
for sc in ['bucket_uncalibrated','P_only','ET_only','P_ET_bucket_joint']:
 parts=[x[sc+'_'+k+'_annual_drift_mm'] for k in ['soil','snow','ground']];u=sum(parts);i=np.argmax(abs(u));cell=int(x['indices'][i]);r,c=divmod(cell,600);lat=float(np.degrees(np.arcsin(1-2*(r+.5)/300)));lon=(c+.5)*.6-180
 sel=l[r*5:r*5+5,c*5:c*5+5]
 rows.append(dict(scenario=sc,coarse_index=cell,lon_deg=lon,lat_deg=lat,height_mean_land_m=float(h[r*5:r*5+5,c*5:c*5+5][sel].mean()),soil_drift_mm=float(parts[0][i]),snow_drift_mm=float(parts[1][i]),ground_drift_mm=float(parts[2][i]),total_drift_mm=float(u[i]),cells_gt_1mm=int(np.count_nonzero(abs(u)>1)),cells_gt_10mm=int(np.count_nonzero(abs(u)>10)),cells_gt_50mm=int(np.count_nonzero(abs(u)>50)),old_annual_snow_mm=float(old['snowfall'][:,r,c].sum()/old['land_fraction'][r,c]),old_annual_melt_mm=float(old['melt'][:,r,c].sum()/old['land_fraction'][r,c]),new_winter_P_mm=float(x[sc+'_regional_P_mm'][i,3]),cyclic_equilibrium=False))
with (P/'inventory-drift.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
