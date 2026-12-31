import csv,json,math,hashlib,collections as C
from pathlib import Path
import numpy as np
p=Path(__file__).resolve().parent;b=p.parent
def tab(f):return list(csv.DictReader(f.read_text(encoding='utf-8-sig').splitlines(),delimiter='\t'))
def save(f,rs):
 with (p/f).open('w',encoding='utf-8',newline='') as z:
  w=csv.DictWriter(z,fieldnames=list(rs[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rs)
r=tab(p/'civilization-17-basin-audit.tsv');s=tab(p/'old-life-site-candidates.tsv');c=tab(p/'life-regions-17-authored.tsv');alt=tab(p/'CV17-alternative-catchment.tsv')[0]
assert {a['region_id'] for a in c}=={a['region_id'] for a in r} and len(c)==17
aud={a['region_id']:a for a in r};role=C.defaultdict(list)
for a in s:role[a['region_id']].append(a['site_id'])
records=[]
for a in c:
 cv=a['region_id'];d=aud[cv]
 records.append(dict(**a,basin_id=d['anchor_basin'],source_basin_area_km2=d['source_basin_area_km2'],site_candidates=';'.join(role[cv]),alternative_basin_candidate=alt['alternative_basin'] if cv=='CV17' else '',alternative_site_cell=alt['site_cell_id'] if cv=='CV17' else '',existing_historical_events=';'.join(cv+'-E'+str(i) for i in range(1,5)),new_formal_historical_event=False,formal_political_region=False))
save('life-region-17-drafts.tsv',records)
# Verify independently each route path and cost/grade; avoid conflating geometric route with transportation.
base=np.load(p/'geo-source/elevation-candidate.npz');h=base['height_m'];w=np.load(b/'livs-history-society-r05/geo-source/territory.npz');L=base['landmask']&w['physical_land_candidate'];H,W=L.shape;lat=np.arcsin(1-2*(np.arange(H)+.5)/H);R=1250;ew=2*R*np.arcsin(np.cos(lat)*math.sin(math.pi/W));ns=R*np.abs(np.diff(lat))
paths=C.defaultdict(list)
for q in tab(p/'route-paths.tsv'):paths[q['id'],q['profile']].append(int(q['cell_id']))
end={}
for l in (p/'route-pairs.txt').read_text().splitlines():
 k,a,b1,i,j,ok=l.split();end[k]=(int(i),int(j),int(ok))
res=[];routecount=C.Counter()
for q in tab(p/'route-comparison.tsv'):
 key=q['id'],q['profile'];found=int(q['path_found']);path=paths[key];i,j,ok=end[q['id']]
 if not found:
  check=not path and ok==0;routecount['disconnected_or_not_found']+=1
 else:
  assert path[0]==i and path[-1]==j and len(path)==int(q['path_cells']);d,cost,gmax=0,0,0
  for u,v in zip(path,path[1:]):
   y,x=divmod(u,W);yy,xx=divmod(v,W);assert L.ravel()[u] and L.ravel()[v] and ((y==yy and (xx-x)%W in [1,W-1]) or (x==xx and abs(y-yy)==1))
   d0=ew[y] if y==yy else ns[min(y,yy)]
   grade=abs(int(h.ravel()[u])-int(h.ravel()[v]))/(1000*d0);d+=d0;cost+=d0*(1 if q['profile']=='land_only' else 1+3*grade);gmax=max(gmax,grade)
  check=abs(d-float(q['distance_km']))<.0001 and abs(cost-float(q['cost_km_proxy']))<.0001 and abs(gmax-float(q['max_coarse_grade']))<.0001 and (q['profile']=='land_only' or gmax<=(.12 if q['profile']=='grade12' else .06)+1e-8)
  routecount['paths']+=1
 res.append(dict(id=q['id'],profile=q['profile'],found=found,independent_check=bool(check),actual_route=False,actual_travel_time=False))
assert len(res)==48 and all(x['independent_check'] for x in res)
save('route-verification.tsv',res)
report={'independent_route_checks':len(res),'passed':sum(x['independent_check'] for x in res),**routecount,'distinct_route_pairs':len(end),'geometric_route_verified_not_real_transport':True,'actual_transport_verified':False}
(p/'route-audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(report)
