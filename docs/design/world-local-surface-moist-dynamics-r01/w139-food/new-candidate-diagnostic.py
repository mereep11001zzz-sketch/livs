"""Optional W139 enthalpy candidate source-only diagnostic; never changes main planning ledger."""
from pathlib import Path
import os,sys,csv,json,hashlib
import numpy as np
P=Path(__file__).resolve().parent;W=P.parent
path=Path(sys.argv[1]) if len(sys.argv)>1 else W/'w139-hydro/moist-enthalpy-land-arrays.npz'
assert path.exists(),path
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
# only immutable or snapshot inputs permitted. source SHA before and after read proves no overwrite.
before=sha(path)
a=np.load(path);keys=a.files;lf=a['land_fraction'].ravel();den=np.maximum(lf,1e-12)
names=[k[:-7] for k in keys if k.endswith('_land_P')]
rows=list(csv.DictReader(open(P/'plot-partition.csv')))
pop=list(csv.DictReader(open(W/'w132-country/country-177-water-demand-and-conditions.csv')))
res=[]
for n in names:
 if not n.startswith('enthalpy_'):continue
 fields=['land_P','land_E','runoff','net_storage','snowfall','melt']
 f={k:a[n+'_'+k].reshape(4,-1)/den[None,:] for k in fields}
 for cid in ['P143','P144','P145','P146','P147']:
  q=[z for z in rows if z['country_id']==cid];co=np.array([int(z['coarse_cell_id']) for z in q]);crop=np.array([float(z['crop_area_m2']) for z in q]);bg=np.array([float(z['background_area_m2']) for z in q])
  cp={k:f[k][:,co]@crop/1000 for k in fields};b={k:f[k][:,co]@bg/1000 for k in fields}
  assert max(abs(cp['land_P']-cp['land_E']-cp['runoff']-cp['net_storage']))<.05
  assert max(abs(b['land_P']-b['land_E']-b['runoff']-b['net_storage']))<5
  g=float(next(z for z in pop if z['country_id']==cid)['water_gross_required_L_day_loss25'])/1000
  for j,s in enumerate(['N_spring','N_summer','N_autumn','N_winter']):
   for rights in [0,.05,.1]:
    capture=b['runoff'][j]*rights/14
    need=max(0,g-capture)
    # Conservative no-crop-ET credit. Annual potential effective rainfall is not a harvest.
    res.append(dict(country_id=cid,climate=n,season=s,quality='NEW_UNAPPROVED_DIAGNOSTIC_ONLY',capture_hypothesis=rights,crop_area_ha=crop.sum()/10000,crop_P_m3=cp['land_P'][j],crop_snowfall_m3=cp['snowfall'][j],crop_melt_m3=cp['melt'][j],crop_baseline_runoff_m3_excluded=cp['runoff'][j],background_runoff_m3=b['runoff'][j],crop_P_mm=cp['land_P'][j]*1000/crop.sum(),daily_household_gross_m3=g,daily_capture_m3=capture,household_daily_external_lower_bound_m3=need,harvest_simulated=False,actual_capacity=None,eligible_for_planning=False))
assert sha(path)==before,'source changed during read'
assert res,'no new candidate in input'
out=P/'new-enthalpy-source-diagnostic.csv'
with out.open('w',newline='') as z:
 w=csv.DictWriter(z,fieldnames=list(res[0]));w.writeheader();w.writerows(res)
(P/'new-enthalpy-source-manifest.json').write_text(json.dumps(dict(source=str(path.relative_to(W)),sha256=before,rows=len(res),scope='source-only diagnosis, no crop/market/nutrition capacity proof; all excluded from planning envelope',actual_capacity=None),indent=2))
print('new candidate diagnostic',len(res),names)
