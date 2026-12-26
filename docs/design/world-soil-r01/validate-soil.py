#!/usr/bin/env python3
from pathlib import Path
import json,numpy as np,hashlib
p=Path(__file__).resolve().parent
d=np.load(p/'soil-candidate.npz');prev=np.load(p.parent/'world-biomes-r01/biome-candidate.npz');ice=np.load(p.parent/'world-c7-ice-r01/c7-ice-candidate.npz');r=json.load(open(p/'soil-review.json'))
L=d['landmask'];m=d['material'];cap=d['capacity_mm'];c7=ice['c7_mask']
assert np.array_equal(L,prev['landmask']);assert np.array_equal(d['water_overlay'],prev['water_habitat_overlay'])
assert np.all(m[L]>0) and np.all(m[~L]==0)
assert np.allclose(cap,1000*d['root_depth_m']*d['fine_earth_fraction']*(1-d['stone_fraction']),atol=.00005)
assert np.all(cap[ice['grounded_thickness_m']>0]==0)
assert np.array_equal(d['vegetation_potential'][c7],ice['candidate_ecology_code'][c7])
assert int((d['vegetation_potential']!=d['previous_corrected']).sum())==r['outside_c7_changed']
for v in r['c6_e_cases'].values():
 assert sum(v['classes'].values())==884
 assert abs(v['capacity_mm']-1000*v['depth_m']*v['fine_earth_available_fraction']*(1-v['stone_fraction']))<.00001
 assert v['balance_residual_mm']<.001
expect={'C1-S':[2,3,6],'C1-P':[10,11],'C1-I':[3,4,5],'C1-N':[9,10],'C2-M':[5,9,6],'C2-S':[4,5,6],'C3-T':[1],'C3-D':[7,8],'C3-S':[6,7,3,2],'C4-P':[6,7],'C4-W':[10,11],'C5-T':[1,2],'C5-S':[6,7],'C6-D':[7,8],'C6-E':[3,4,5,6],'C7-I':[11],'C7-C':[10,11]}
rows=[]
for v in r['region_rows']:
 share=lambda k:sum(v[k].get(str(i),0) for i in expect[v['id']])/v['cells']
 rows.append(dict(id=v['id'],prior_share=share('base'),candidate_share=share('candidate'),screen_pass=share('candidate')>=.5))
v=dict(reloaded_arrays=True,all_land_cells=int(L.sum()),mask_and_water_preserved=True,capacity_formula_verified=True,ice_ecology_preserved=True,c6_cases_verified=True,screen_count=sum(x['screen_pass'] for x in rows),screens=rows,figure_sha256=hashlib.sha256((p/'LIVS-WORLD-SOIL-01.png').read_bytes()).hexdigest())
(p/'validation.json').write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
print(v['screen_count'],v['figure_sha256'])
