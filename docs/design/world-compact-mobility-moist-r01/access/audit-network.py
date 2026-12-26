import json,pathlib,math,hashlib,collections,gzip,numpy as np,sys
P=pathlib.Path(__file__).resolve().parent.parent;f=P/'w125-access/compact-network.json';A=json.loads(f.read_text());N={p['hub_id']:p for p in json.loads((P/'w123-terrain/pilot-network.json').read_text())['pilots']}
F=P/'w125-facilities/facility-candidates.json'
if F.exists():
 fc=json.loads(F.read_text());facpol=collections.defaultdict(list)
 for q in fc['facilities']:
  if q.get('pass') and q.get('placement'):facpol[q['hub_id']].append((q['facility_id'],np.asarray(q['placement']['polygon_m'],float)))
else:facpol=collections.defaultdict(list)
def rect(xy,pad):
 xy=np.asarray(xy);return [xy[:,0].min()-pad,xy[:,1].min()-pad,xy[:,0].max()+pad,xy[:,1].max()+pad]
def collide(a,b):
 return not(a[2]<b[0] or a[0]>b[2] or a[3]<b[1] or a[1]>b[3])
def check(e,ns,terrain,original):
 points=np.asarray(e['points_xyz_m']);dy=np.diff(points,axis=0);length=np.linalg.norm(dy,axis=1).sum();zkey='z_K5_m' if terrain=='K5' else 'z_Hstrict_m'
 for j,k in [(0,'from'),(-1,'to')]:
  v=ns[e[k]];assert np.linalg.norm(points[j]-[v['x_m'],v['y_m'],v[zkey]])<1e-5
 assert abs(e['length_m']-length)<1e-5
 assert not any(e[k] for k in ['structure_verified','ground_verified','ownership_verified','capacity_verified'])
 assert e['geometry_pass'] and e['stepfree_candidate']==(e['kind']!='stairs')
 ids=e.get('source_edge_ids',[e.get('source_edge_id')]);src=[original[i] for i in ids]; assert all(q['geometry_class']=='district' for q in src)
 nodes={q['from']for q in src}|{q['to']for q in src}; assert e['from'] in nodes and e['to'] in nodes
 bboxes=[rect(points[:,:2],e.get('footprint_halfwidth_m',1.2))]
 if e['kind']=='inclined_lift':
  cp=e['cycle'];assert cp['single_cabin'] and cp['shared_two_direction_total'] and cp['power_loss_no_service']
  assert abs(cp['roundtrip_cycle_seconds']-2*(cp['travel_seconds_one_way']+cp['dwell_seconds_each_terminal']))<1e-8
  assert abs(cp['shared_persons_per_hour']-cp['cabin_persons']*2*3600/cp['roundtrip_cycle_seconds'])<1e-8
  assert abs(e['provisional_persons_per_hour']-cp['shared_persons_per_hour'])<1e-8
  assert abs(cp['travel_seconds_one_way']-(e['length_m']/1.25+8))<1e-6
  assert e['parameters']['hypothetical_total_peak_power_kW']>0 and e['parameters']['emergency_egress']['stepfree']==False
  for q in e['station_rectangles_xy_m']:bboxes.append(rect(q,0))
  eg=e['parameters']['emergency_egress'];bboxes.append(rect(np.asarray(eg['points_xyz_m'])[:,:2],eg['footprint_halfwidth_m']))
  assert e['parameters']['support_and_foundation_verified']==False
 elif e['kind']=='ramp':
  h=np.linalg.norm(dy[:,:2],axis=1);assert max(np.abs(dy[:,2])/h)<=.075+1e-8
  assert max(np.abs(dy[:,2]))<=.75+1e-8
 else:assert not e['stepfree_candidate']
 return set(ids),nodes,bboxes
reviews=[];total_lifts=0
for r in A['pilots']:
 h=r['hub_id'];terrain=r['terrain'];n=N[h];ns={v['id']:v for v in n['nodes']};original={v['id']:v for v in n['edges']};checked=[];coll=[]
 for e in r['added_edges']:
  ids,nodes,boxes=check(e,ns,terrain,original)
  for fid,poly in facpol[h]:
   if any(collide(b,rect(poly,0)) for b in boxes):coll.append((e['id'],fid))
  checked.append((e,ids,nodes))
  if e['kind']=='inclined_lift':total_lifts+=1
 overlaps=[];junctions=[]
 for i,(e,x,nx) in enumerate(checked):
  for g,y,ny in checked[i+1:]:
   both=set([e['from'],e['to']])&set([g['from'],g['to']])
   if x&y or (nx&ny)-both:overlaps.append([e['id'],g['id'],sorted(x&y),sorted((nx&ny)-both)])
   if both and (e['kind']=='inclined_lift' or g['kind']=='inclined_lift'):junctions.append([e['id'],g['id'],sorted(both)])
 reviews.append(dict(hub_id=h,terrain=terrain,edges_checked=len(checked),shared_grid_corridor_or_interior_crossing=overlaps,shared_lift_junctions_require_layout=junctions,W125_facility_bbox_conflicts=coll))
raw=f.read_bytes();gz=gzip.compress(raw,mtime=0);(P/'w125-access/compact-network.json.gz').write_bytes(gz);assert gzip.decompress(gz)==raw
out={'status':'metric and cycle arithmetic checked; corridor intersections are explicitly unresolved if present; geometric candidate not built','network_sha256':hashlib.sha256(raw).hexdigest(),'gzip_sha256':hashlib.sha256(gz).hexdigest(),'W125_facility_input_sha256':hashlib.sha256(F.read_bytes()).hexdigest() if F.exists() else None,'lift_count':total_lifts,'review':reviews}
(P/'w125-access/audit.json').write_text(json.dumps(out,indent=2)+'\n')
print([(r['hub_id'],r['terrain'],r['edges_checked'],len(r['shared_grid_corridor_or_interior_crossing']),len(r['shared_lift_junctions_require_layout']),len(r['W125_facility_bbox_conflicts'])) for r in reviews])
