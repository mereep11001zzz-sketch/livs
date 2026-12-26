import json,math,csv
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parent
read=lambda n:json.loads((D/n).read_text())
atlas=json.loads((D.parent/'world-borders-r01/atlas-review.json').read_text())['id_grid_index']
a=np.load(D.parent/'world-minashiro-r01/effective-atlas-candidate.npz')['territorial_index']
el=np.load(D.parent/'world-elevation-r01/elevation-candidate.npz')
land=el['landmask'].astype(bool);sea=el['oceanmask'].astype(bool)
w=np.load(D.parent/'world-resources-r01/resources-candidate.npz')['water_overlay']>0
p=np.load(D.parent/'world-minashiro-r01/island-patch.npz');n=np.load(D.parent/'world-minashiro-r01/nature-patch.npz')
y0,y1,x0,x1=p['crop'];sl=(slice(y0,y1),slice(x0,x1))
land[sl]=p['landmask'];sea[sl]=p['oceanmask'];w[sl]=n['water_overlay']>0
H,W=a.shape;valid=land&(a>0)&(a<173);lat=np.arcsin(1-(np.arange(H)+.5)*2/H)
def expand(turns):
 out=[]
 for i,j in zip(turns,turns[1:]):
  y,x=divmod(i,W);z,t=divmod(j,W);dy=z-y;dx=(t-x+W//2)%W-W//2
  assert dy==0 or dx==0
  n=abs(dx)+abs(dy);q=[(y+k*int(np.sign(dy)),(x+k*int(np.sign(dx)))%W) for k in range(n+1)]
  if out:assert out[-1]==q[0];out.extend(q[1:])
  else:out.extend(q)
 return out or [divmod(turns[0],W)]
def dist(p,q):
 y,x=p;z,t=q;dl=(t-x)*2*math.pi/W
 return 2500*math.asin(min(1,math.sqrt(math.sin((lat[z]-lat[y])/2)**2+math.cos(lat[y])*math.cos(lat[z])*math.sin(dl/2)**2)))
T={r['hub_id']:r for r in read('transport-terminals.json')}
orig={r['hub_id']:r for r in csv.DictReader(open(D.parent/'world-cities-r01/urban-centers.tsv'),delimiter='\t')}
assert len(T)==len(orig)==356 and len({t['country_id'] for t in T.values()})==172
assert all(t['cell']==int(orig[k]['cell_id']) and t['country_id']==orig[k]['country_id'] for k,t in T.items())
roads=read('road-corridors.json');seas=read('sea-corridors.json');rails=read('rail-corridor-candidates.json');airs=read('air-link-candidates.json')
points=0
for q in roads+seas:
 f,t=T[q['from_hub']],T[q['to_hub']];path=expand(q['path_turn_cells']);mask=valid if q['mode']=='road' else sea
 assert all(mask[x] for x in path) and len(path)==q['cell_count'],q['id']
 points+=len(path)
 assert abs(sum(dist(x,y) for x,y in zip(path,path[1:]))-q['length_km'])<=.00051
 if q['mode']=='road':
  assert path[0]==divmod(f['cell'],W) and path[-1]==divmod(t['cell'],W)
  seq=[]
  for pt in path:
   k=atlas[a[pt]]
   if not seq or seq[-1]!=k:seq.append(k)
  assert list(dict.fromkeys(seq))==q['crossed_territories'] and len(seq)-1==q['border_transitions']
  assert sum(bool(w[pt]) for pt in path)==q['water_overlay_cells']
  assert q['country_entry_permission_required']==(len(seq)>1)
 else:
  assert path[0]==divmod(f['port_ocean_cell'],W) and path[-1]==divmod(t['port_ocean_cell'],W)
  for z,s in zip(q['port_access_paths'],[f,t]):
   lp=expand(z);assert all(valid[x] for x in lp) and lp[0]==divmod(s['cell'],W) and lp[-1]==divmod(s['port_land_cell'],W)
   y,x=lp[-1];u,v=divmod(s['port_ocean_cell'],W);assert abs(y-u)+min(abs(x-v),W-abs(x-v))==1
R={r['id']:r for r in roads}
for q in rails:
 r=R[q['road_corridor_reference']];assert q['from_hub']==r['from_hub'] and q['to_hub']==r['to_hub'] and r['max_coarse_edge_grade_pct']<=2.5 and r['demand_proxy']>=8000000 and r['length_km']>=30
for q in airs:
 f,t=T[q['from_hub']],T[q['to_hub']]
 assert f['airport_cell']==q['from_airport_cell'] and t['airport_cell']==q['to_airport_cell']
 assert abs(dist(divmod(f['airport_cell'],W),divmod(t['airport_cell'],W))-q['great_circle_km'])<=.00051
 assert all(valid[divmod(x['airport_cell'],W)] for x in [f,t])
 assert not q['actual_air_service_or_runway_verified']
assert all(not t['actual_facilities_verified'] for t in T.values())
# Connectors explicitly land only; no graph candidate implies schedule, actual facility or open border.
out={'validated_hubs':len(T),'road_corridors':len(roads),'sea_corridors':len(seas),'rail_references':len(rails),'air_links':len(airs),'route_cell_visits_replayed':points,'medium_violations':0,'bad_endpoints':0,'actual_facilities_verified':0,'actual_services_verified':0,'status':'coarse geographic design replay passed; no real route engineering or game runtime'}
(D/'transport-validation.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(out)
