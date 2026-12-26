from pathlib import Path
import json,math,hashlib,collections
P=Path(__file__).resolve().parent;d=json.load(open(P/'facility-candidates.json'));b=json.load(open(P/'facility-baseline.json'))
a=json.load(open(P.parent/'w123-transport/additional-Hstrict-summary.json')); p=json.load(open(P.parent/'w124-access/network-candidate.json'))
old={(h['hub_id'],r['id']):r for h in a for r in h['facility_allocations'] if '@' in r['id']}
def clip(a,b,bb):
 lo=0.;hi=1.
 for v,w,mn,mx in zip(a[:2],b[:2],bb[:2],bb[2:]):
  delta=w-v
  if abs(delta)<1e-12:
   if v<mn or v>mx:return False
  else:
   x,y=sorted(((mn-v)/delta,(mx-v)/delta));lo=max(lo,x);hi=min(hi,y)
   if lo>hi:return False
 return True
def ov(a,b):return min(a[2],b[2])-max(a[0],b[0])>1e-7 and min(a[3],b[3])-max(a[1],b[1])>1e-7
def bbox_room(r): return [r['x_m'],r['y_m'],r['x_m']+r['w_m'],r['y_m']+r['d_m']]
hits=0;roompairs=0;records=[]
for r in d['facilities']:
 key=(r['hub_id'],r['facility_id']);o=old[key];lay=r['layout'];c=r['conditional_capacity'];req=r['service_requirements'];w,l=lay['width_m'],lay['length_m']
 assert r['node_id']==o['node'] and [r['original_budget']['persons_h'],r['original_budget']['concurrent']]==[o['persons_h'],o['concurrent']]
 assert r['operating_capacity_verified']==False and r['actual_certified_capacity'] is None and sum(req['staff_by_role'].values())==req['staff_required_simultaneous']
 assert c['persons_h']<=o['persons_h'] and c['concurrent']<=o['concurrent']
 assert lay['corridor_clear_m']>=1.8 and lay['door_clear_m']>=1.2 and lay['room_door_clear_m']>=.9
 sp=next(q for q in lay['rooms'] if q['name']=='spine');rbox=bbox_room(sp);adjacent=0
 for i,x in enumerate(lay['rooms']):
  bx=bbox_room(x)
  assert bx[0]>=-l/2-1e-7 and bx[1]>=-w/2-1e-7 and bx[2]<=l/2+1e-7 and bx[3]<=w/2+1e-7
  for y in lay['rooms'][i+1:]:
   roompairs+=1;assert not ov(bx,bbox_room(y))
  if x!=sp:
   assert abs(bx[3]-rbox[1])<1e-6 or abs(bx[1]-rbox[3])<1e-6
   adjacent+=1
 if r['pass']:
  pl=r['placement'];assert pl['max_cut_m']<=1.5 and pl['max_fill_m']<=1.5 and pl['approach_max_abs_formation_m']<=1.5
  prof=pl['approach_profile_distance_height_m']; assert abs(prof[-1][0]-pl['approach_from_node_m'])<1e-6 and abs(prof[-1][1]-pl['floor_z_m'])<1e-6
  for (x,z),(xx,zz) in zip(prof,prof[1:]):
   assert xx>x
   if abs(zz-z)<1e-7:assert xx-x>=1.5-1e-7
   else:assert abs(zz-z)<=.75+1e-7 and abs((zz-z)/(xx-x))<=1/12+1e-9
  box=pl['bbox_m']; box=[box[0]-1.2,box[1]-1.2,box[2]+1.2,box[3]+1.2]
  paths=next(q['added_edges'] for q in p['pilots'] if q['hub_id']==r['hub_id'] and q['terrain']=='Hstrict')
  for e in paths:
   if not e['geometry_pass']:continue
   hits+=1;assert not any(clip(a,b,box) for a,b in zip(e['points_xyz_m'],e['points_xyz_m'][1:]))
 else:assert c=={'concurrent':0,'persons_h':0} and r['placement'] is None
 records.append({'hub_id':r['hub_id'],'facility_id':r['facility_id'],'geometry_pass':r['pass'],'all_room_adjacencies_to_spine':adjacent,'rooms':len(lay['rooms'])})
assert len(records)==17 and len(old)==17
f=[r for r in d['facilities'] if r['pass']];pairs=0
for i,x in enumerate(f):
 for y in f[i+1:]:
  if x['hub_id']==y['hub_id']:
   pairs+=1;assert not ov(x['placement']['bbox_m'],y['placement']['bbox_m'])
out={'status':'all tested geometry/contract invariants pass; does not certify inaccessible routes, structures, actual staff or utilities','room_pair_checks':roompairs,'ramp_stair_footprint_pair_checks':hits,'facility_pair_checks':pairs,'accepted':len(f),'rejected':17-len(f),'records':records,'source_sha256':hashlib.sha256((P/'facility-candidates.json').read_bytes()).hexdigest()}
(P/'audit.json').write_text(json.dumps(out,indent=2));print({k:v for k,v in out.items() if k!='records'})
