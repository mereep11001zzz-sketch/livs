#!/usr/bin/env python3
"""Independent validation of region screens, conservation and unchanged thermal/land inputs."""
import json,hashlib,math
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent;D=P.parent
b=np.load(D/'world-ocean-r01/climate-candidate.npz');c=np.load(P/'climate-candidate.npz');v=np.load(P/'ecosystem-potential.npz')
r=json.loads((P/'calibration-review.json').read_text());cr=json.loads((P/'climate-review.json').read_text())
assert np.array_equal(b['land_fraction'],c['land_fraction']) and np.array_equal(b['ocean_fraction'],c['ocean_fraction'])
assert np.allclose(b['temperature'],c['temperature'],rtol=0,atol=1e-10)
assert hashlib.sha256(np.asarray(v['green_proxy'],dtype='<f4').tobytes()).hexdigest()==r['green_index_hash']
assert np.all((v['green_proxy']>=0)&(v['green_proxy']<=1))
L=c['land_fraction'];H,W=L.shape
lat=np.arcsin(1-2*(np.arange(H)+.5)/H);lon=np.radians((np.arange(W)+.5)*360/W-180)
for name,s in [('baseline',b),('candidate',c)]:
 for a in r[name]:
    lo,la=np.radians(a['lon_lat']);dot=np.sin(lat[:,None])*math.sin(la)+np.cos(lat[:,None])*math.cos(la)*np.cos(lon[None,:]-lo)
    sel=(1250*np.arccos(np.clip(dot,-1,1))<=a['radius_km'])&(L>=.5)
    assert int(sel.sum())==a['cells']
    t=[float(np.average(x[sel],weights=L[sel])) for x in s['temperature']];p=[float(np.average(x[sel],weights=L[sel])) for x in s['precip']]
    assert np.allclose(t,a['T_seasons_C']) and np.allclose(p,a['P_seasons_mm'])
    q={'p':sum(p),'p_min':min(p),'warm':max(t),'cold':min(t),'summer_winter_ratio':p[1]/max(p[3],.1)}
    checks={k:bool(lo<=q[k]<=hi) for k,(lo,hi) in a['criteria'].items()};assert checks==a['checks'] and all(checks.values())==a['pass']
for f in cr['seasonal_ledger_mm_cell']:
 s=f['water_sums'];assert abs(s['ocean_E']+s['land_E']-s['P']-f['at_change'])<1e-6
 assert abs(s['land_P']-s['land_E']-s['runoff']-f['land_storage_change'])<1e-6
 assert abs(s['P']-s['land_P']-s['ocean_P']-s['inland_P'])<1e-6
print(json.dumps({'region_comparisons_checked':34,'four_season_ledgers':True,'unchanged_thermal_and_masks':True,'vegetation_nonnegative_bounded':True,'baseline_pass':r['count_baseline'],'candidate_pass':r['count_candidate']}))

