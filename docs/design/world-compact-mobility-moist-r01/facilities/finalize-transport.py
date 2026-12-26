from pathlib import Path
import sys,json,hashlib
P=Path(__file__).resolve().parent;R=P.parent;sys.path.insert(0,str(R/'w124-facilities'))
from build import clip
f=P/'facility-candidates-W124-reservation.json';a=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else R/'w125-access/compact-network.json'
d=json.load(open(f));A=json.load(open(a))
def sha(x):return hashlib.sha256(x.read_bytes()).hexdigest()
def ov(a,b):return min(a[2],b[2])-max(a[0],b[0])>1e-7 and min(a[3],b[3])-max(a[1],b[1])>1e-7
def box(ps):return [min(x[0] for x in ps),min(x[1] for x in ps),max(x[0] for x in ps),max(x[1] for x in ps)]
def hits(pts, bb, buf):
 b=[bb[0]-buf,bb[1]-buf,bb[2]+buf,bb[3]+buf]
 return any(clip(x,y,b) for x,y in zip(pts,pts[1:]))
checks=0;stationchecks=0;emchecks=0;cross=[];approach_hits=[]
for r in d['facilities']:
 if not r['pass']:continue
 p=next(q for q in A['pilots'] if q['hub_id']==r['hub_id'] and q['terrain']=='Hstrict')
 b=r['placement']['bbox_m']; ab=r['placement']['approach_bbox_m']
 for e in p['added_edges']:
  if not e.get('geometry_pass'):continue
  checks+=1;buf=e.get('footprint_halfwidth_m',1.2);pts=e.get('points_xyz_m',[])
  if hits(pts,b,buf):cross.append([r['hub_id'],r['facility_id'],e['id'],'track_or_ramp'])
  if hits(pts,ab,buf):approach_hits.append([r['hub_id'],r['facility_id'],e['id'],'track_or_ramp',r['node_id'] in (e['from'],e['to'])])
  for rect in e.get('station_rectangles_xy_m',[]):
   stationchecks+=1;bb=box(rect)
   if ov(b,bb):cross.append([r['hub_id'],r['facility_id'],e['id'],'station'])
  ep=e.get('parameters',{}).get('emergency_egress',{}).get('points_xyz_m',[])
  if ep:
   emchecks+=1
   if hits(ep,b,1.2):cross.append([r['hub_id'],r['facility_id'],e['id'],'emergency_stair'])
   if hits(ep,ab,1.2):approach_hits.append([r['hub_id'],r['facility_id'],e['id'],'emergency_stair',r['node_id'] in (e['from'],e['to'])])
result={'scope':'selected W125 Hstrict compact tracks/ramps/station rectangles and emergency stair buffer vs W125 facility footprint; approaches may touch station node; exact 3D junction/evacuation clearance unverified. W124 original surface reserve remains conservative for same-node placement.', 'facility_pair_checks':checks,'station_pair_checks':stationchecks,'emergency_stair_pair_checks':emchecks,'building_crossings':cross,'approach_hits':approach_hits,'approach_non_shared_endpoint_hits':sum(not q[-1] for q in approach_hits),'source_sha256':{'candidate_W124_reservation':sha(f),'W125_access':sha(a)}}
(P/('transport-clearance-pruned.json' if len(sys.argv)>1 else 'transport-clearance.json')).write_text(json.dumps(result,indent=2));print(result)
if not cross and len(sys.argv)==1:
 d['source_sha256']['W125_access']=sha(a);d['W125_compact_transport_reservation_status']='selected W125 footprint/station/emergency stairs no 2D crossing; approach junction design unknown'
 d['W125_transport_clearance']= {k:v for k,v in result.items() if k!='approach_hits'}
 (P/'facility-candidates.json').write_text(json.dumps(d,indent=2))
elif cross:print('NOT PUBLISHED: collision must resolve')
else:print('AUDIT ONLY, canonical source unchanged')
