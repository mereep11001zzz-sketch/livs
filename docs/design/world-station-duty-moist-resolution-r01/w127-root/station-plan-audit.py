import json,math,itertools,hashlib
from pathlib import Path
P=Path(__file__).resolve().parent.parent
A='w127-station/station-network.json';F='w125-facilities/facility-candidates.json'
def read(f):return json.loads((P/f).read_text())
def area(p):return abs(sum(x[0]*y[1]-y[0]*x[1] for x,y in zip(p,p[1:]+p[:1])))/2
def overlap(a,b):
 for p in (a,b):
  for u,v in zip(p,p[1:]+p[:1]):
   n=(u[1]-v[1],v[0]-u[0]);l=math.hypot(*n)
   if l<1e-9:continue
   aa=[sum(x*y for x,y in zip(q,n))/l for q in a];bb=[sum(x*y for x,y in zip(q,n))/l for q in b]
   if min(max(aa),max(bb))-max(min(aa),min(bb))<=1e-7:return False
 return True
a=read(A);f=read(F);rows=[];all_polys=0;all_pairs=0;all_build=0;conflicts=[]
for p in a['pilots']:
 if p['terrain']!='Hstrict':continue
 hub=p['hub_id'];group=p['terminal_nodes'];polys=[];docks=[]
 buildings=[(q['facility_id'],q['placement']['polygon_m']) for q in f['facilities'] if q['hub_id']==hub and q['geometry_screen_pass']]
 lift={e['id']:e for e in p['added_edges'] if e['geometry_pass'] and e['kind']=='inclined_lift'}
 for t in group:
  node=t['node_id'];common=t['common_circulation_polygon_xy_m'];assert t['shared_passage_persons_per_hour']>0 and not t['queue_spillover_allowed'];assert abs(area(common)-5.76)<1e-6
  polys.append((node,'common',common))
  for d in t['docks']:
   id=d['dock_node_id'];docks.append(d);assert d['queue_capacity_persons']>=2 and area(d['polygons_xy_m']['queue'])+1e-6>=d['queue_capacity_persons']*1.5
   e=lift[d['lift_edge_id']];assert id in (e['from'],e['to'])
   for typ,poly in d['polygons_xy_m'].items():
    if typ=='common_circulation':assert all(abs(x-y)<1e-7 for a,b in zip(poly,common) for x,y in zip(a,b));continue
    polys.append((node,id+':'+typ,poly))
 assert len({d['dock_node_id'] for d in docks})==len(docks)==len(lift)*2
 pairs=0;build=0
 for (n1,k1,p1),(n2,k2,p2) in itertools.combinations(polys,2):
  pairs+=1
  if overlap(p1,p2):conflicts.append({'hub_id':hub,'type':'station_station','node1':n1,'node2':n2,'polygon1':k1,'polygon2':k2})
 for n,id,pol in polys:
  for fac,b in buildings:
   build+=1
   if overlap(pol,b):conflicts.append({'hub_id':hub,'type':'station_facility','node1':n,'polygon1':id,'facility':fac})
 all_polys+=len(polys);all_pairs+=pairs;all_build+=build
 rows.append({'hub_id':hub,'terminal_sites':len(group),'multi_dock_sites':sum(len(t['docks'])>1 for t in group),'docks':len(docks),'standing_equivalent_queue_slots':sum(d['queue_capacity_persons'] for d in docks),'distinct_plan_polygons':len(polys),'pairs_tested':pairs,'facility_polygon_pairs':build})
assert overlap([[0,0],[2,0],[2,2],[0,2]],[[1,1],[3,1],[3,3],[1,3]]) and not overlap([[0,0],[2,0],[2,2],[0,2]],[[2,0],[3,0],[3,1],[2,1]])
out={'scope':'Independent 2D convex polygon station/dock/queue/arm and facility screen. Common circulation appears once per node. Exact specified terminal geometry but formation up to3m, structural support, real accessibility/evacuation/queue outside dock, ground and rights unverified. A geometric candidate, not safe installed station.','source_sha256':{x:hashlib.sha256((P/x).read_bytes()).hexdigest() for x in [A,F]},'rows':rows,'total_plan_polygons':all_polys,'terminal_polygon_pair_tests':all_pairs,'station_facility_polygon_tests':all_build,'intersections':conflicts}
(P/'w127-root/station-plan-audit.json').write_text(json.dumps(out,indent=2)+'\n')
print(all_polys,all_pairs,all_build,len(conflicts),conflicts[:5]);print(rows)
