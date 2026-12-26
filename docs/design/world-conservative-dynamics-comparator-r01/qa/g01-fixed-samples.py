#!/usr/bin/env python3
"""C1-P and C1-S prior fixed circles; same native positions and coarse masks, not rainfall tuning."""
import json,hashlib
from pathlib import Path
import numpy as np
path=Path('/tmp/livs-w117-qa');base=Path('/tmp/livs-w110-shared')
l=np.load(base/'combined-land-topology.npz')['landmask'];r,c=np.where(l);ids=r*3000+c;lo=(c+.5)*360/3000-180;la=np.degrees(np.arcsin(1-2*(r+.5)/1500));coarse=(r//5)*600+c//5
anc={q['id']:q for q in json.load(open(base/'calibration-review.json'))['candidate']};bd={q['id']:q for q in json.load(open('/tmp/livs-w113-regions/regional-verification.json'))['comparison'][0]['broad_17_plus_5']['sites']}
paths={'D':'/tmp/livs-w111-terrain-work/D-height_m.bin','F':'/tmp/livs-w116-terrain-work/F.bin','K1':'/tmp/livs-w117-terrain-work/K.bin','K2':'/tmp/livs-w117-terrain-k2-work/K.bin'}
Z={k:np.fromfile(v,'<i2').reshape(1500,3000) for k,v in paths.items()}
out={}
for name in ['C1-P','C1-S']:
 q=anc[name];x,y=q['lon_lat'];dist=2500*np.arcsin(np.sqrt(np.clip(np.sin(np.radians(la-y)/2)**2+np.cos(np.radians(la))*np.cos(np.radians(y))*np.sin(np.radians(lo-x)/2)**2,0,1)))
 # Preserve coarse membership, native inner circle intersection. Also report full fixed coarse masks separately.
 full=np.isin(coarse,bd[name]['coarse_cells']);inner=full&(dist<=q['radius_km'])
 res={}
 for mode,mask in [('fixed_coarse_native_land',full),('native_land_inside_original_circle_and_fixed_coarse',inner)]:
  idx=ids[mask];rec={'land_n':len(idx),'membership_sha256':hashlib.sha256(idx.astype('<i4').tobytes()).hexdigest(),'height_metrics':{}}
  for k,z in Z.items():
   v=z.ravel()[idx];rec['height_metrics'][k]={'min_q05_median_q95_max_m':[int(v.min()),*np.percentile(v,[5,50,95]).tolist(),int(v.max())],'highland_ge3000_4500_6000':[int(np.sum(v>=t)) for t in [3000,4500,6000]],'lowland_le300':int((v<=300).sum())}
  res[mode]=rec
 out[name]={'anchor_lon_lat':q['lon_lat'],'fixed_radius_km':q['radius_km'],'frozen_coarse_count':len(bd[name]['coarse_cells']),'sets':res}
(path/'G01-fixed-samples.json').write_text(json.dumps(out,indent=2)+'\n')
print(out)
