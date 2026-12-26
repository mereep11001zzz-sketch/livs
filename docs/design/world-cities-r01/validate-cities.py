import csv,json,numpy as np,hashlib,collections
from pathlib import Path
P=Path(__file__).resolve().parent; D=P.parent
c=list(csv.DictReader(open(P/'countries.tsv'),delimiter='\t')); hubs=list(csv.DictReader(open(P/'urban-centers.tsv'),delimiter='\t'))
a=np.load(D/'world-minashiro-r01/effective-atlas-candidate.npz')['territorial_index']; p=np.load(D/'world-population-r01/population-grid.npz')['population']
u=np.load(P/'urban-grid.npz')['urban_population']; base=json.load(open(D/'world-population-r01/population-review.json')); r=json.load(open(P/'review.json'))
assert len(c)==172 and len({x['id'] for x in c})==172
for k in ('country_ja','country_en','primary_city_ja','primary_city_en'):assert len({x[k].casefold() for x in c})==172
assert len({x['cell_id'] for x in hubs})==len(hubs)==len({x['hub_id'] for x in hubs})
assert u.dtype.kind in 'iu' and np.all((u>=0)&(u<=p))
assert p.sum()==500_000_000 and u.sum()==350_000_000 and (p-u).sum()==150_000_000
assert np.sum(u[(a==0)|(a>172)])==0
assert hashlib.sha256(u.tobytes()).hexdigest()==r['urban_grid_sha256']
group=collections.defaultdict(list)
for h in hubs:
 group[h['country_id']].append(h); assert int(h['center_population'])+int(h['other_urban_in_catchment'])==int(h['catchment_urban_total'])
 assert h['capital_adopted']==h['water_supply_verified']==h['road_or_port_verified']=='False'
for k,(t,b) in enumerate(zip(c,base['territories']),1):
 assert t['id']==b['id']; assert int(t['population'])==b['population']==int(p[a==k].sum())
 assert int(t['urban_population'])==int(u[a==k].sum()) and int(t['nonurban_population'])==int((p[a==k]-u[a==k]).sum())
 g=group[t['id']];assert len(g)==int(t['hub_count'])
 assert len([h for h in g if h['primary']=='True'])==1
 assert int(g[0]['cell_id'])==b['settlement_anchor']['cell_id']
 assert sum(int(x['catchment_urban_total']) for x in g)==int(t['urban_population'])
 assert sum(int(x['center_population']) for x in g)==int(t['urban_center_population'])
 for h in g:
  y,x=divmod(int(h['cell_id']),a.shape[1]); assert a[y,x]==k and p[y,x]>0
  assert abs(float(h['longitude'])-((x+.5)*360/a.shape[1]-180))<1e-6 
  assert abs(float(h['latitude'])-np.degrees(np.arcsin(1-2*(y+.5)/a.shape[0])))<1e-6
s=dict(status='allocation and location integrity pass only',country_count=len(c),unique_country_names_ja_en=True,unique_named_primary_centers=True,urban=int(u.sum()),nonurban=int((p-u).sum()),total=int(p.sum()),hub_count=len(hubs),unique_coordinates=True,all_hubs_in_own_territory=True,prior_anchors_preserved=172,urban_grid_sha256=r['urban_grid_sha256'],physical_city_capacity_verified=False,transport_verified=False)
(P/'validation.json').write_text(json.dumps(s,indent=2)+'\n');print(s)
