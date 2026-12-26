from pathlib import Path
import json, math, hashlib
P=Path(__file__).resolve().parent.parent
A='w124-access/network-candidate.json';F='w124-facilities/facility-candidates.json'
def load(x):return json.loads((P/x).read_text())
a=load(A);f=load(F)
def clip(p,q,bb):
 # Liang-Barsky closed intersection of segment and conservative widened rectangle.
 x,y=p[:2];dx=q[0]-x;dy=q[1]-y;lo=0.;hi=1.
 for z,d,mn,mx in [(x,dx,bb[0],bb[2]),(y,dy,bb[1],bb[3])]:
  if abs(d)<1e-12:
   if z<mn or z>mx:return False
  else:
   l,u=sorted([(mn-z)/d,(mx-z)/d]);lo=max(lo,l);hi=min(hi,u)
   if lo>hi:return False
 return True
def widened(box,b):return [box[0]-b,box[1]-b,box[2]+b,box[3]+b]
def overlap(x,y):return max(x[0],y[0])<min(x[2],y[2]) and max(x[1],y[1])<min(x[3],y[3])
usable=[x for x in f['facilities'] if x.get('geometry_screen_pass') and x.get('placement') and x['placement'].get('bbox_m')]
prows=[x for x in a['pilots'] if x['terrain']=='Hstrict']
collisions=[];checks=0;facility_pairs=[];approach_hits=[]
for p in prows:
 buildings=[x for x in usable if x['hub_id']==p['hub_id']]
 for j,b in enumerate(buildings):
  bx=b['placement']['bbox_m']; approach=b['placement'].get('approach_bbox_m')
  for other in buildings[j+1:]:
   if overlap(bx,other['placement']['bbox_m']):facility_pairs.append([b['facility_id'],other['facility_id']])
  for e in p['added_edges']:
   if not e.get('geometry_pass'):continue
   # conservative corridor buffer: 1.2m half width incl. rail clearance, actual design min1.8m.
   checks+=1;box=widened(bx,1.2);pts=e['points_xyz_m']
   hit=any(clip(x,y,box) for x,y in zip(pts,pts[1:]))
   if hit:collisions.append({'hub_id':p['hub_id'],'facility_id':b['facility_id'],'edge_id':e['id'],'kind':e['kind'],'reason':'2D conservative corridor vs footprint; exact 3D clearance/design unresolved'})
   if approach and any(clip(x,y,approach) for x,y in zip(pts,pts[1:])):
    # overlaps at node are expected; not a collision without geometric join/elevation analysis.
    approach_hits.append({'hub_id':p['hub_id'],'facility_id':b['facility_id'],'edge_id':e['id'],'endpoint_shared':b['node_id'] in (e['from'],e['to'])})
out={'scope':'Independent Hstrict 2D plan collision screen of selected ramp/stair corridors vs accepted additional facility footprint. Conservative rectangular +/-1.2m buffer; not final physical clearance nor actual ownership. Approach overlap may be intended connection; review elevations/turning geometry separately.','source_sha256':{q:hashlib.sha256((P/q).read_bytes()).hexdigest() for q in [A,F]},'passed_facility_count':len(usable),'path_facility_pair_checks':checks,'candidate_footprint_crossings':collisions,'facility_pair_overlap':facility_pairs,'approach_crossings':approach_hits,'disposition':'If crossing exists, combined layout needs reroute/exclusion before conditional result may be interpreted as physical. If zero, only this 2D screen passed.'}
# independent primitive controls, including crossing and tangency
assert clip((-2,0),(2,0),[-1,-1,1,1]) and not clip((-2,2),(2,2),[-1,-1,1,1])
assert clip((-2,1),(2,1),[-1,-1,1,1]) and not clip((2,2),(3,3),[-1,-1,1,1])
(P/'w124-root/combined-clearance-audit.json').write_text(json.dumps(out,indent=2)+'\n')
print({k:v for k,v in out.items() if k not in ['source_sha256','approach_crossings','scope']})
print('approach_hits',len(approach_hits),'not_shared',sum(not x['endpoint_shared'] for x in approach_hits))
