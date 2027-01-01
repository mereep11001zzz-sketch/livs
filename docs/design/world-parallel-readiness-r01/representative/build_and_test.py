"""LIVS design-only candidate household fixture geometry + transaction checks. No engine."""
import csv, json, hashlib, math, itertools, collections, copy
from pathlib import Path
P=Path(__file__).resolve().parent
S=P/'source'; D=lambda p:json.loads((S/p).read_text())
def rows(p,sep='\t'): return list(csv.DictReader((S/p).open(),delimiter=sep))
def write(n,obj): (P/n).write_text(json.dumps(obj,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
def rnd(v): return round(v,8)
def digest(obj): return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
EPS=1e-7
district=D('source/district.json'); fixtures=D('source/fixtures.json'); designs=D('w132-design.json')
original=next(r for r in rows('furniture-placement.tsv') if r['layout_row']=='D-HOME:F1:living_kitchen:item-02')
alt0=next(r for r in district['ordinary_home_alternative']['rooms'] if r['name']=='living_kitchen')
people=rows('person-input.tsv'); plans=rows('plan-input.tsv')
breakfast=D('source/prior/breakfast.json')
profiles={r['id']:{k:(v if k=='id' else float(v)) for k,v in r.items()} for r in rows('w132-profiles.csv',',')}
# Child separate W133 hypothetical envelope copied, not a measurement of Mio.
profiles['C10-hypothetical']=dict(id='C10-hypothetical',height=1.33,mass=32.,shoulder_width=.31,hip_width=.29,popliteal=.30,buttock_knee_length=.39,thigh_thickness=.10,shoulder_h=1.05,arm_reach=.42,hand_aperture=.05,foot_length=.20,foot_width=.08,carry_limit_kg=3,step_lift_limit_m=.12)
shoulders={'P1700':.58,'P1800':.63,'H1500':.51,'H1950':.68,'Hwide':.59,'Hshortreach':.61,'C10-hypothetical':.44}
CHECKS=[]
def test(id, actual, expected, measured=None):
 CHECKS.append(dict(id=id,actual=actual,expected=expected,pass_=actual==expected,measured=measured)); assert actual==expected,(id,actual,expected,measured)
def contains(a,b):return all(a[i]<=b[i]+EPS and a[i+2]>=b[i+2]-EPS for i in range(2))
def hit(a,b):return all(min(a[i+2],b[i+2])-max(a[i],b[i])>EPS for i in range(2))
def box3(o,s):return [*o,*[rnd(x+y) for x,y in zip(o,s)]]
def overlap3(a,b): return all(min(a[i+3],b[i+3])-max(a[i],b[i])>EPS for i in range(3))
def contact(a,b):
 d=[min(a[i+3],b[i+3])-max(a[i],b[i]) for i in range(3)]
 return any(abs(d[i])<=EPS and all(d[j]>EPS for j in range(3) if j!=i) for i in range(3))
def footprint(b):return [b[0],b[2],b[3],b[5]]
def shift(b,d):return [rnd(b[0]+d[0]),rnd(b[1]+d[1]),rnd(b[2]+d[0]),rnd(b[3]+d[1])]
def union(a,b):return [min(a[0],b[0]),min(a[1],b[1]),max(a[2],b[2]),max(a[3],b[3])]
def part(id,o,s,supports,material='wood'):
 return {'part_id':id,'local_xyz_m':o,'size_xyz_m':s,'local_box':box3(o,s),'supports':supports,'material':material,
         'nominal_mass_kg':rnd(math.prod(s)*fixtures['materials'][material]['density_kg_m3']),'role':'candidate envelope; fasteners not engineered'}
def table(h):
 leg=[part(f'leg-{i}',[x,y,0],[.06,.06,h-.04],['GROUND']) for i,(x,y) in enumerate(itertools.product([.10,1.24],[.10,.64]))]
 return leg+[part('top',[0,0,h-.04],[1.4,.8,.04],[x['part_id'] for x in leg])]
def chair(w,d,h):
 # usable seat plane measured to rear plane, distinct from outer depth with 50mm back structure.
 leg=[part(f'leg-{i}',[x,y,0],[.04,.04,h-.04],['GROUND']) for i,(x,y) in enumerate(itertools.product([0,w-.04],[.02,d-.06]))]
 seat=part('seat',[0,0,h-.04],[w,d,.04],[x['part_id'] for x in leg])
 rail=part('rear-rail',[.04,d-.03,h-.08],[w-.08,.08,.04],['leg-1','leg-3','seat'])
 posts=[part(f'back-post-{i}',[x,d+.005,h-.04],[.04,.04,.44],['rear-rail']) for i,x in enumerate([.06,w-.10])]
 panel=part('back-middle',[.10,d+.005,h+.20],[w-.20,.04,.20],[x['part_id'] for x in posts])
 return leg+[seat,rail]+posts+[panel]
def validate_parts(parts):
 ids={p['part_id']:p for p in parts}; grounded={p['part_id'] for p in parts if 'GROUND' in p['supports'] and abs(p['local_box'][2])<EPS}
 bad_ground=[p['part_id'] for p in parts if 'GROUND' in p['supports'] and abs(p['local_box'][2])>=EPS]
 bad_overlap=[(a['part_id'],b['part_id']) for a,b in itertools.combinations(parts,2) if overlap3(a['local_box'],b['local_box'])]
 bad_support=[(p['part_id'],s) for p in parts for s in p['supports'] if s!='GROUND' and (s not in ids or not contact(p['local_box'],ids[s]['local_box']))]
 # Directed ground closure. Every member must be traceable via a touching support, not strength.
 while True:
  nextset=grounded|{p['part_id'] for p in parts if any(s in grounded and contact(p['local_box'],ids[s]['local_box']) for s in p['supports'] if s in ids)}
  if nextset==grounded:break
  grounded=nextset
 mass=sum(p['nominal_mass_kg'] for p in parts)
 center=[rnd(sum((p['local_box'][i]+p['local_box'][i+3])*.5*p['nominal_mass_kg'] for p in parts)/mass) for i in range(3)]
 feet=[p['local_box'] for p in parts if 'GROUND' in p['supports']]
 support=[min(b[0] for b in feet),min(b[1] for b in feet),max(b[3] for b in feet),max(b[4] for b in feet)]
 projected= support[0]<=center[0]<=support[2] and support[1]<=center[1]<=support[3]
 return {'component_count':len(parts),'bad_ground':bad_ground,'positive_volume_overlaps':bad_overlap,'invalid_support_faces':bad_support,'unconnected':sorted(set(ids)-grounded),'nominal_mass_kg':rnd(mass),'nominal_center_local_xyz_m':center,'own_mass_projection_within_floor_support_aabb':projected,'geometry_valid':not(bad_ground or bad_overlap or bad_support or set(ids)-grounded) and projected}
def local_mapping(o,u,b,parts):
 # local (u, back, up) -> district (X,Y,Z), orientation explicit (not implicit yaw).
 out=[]
 for p in parts:
  a=p['local_box']; pts=[[o[0]+u[0]*x+b[0]*y,o[1]+z,o[2]+u[1]*x+b[1]*y] for x,y,z in itertools.product(*[(a[i],a[i+3]) for i in range(3)])]
  out.append(dict(p,world_box_XYZ_m=[rnd(min(v[i] for v in pts)) for i in range(3)]+[rnd(max(v[i] for v in pts)) for i in range(3)]))
 return out
def world_bbox(parts):return [min(x['world_box_XYZ_m'][i] for x in parts) for i in range(3)]+[max(x['world_box_XYZ_m'][i+3] for x in parts) for i in range(3)]
def table_transform(bbox,h):
 x0,z0,x1,z1=bbox
 if abs((x1-x0)-1.4)<EPS: return local_mapping([x0,0,z0],[1,0],[0,1],table(h))
 return local_mapping([x1,0,z0],[0,1],[-1,0],table(h))
def chair_transform(settings,seat,parts):
 b=settings['fixture_bbox']; ori=seat['orientation']
 if ori=='east':o=[b[2],0,b[1]];u=[0,1];back=[-1,0]
 elif ori=='west':o=[b[0],0,b[3]];u=[0,-1];back=[1,0]
 else:o=[b[0],0,b[1]];u=[1,0];back=[0,1]
 return local_mapping(o,u,back,parts)
def fit(p,s,h):
 # All thresholds are prior W133 design candidate, NOT human measured.
 vals={'width':p['hip_width']+.05<=s['width']+EPS,'load':p['mass']<=s['capacity'],
       'foot_support':abs(s['seat']-s['footrest']-(p['popliteal']+.015))<=.05+EPS,
       'seat_depth':p['buttock_knee_length']-s['depth']>=.03-EPS,
       'thigh':s['seat']+p['thigh_thickness']+.02<=h-.04+EPS,
       'reach':math.hypot(s['depth']*.5+.22,h-(s['seat']+shoulders[p['id']]))<=p['arm_reach']+EPS}
 return [k for k,v in vals.items() if not v]
def route(room,door_center,door_width,obstacles,goal,width,axis='z',grid=.025):
 # Full swept square, only axial segments. Grid edge is safe because inflated obstacles
 # are axis-aligned. We test both endpoints AND midsegment and segment AABB; no diagonal.
 if width>door_width+EPS:return False,None,'opening_width'
 half=width/2
 inner=[room[0]+half,room[1]+half,room[2]-half,room[3]-half]
 def ok_point(pt):
  x,z=pt
  if not(inner[0]-EPS<=x<=inner[2]+EPS and inner[1]-EPS<=z<=inner[3]+EPS):return False
  return not any(hit([x-half,z-half,x+half,z+half],o) for o in obstacles)
 def sweep_ok(a,b):
  rect=[min(a[0],b[0])-half,min(a[1],b[1])-half,max(a[0],b[0])+half,max(a[1],b[1])+half]
  return contains(room,rect) and not any(hit(rect,o) for o in obstacles)
 # Start immediately inside clear portal; plan route with exact goal plus offset tolerance 25mm.
 start=[door_center[0],inner[1]+.01] if axis=='z' else [inner[0]+.01,door_center[1]]
 # Small 0.01 clearance beyond swept seat side is in goal; not actual body pose.
 if not ok_point(start):return False,None,'start_blocked'
 if not ok_point(goal):return False,None,'goal_blocked'
 def idx(pt):return (round((pt[0]-inner[0])/grid),round((pt[1]-inner[1])/grid))
 def coord(a):return [inner[0]+a[0]*grid,inner[1]+a[1]*grid]
 # Connect exact start/goal to grid through two orthogonal swept legs.
 def connect(p,a):
  q=coord(a)
  return any(ok_point(k) and sweep_ok(p,k) and sweep_ok(k,q) for k in [[p[0],q[1]],[q[0],p[1]]])
 def neighbors(pt): 
  i,j=idx(pt);return [(i+di,j+dj) for di in (-1,0,1) for dj in (-1,0,1) if ok_point(coord((i+di,j+dj))) and connect(pt,(i+di,j+dj))]
 starts=neighbors(start);goals=set(neighbors(goal))
 if not starts or not goals:return False,None,'grid_connector'
 parents={x:None for x in starts};queue=collections.deque(starts);target=None
 while queue:
  v=queue.popleft()
  if v in goals:target=v;break
  for di,dj in ((1,0),(-1,0),(0,1),(0,-1)):
   k=v[0]+di,v[1]+dj
   if k not in parents and ok_point(coord(k)) and sweep_ok(coord(v),coord(k)):
    parents[k]=v;queue.append(k)
 if target is None:return False,None,'no_route'
 path=[]
 while target is not None:path.append(coord(target));target=parents[target]
 path.reverse()
 # exact endpoint connectors retained as separate points (possibly same position).
 def legs(a,b):
  for k in ([a[0],b[1]],[b[0],a[1]]):
   if ok_point(k) and sweep_ok(a,k) and sweep_ok(k,b):return [a,k,b]
  raise AssertionError('path connector')
 path=legs(start,path[0])[:-1]+path+legs(path[-1],goal)[1:]
 assert all(sweep_ok(a,b) for a,b in zip(path,path[1:])); assert all(abs(a[0]-b[0])<=EPS or abs(a[1]-b[1])<=EPS for a,b in zip(path,path[1:]))
 return True,[[rnd(v) for v in q] for q in path],'found'
def goal_for(pulled,side,width):
 x0,z0,x1,z1=pulled;h=width/2
 return [(x0+x1)/2,z0-h-.012] if side=='south' else [x1+h+.012,(z0+z1)/2]
# Reuse source fixture original footprint and compare actual adopted configuration vs new candidate.
orig_bbox=json.loads(original['bbox_xz']);stock=table_transform(orig_bbox,.75)
test('G-ORIGINAL-EXTENT',footprint(world_bbox(stock)),orig_bbox)
test('G-ORIGINAL-ONE-CHAIR',sum(1 for r in rows('furniture-placement.tsv') if r['room_id']==original['room_id'] and r['kind']=='chair'),1)
table_a0=next(x for x in alt0['furn'] if x['type']=='table')['bbox'];test('G-ALT-W131-UNALTERED',table_a0,[30.1,115.05,31.5,115.85])
test('G-W132-A-MOVE-NOT-SAME',designs['dining_candidates'][0]['table_bbox']==table_a0,False)
cases=[]
for design in designs['dining_candidates']:
 tag=design['tag']; prior=next(x for x in breakfast['rows'] if x['layout']==tag and x['mode']=='adaptive')
 test(tag+'-prior-group',prior['conditional_group_fit'],True)
 tbl=table_transform(design['table_bbox'],.70); tv=validate_parts(table(.70));test(tag+'-table-support-geometry',tv['geometry_valid'],True,tv)
 tablelegs=[footprint(p['world_box_XYZ_m']) for p in tbl if p['part_id'].startswith('leg-')]
 seatlist=[]
 for sd,assign in zip(design['chairs'],prior['assignments']):
  assert sd['seat_id']==assign['seat_id']; st=assign['settings']; p=profiles[assign['hypothetical_profile_id']]
  cp=chair(st['width'],st['depth'],st['seat']); cv=validate_parts(cp)
  test(sd['seat_id']+'-chair-ground-contact',cv['geometry_valid'],True,cv)
  world=chair_transform(st,sd,cp); outer=footprint(world_bbox(world)); pulled=shift(outer,sd['pull_delta_XZ']);sweep=union(outer,pulled)
  # The physical footprint uses actual part extents, extending rear of previous W133 usable depth.
  test(sd['seat_id']+'-outer-includes-usable',contains(outer,st['fixture_bbox']),True,outer)
  test(sd['seat_id']+'-room-sweep',contains(design['room_bbox'],sweep),True,sweep)
  test(sd['seat_id']+'-table-sweep',hit(sweep,design['table_bbox']),False)
  test(sd['seat_id']+'-kitchen-sweep',hit(sweep,design['kitchen_bbox']),False)
  test(sd['seat_id']+'-knees-leg-hit',any(hit(st['knee'],l) for l in tablelegs),False)
  test(sd['seat_id']+'-hypothetical-fit',fit(p,st,.70),[])
  footrest=None
  if st['footrest']>0:
   # independent floor foot support candidate under table; anchored to front of north-facing seat.
   # local width .34m and depth .20m; actual foot contact / transfer not verified.
   center=(st['fixture_bbox'][0]+st['fixture_bbox'][2])/2
   edge=st['fixture_bbox'][1]; h=st['footrest']
   footrest=[rnd(center-.17),0,rnd(edge-.20),rnd(center+.17),h,edge]
   test(sd['seat_id']+'-footrest-ground',footrest[1],0)
   test(sd['seat_id']+'-footrest-leg-hit',any(hit(footprint(footrest),l) for l in tablelegs),False)
  seatlist.append(dict(seat_id=sd['seat_id'],entity_id='cand:'+sd['seat_id']+':R01',candidate_type='FX16-seat-adjust-R01',reference_actor=assign['actor_id'],hypothetical_profile_id=p['id'],settings=st,world_parts=world,outer_bbox_xz=outer,actual_pulled_bbox_xz=pulled,sweep_xz=sweep,geometry=cv,footrest_box_XYZ_m=footrest,orientation=sd['orientation'],approach_side=sd['approach_side']))
 for a,b in itertools.combinations(seatlist,2):
  test(a['seat_id']+'+ '+b['seat_id']+'-chair-sweeps',hit(a['sweep_xz'],b['sweep_xz']),False)
  test(a['seat_id']+'+ '+b['seat_id']+'-knee-sweeps',hit(a['settings']['knee'],b['settings']['knee']),False)
 obs=[design['table_bbox'],design['kitchen_bbox']]+[s['actual_pulled_bbox_xz'] for s in seatlist]
 routes=[]
 for seat in seatlist:
  prof=profiles[seat['hypothetical_profile_id']]; width=prof['shoulder_width']+.08
  goal=goal_for(seat['actual_pulled_bbox_xz'],seat['approach_side'],width)
  axis='z' if tag=='A-alt78' else 'x'
  found,path,reason=route(design['room_bbox'],design['door_center'],.90,obs,goal,width,axis)
  test(seat['seat_id']+'-empty-pulled-access',found,True,reason)
  # containment of path segments verified in route(), no simultaneous occupants.
  routes.append(dict(seat_id=seat['seat_id'],width_m=width,route_found=found,reason=reason,path_xz_m=path,length_m=rnd(sum(math.dist(a,b) for a,b in zip(path,path[1:])))))
  found2,_,r2=route(design['room_bbox'],design['door_center'],.90,obs,goal,.95,axis)
  test(seat['seat_id']+'-oversize-door',r2,'opening_width')
 # Matched negative: put same-width obstacle across actual entry goal only.
 seat=seatlist[0];w=profiles[seat['hypothetical_profile_id']]['shoulder_width']+.08; goal=goal_for(seat['actual_pulled_bbox_xz'],seat['approach_side'],w)
 blocked=[goal[0]-.1,goal[1]-.1,goal[0]+.1,goal[1]+.1]
 found3,_,r3=route(design['room_bbox'],design['door_center'],.90,obs+[blocked],goal,w,'z' if tag=='A-alt78' else 'x')
 test(tag+'-blocked-approach',r3,'goal_blocked')
 # Actual body fit is never asserted. Fixture geometry + synthetic suitability only.
 cases.append(dict(variant_id=tag,source_room_bbox_xz=design['room_bbox'],source_table_bbox=design['table_bbox'],source_kitchen_bbox=design['kitchen_bbox'],source_door_center=design['door_center'],table_entity_id='cand:'+tag+':table-R01',candidate_type='FX16-R01',table_height_m=.7,table_parts=tbl,table_geometry=tv,seats=seatlist,routes=routes,actual_body_pose_verified=False,actual_structural_strength_verified=False))
# Distinguish candidate static component contact from a matched failed part.
bad=table(.70);bad[0]=part('leg-0',[.1,.1,.01],[.06,.06,.65],['GROUND'])
test('G-FLOATING-LEG',validate_parts(bad)['geometry_valid'],False,validate_parts(bad))
bad2=table(.70);bad2[0]=part('leg-0',[.1,.1,0],[.06,.06,.64],['GROUND'])
test('G-LEG-TOP-GAP',validate_parts(bad2)['geometry_valid'],False,validate_parts(bad2))
# W133 fixed chair/height is a matched contrast for same child, not actual child anatomy.
fixed=dict(width=.52,depth=.55,seat=.45,footrest=0.,capacity=120)
test('FIT-FIXED-CHILD-FAILS','seat_depth' in fit(profiles['C10-hypothetical'],fixed,.75),True,fit(profiles['C10-hypothetical'],fixed,.75))
# 30mm margin exact synthetic boundary W133 J6.
for n,e in [(379,False),(380,True),(390,True)]:
 test('J6-'+str(n),n-350>=30,e)
write('candidate-input.json',dict(stage='design_only_not_adopted',source_frame=district['frame'],original_W131=dict(table_layout_row=original['layout_row'],bbox=orig_bbox,height=.75,stock_candidate_parts=stock,chair_count=1),source_ALT78_W131_table=table_a0,W132_variant_delta=[rnd(designs['dining_candidates'][0]['table_bbox'][i]-table_a0[i]) for i in range(4)],profiles=profiles,variants=cases,material_assumptions=fixtures['materials']['wood'],physics_limits='box contact and own mass projected support only. Actual fasteners, loads, movement, pose and finish unverified.'))
# Isolated synthetic state ledger. Uses original three actors, world time, count 3,
# no simulation changes to accepted initial state. Synthetic proof flag can never be an actual pose.
LIFE=D('source/life-fixture.json')
ACT=[x['actor_id'] for x in breakfast['rows'][1]['assignments']]; owner=LIFE['people'][0]['household_id']; world=LIFE['world_id'];branch=LIFE['branch_id']
PLAN={r['actor']:r for r in plans if r['action']=='meal' and r['requested_world_min']=='390'}
START=390*60_000_000; END=405*60_000_000
seat_ids={s['reference_actor']:s['seat_id'] for s in cases[0]['seats']}
assert len(PLAN)==3 and all(a in PLAN for a in ACT) and LIFE['initial']['home_ready']==3
lots={f'cand:ready-meal-{i+1}':owner for i in range(LIFE['initial']['home_ready'])}
actor_owner={a['id']:a['household_id'] for a in LIFE['people']}
# Immutable test-only witness registry/identity; not accepted as actual runtime evidence.
def synthetic_witness(actor,seat,lot,res):
 return 'test-only:'+digest(dict(world=world,branch=branch,variant='A-alt78',actor=actor,seat=seat,lot=lot,reservation_id=res,scope='synthetic_only'))
class Ledger:
 def __init__(self,lots_init=lots):
  self.state=dict(world=world,branch=branch,layout='A-alt78',version=0,seat_claims={},lot_claims={},reservations={},reservation_history={},used_reservation_ids=[],available_lots=copy.deepcopy(lots_init),consumed={},receipts={})
 def apply(self,req):
  s=self.state; rid=req['command_id']; reqhash=digest(req)
  if rid in s['receipts']:
   old=s['receipts'][rid]
   return old['result'] if old['requesthash']==reqhash else 'idempotency_conflict'
  if req['world']!=s['world'] or req['branch']!=s['branch']:return 'world_branch_mismatch'
  if req['layout']!=s['layout']:return 'layout_mismatch'
  if req['expected_version']!=s['version']:return 'version_conflict'
  actor=req['actor']; seat=req['seat']
  if actor_owner.get(actor)!=owner:return 'authority_denied'
  if actor not in PLAN or req.get('plan_id')!=PLAN[actor]['plan_row']:return 'plan_mismatch'
  res=req.get('reservation_id');op=req['op'];lot=req.get('lot')
  now=req['world_time_us']
  if op=='complete':
   if now<END:return 'completion_too_early'
   if now>END:return 'completion_too_late'
  elif not START<=now<END:return 'outside_interval'
  if op=='reserve':
   if seat not in seat_ids.values():return 'unknown_seat'
   if seat in s['seat_claims']:return 'seat_taken'
   if seat!=seat_ids[actor]:return 'seat_assignment_mismatch'
   existing=s['reservations'].get(actor)
   if existing and existing['status']!='cancelled':return 'actor_has_reservation'
   if not res or res in s['used_reservation_ids']:return 'reservation_id_conflict'
   if lot not in s['available_lots'] or s['available_lots'][lot]!=owner:return 'lot_unavailable'
   if lot in s['lot_claims']:return 'lot_taken'
   s['used_reservation_ids'].append(res)
   s['seat_claims'][seat]=actor;s['lot_claims'][lot]=actor;s['reservations'][actor]=dict(reservation_id=res,seat=seat,lot=lot,status='reserved',plan_id=req['plan_id'])
  elif op in ('complete','cancel'):
   rec=s['reservations'].get(actor)
   if not rec or rec['status']!='reserved' or rec['reservation_id']!=res or rec['seat']!=seat or rec['lot']!=lot:return 'reservation_mismatch'
   if op=='complete':
    if req.get('pose_evidence')!=synthetic_witness(actor,seat,lot,res):return 'pose_not_verified'
    if lot not in s['available_lots']:return 'lot_unavailable'
    del s['available_lots'][lot];s['consumed'][lot]=actor;rec['status']='synthetic_completed_no_body_effect'
   else: rec['status']='cancelled'
   s['reservation_history'][res]=copy.deepcopy(rec)
   del s['seat_claims'][seat];del s['lot_claims'][lot]
  else:return 'unsupported_operation'
  s['version']+=1;s['receipts'][rid]={'requesthash':reqhash,'result':'accepted_synthetic_only','version':s['version']}
  return 'accepted_synthetic_only'
def req(i,op,actor,ver,**kw):
 a=dict(command_id=i,op=op,actor=actor,world=world,branch=branch,layout='A-alt78',expected_version=ver,
 plan_id=PLAN.get(actor,{}).get('plan_row'),seat=seat_ids.get(actor,seat_ids[ACT[0]]),reservation_id='cand:reservation:'+actor,lot='cand:ready-meal-'+str(ACT.index(actor)+1 if actor in ACT else 1),world_time_us=START)
 if op=='complete':a['world_time_us']=END
 a.update(kw);return a
def with_witness(r):
 r['pose_evidence']=synthetic_witness(r['actor'],r['seat'],r['lot'],r['reservation_id']);return r
TX=[]
def opcase(l,id,r,expected):
 before=digest(l.state);result=l.apply(r);after=digest(l.state);test(id,result,expected)
 if expected!='accepted_synthetic_only':test(id+'-no-state-change',before==after,True)
 TX.append(dict(id=id,request=r,actual=result,expected=expected,before_sha256=before,after_sha256=after))
 return result
l=Ledger()
r0=req('cmd-r0','reserve',ACT[0],0)
opcase(l,'TX-RESERVE-AYA',r0,'accepted_synthetic_only')
test('TX-RESERVED-NO-FOOD-LOSS',len(l.state['available_lots']),3)
before=digest(l.state);opcase(l,'TX-REPLAY-IDENTICAL',r0,'accepted_synthetic_only');test('TX-REPLAY-SAME-STATE',digest(l.state),before)
opcase(l,'TX-REPLAY-CONFLICT',dict(r0,lot='cand:ready-meal-2'),'idempotency_conflict')
opcase(l,'TX-STALE',req('cmd-stale','reserve',ACT[1],0),'version_conflict')
opcase(l,'TX-WRONG-BRANCH',req('cmd-branch','reserve',ACT[1],1,branch='branch:other'),'world_branch_mismatch')
opcase(l,'TX-WRONG-WORLD',req('cmd-world','reserve',ACT[1],1,world='world:other'),'world_branch_mismatch')
opcase(l,'TX-WRONG-LAYOUT',req('cmd-layout','reserve',ACT[1],1,layout='B-full-test-room'),'layout_mismatch')
opcase(l,'TX-OUTSIDER',req('cmd-other','reserve','liv:w131-sora',1),'authority_denied')
opcase(l,'TX-SAME-SEAT',req('cmd-seat','reserve',ACT[1],1,seat=seat_ids[ACT[0]]),'seat_taken')
opcase(l,'TX-SAME-LOT',req('cmd-lot','reserve',ACT[1],1,lot='cand:ready-meal-1'),'lot_taken')
opcase(l,'TX-ACTOR-TWO-SEATS',req('cmd-otherseat','reserve',ACT[0],1,seat=seat_ids[ACT[1]],lot='cand:ready-meal-2'),'seat_assignment_mismatch')
opcase(l,'TX-BAD-LOT',req('cmd-badlot','reserve',ACT[1],1,lot='cand:nonexistent'),'lot_unavailable')
opcase(l,'TX-PRESTART',req('cmd-early','reserve',ACT[1],1,world_time_us=START-1),'outside_interval')
opcase(l,'TX-END-BOUNDARY',req('cmd-late','reserve',ACT[1],1,world_time_us=END),'outside_interval')
opcase(l,'TX-RESERVATION-ID-DUPLICATE',req('cmd-dup-res','reserve',ACT[1],1,reservation_id=r0['reservation_id']),'reservation_id_conflict')
opcase(l,'TX-RESERVE-REN',req('cmd-r1','reserve',ACT[1],1),'accepted_synthetic_only')
opcase(l,'TX-RESERVE-MIO',req('cmd-r2','reserve',ACT[2],2),'accepted_synthetic_only')
test('TX-THREE-SEATS',len(l.state['seat_claims']),3)
opcase(l,'TX-COMPLETE-BEFORE-END',with_witness(req('cmd-early-complete','complete',ACT[0],3,world_time_us=END-1)),'completion_too_early')
opcase(l,'TX-COMPLETE-AFTER-END',with_witness(req('cmd-late-complete','complete',ACT[0],3,world_time_us=END+1)),'completion_too_late')
badw=with_witness(req('cmd-bad-witness','complete',ACT[1],3));badw['pose_evidence']=synthetic_witness(ACT[0],seat_ids[ACT[0]],r0['lot'],r0['reservation_id'])
opcase(l,'TX-OTHER-ACTOR-WITNESS',badw,'pose_not_verified')
for i,a in enumerate(ACT):
 opcase(l,'TX-NO-POSE-'+str(i),req('cmd-no-pose-'+str(i),'complete',a,3+i),'pose_not_verified')
 opcase(l,'TX-COMPLETE-SYNTHETIC-'+str(i),with_witness(req('cmd-c-'+str(i),'complete',a,3+i)),'accepted_synthetic_only')
test('TX-CONSERVATION',len(l.state['available_lots'])+len(l.state['consumed']),3)
test('TX-EXACTLY-THREE-CONSUMED',len(l.state['consumed']),3)
test('TX-NO-ACTIVE-CLAIMS',len(l.state['seat_claims'])+len(l.state['lot_claims']),0)
opcase(l,'TX-REPEAT-COMPLETE',with_witness(req('cmd-repeat','complete',ACT[0],6)),'reservation_mismatch')
# Restore same serialized snapshot and matched retries.
restore=Ledger();restore.state=json.loads(json.dumps(l.state));test('TX-ROUNDTRIP-SAME-STATE',digest(restore.state),digest(l.state))
r=with_witness(req('cmd-c-0','complete',ACT[0],3));before=digest(restore.state)
opcase(restore,'TX-REOPEN-REPLAY',r,'accepted_synthetic_only');test('TX-REOPEN-NO-EFFECT',digest(restore.state),before)
c=Ledger();opcase(c,'TX-CANCEL-SETUP',r0,'accepted_synthetic_only');opcase(c,'TX-CANCEL',req('cmd-cancel','cancel',ACT[0],1),'accepted_synthetic_only');test('TX-CANCEL-KEEPS-LOT',len(c.state['available_lots']),3);test('TX-CANCEL-CLEARS-CLAIMS',len(c.state['seat_claims'])+len(c.state['lot_claims']),0)
opcase(c,'TX-CANCEL-REUSE-OLD-ID-REFUSED',req('cmd-re-reserve-old','reserve',ACT[0],2),'reservation_id_conflict')
opcase(c,'TX-CANCEL-NEW-RESERVE',req('cmd-re-reserve-new','reserve',ACT[0],2,reservation_id='cand:new-R01'),'accepted_synthetic_only')
test('TX-CANCEL-HISTORY-PRESERVED',c.state['reservation_history'][r0['reservation_id']]['status'],'cancelled')
d=Ledger({});opcase(d,'TX-NO-SUPPLY',r0,'lot_unavailable')
write('transaction-evidence.json',dict(scope='synthetic-only, no pose/consumption actually performed in game, no nutrition update',world_id=world,branch_id=branch,time_input_world_us=[START,END],source_plan_ids=[PLAN[a]['plan_row'] for a in ACT],source_ready_count=LIFE['initial']['home_ready'],scenario_log=TX,positive_terminal_state=l.state,cancel_state=c.state))
write('test-results.json',dict(scope='candidate 3D-box and empty-room swept-square, synthetic ledger only',check_count=len(CHECKS),pass_count=sum(x['pass_'] for x in CHECKS),failure_count=sum(not x['pass_'] for x in CHECKS),checks=CHECKS,actual_gap_closed=0,production_authorized=False))
print('PASS',len(CHECKS),'checks; gap closed=0, production=false')
