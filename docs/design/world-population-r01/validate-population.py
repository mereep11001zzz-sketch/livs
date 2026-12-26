import json,numpy as np,hashlib
from pathlib import Path
P=Path(__file__).resolve().parent; D=P.parent
a=np.load(D/'world-minashiro-r01/effective-atlas-candidate.npz')['territorial_index'];x=dict(np.load(P/'population-candidate.npz'))
z=json.load(open(P/'population-review.json'));ids=json.load(open(D/'world-borders-r01/atlas-review.json'))['id_grid_index']
assert len(z['territories'])==172
for k in x:
 p=x[k];assert p.shape==a.shape and p.dtype.kind in 'iu' and p.min()>=0 and p.sum()==500_000_000 and p[(a==0)|(a>172)].sum()==0
for i,t in enumerate(z['territories'],1):
 assert t['id']==ids[i] and t['population']>0
 for k,k2 in [('population','population'),('lower_urban_history_emphasis','sensitivity_low'),('higher_urban_history_emphasis','sensitivity_high')]:
  assert t[k2]==int(x[k][a==i].sum())
 assert t['land_cells']==int((a==i).sum()) and a.ravel()[t['settlement_anchor']['cell_id']]==i
assert z['source_atlas_sha256']==hashlib.sha256(a.tobytes()).hexdigest()
assert z['population_grid_sha256']==hashlib.sha256(x['population'].tobytes()).hexdigest()
p=x['population'];top=sorted(z['territories'],key=lambda r:-r['population'])
s=dict(status='allocation integrity pass only',total=int(p.sum()),country_count=len(top),all_positive=True,excluded=0,three_exact_totals=True,territory_and_anchor_checks=172,atlas_sha256=z['source_atlas_sha256'],grid_sha256=z['population_grid_sha256'],minashiro=top[[r['id'] for r in top].index('N08')]['population'],source='WORLD71 34b123a',food_water_capacity_verified=False,city_population_verified=False,simulation_verified=False)
(P/'validation.json').write_text(json.dumps(s,indent=2)+'\n');print(s)
