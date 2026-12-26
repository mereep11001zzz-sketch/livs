from pathlib import Path
import json,copy,math,hashlib,collections,itertools,numpy as np
P=Path(__file__).resolve().parent.parent
# Shared original sampling and SAT geometry primitives, without running historical builders.
exec(compile((P/'w124-access/build-access.py').read_text().split('out=[];summary=[]')[0],'w124','exec'))
exec(compile((P/'w125-root/joint-clearance.py').read_text().split('hits=[];pair_count=0')[0].split('def cross')[1].join(['def cross','']),'sat','exec'))
F=json.load(open(P/'w125-facilities/facility-candidates.json'))
polys=collections.defaultdict(list)
for f in F['facilities']:
 if f.get('geometry_screen_pass') and f.get('placement'):polys[f['hub_id']].append(f['placement']['polygon_m'])
source={k:json.load(open(P/'w125-access'/v)) for k,v in [('pruned','conflict-pruned-network.json'),('unpruned','compact-network.json')]}
def rect(a,v,x0,x1,y0,y1):
 n=np.array([-v[1],v[0]])
 return [(a+x*v+y*n).tolist() for x,y in [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]]
def checks(poly,z,s,buildings,limit):
 if any(poly_overlap(poly,b) for b in buildings):return 'building_overlap'
 p=np.array(poly);q=np.array([p[0]+i*(p[1]-p[0])+j*(p[3]-p[0]) for i in np.linspace(0,1,9) for j in np.linspace(0,1,9)])
 g,ok=s(q)
 if not np.all(ok) or abs(q).max()>600.00001:return 'native_or_district_boundary'
 if max(abs(z-g))>limit:return 'terminal_formation_limit'
 return None
def strip(a,b,half):
 a=np.array(a[:2]); b=np.array(b[:2]); d=np.linalg.norm(b-a)
 if d<1e-7:return None
 return rect(a,(b-a)/d,0,d,-half,half)
def normalize(a,b):return (b-a)/np.linalg.norm(b-a)
def bounds_conf(a,b):return min(p[0] for p in a)<max(p[0] for p in b)+1e-6 and min(p[0] for p in b)<max(p[0] for p in a)+1e-6 and min(p[1] for p in a)<max(p[1] for p in b)+1e-6 and min(p[1] for p in b)<max(p[1] for p in a)+1e-6
def hit(a,b):return a is not None and b is not None and bounds_conf(a,b) and poly_overlap(a,b)
def construct(e,s,buildings,other_nonlift,limit):
 a,b=np.array(e['points_xyz_m']);v=normalize(a[:2],b[:2]);D=np.linalg.norm(b[:2]-a[:2]); ident=e['id']; starts=[]
 # Separate reserved queue outside clear radial arm. Test both orientations jointly later.
 for k in [0,1]:
  q=a if k==0 else b;vv=v if k==0 else -v
  opts=[]
  for offset in [5.8,6.8]:
   for side in [1,-1]:
    dock=q.copy();dock[:2]+=offset*vv
    center=rect(q[:2],np.array([1.,0]),-1.2,1.2,-1.2,1.2)
    # corridor to inward docking door, nominal width 1.8m; extra door throat at dock face.
    path=rect(q[:2],vv,1.2,offset-1.6,-.9,.9)
    bay=rect(q[:2],vv,offset-1.6,offset+1.6,-1.5,1.5)
    # queue bay is adjacent to boarding platform, 3m2, and does not occupy 1.8m route.
    qu=rect(q[:2],vv,offset-3.6,offset-1.6, .9 if side==1 else -2.4,2.4 if side==1 else -.9)
    parts={'common_circulation':center,'transfer_arm':path,'dock':bay,'queue':qu}
    reason=next((r for poly in parts.values() if (r:=checks(poly,q[2],s,buildings,limit))),None)
    if reason:continue
    # Other existing ramps/paths can share center only; crossing dock/queue is not allowed.
    if any(hit(parts[name],rr) for name in ('dock','queue') for rr in other_nonlift):continue
    opts.append((dock,parts,offset,side))
  starts.append(opts)
 if not all(starts):return [],'no_terminal_pad'
 result=[]
 for A,B in itertools.product(*starts):
  da,pa,oa,sa=A;db,pb,ob,sb=B
  dd=np.linalg.norm(db[:2]-da[:2]);g=abs(db[2]-da[2])/dd
  if not .05<=g<=.45:continue
  shape,err=path_screen([da,db],s,1.5,limit)
  if err:continue
  # The exact W125 stair is kept, ending on original anchor and offset. Its direct endpoint connectors are
  # not assumed to be public or safe. Trimming and regenerating independent stairs is necessary.
  st=stair(dd,da[2],db[2])
  if st is None:continue
  for side in [-1,1]:
   off=side*3.5
   sp,pars=st; pts=transform([[x,y+off,z] for x,y,z in sp],da[:2],db[:2]);em,err=path_screen(pts,s,1.2,limit+0.5)
   if err:continue
   ca=[da.tolist(),pts[0]];cb=[db.tolist(),pts[-1]]
   if any(path_screen(i,s,1.2,limit+.5)[1] for i in (ca,cb)):continue
   emline=strip(pts[0],pts[-1],1.2);track=strip(da,db,1.5);conn=[strip(*c,1.2) for c in (ca,cb)]
   if any(hit(x,b) for x in [emline,track,*conn] for b in buildings+other_nonlift):continue
   r=copy.deepcopy(e);r['from']=e['from']+'__'+ident+'_A';r['to']=e['to']+'__'+ident+'_B';r['original_from']=e['from'];r['original_to']=e['to'];r['points_xyz_m']=[da.tolist(),db.tolist()];r.update(shape);r['max_segment_grade_pct']=g*100;r['station_rectangles_xy_m']=[pa['dock'],pb['dock']]
   tr=r['length_m']/1.25+8; cy=r['cycle'];cy.update(travel_seconds_one_way=tr,roundtrip_cycle_seconds=2*(tr+25),headway_seconds_per_direction=2*(tr+25),shared_persons_per_hour=16*3600/(2*(tr+25)));r['provisional_persons_per_hour']=cy['shared_persons_per_hour']
   r['parameters']['hypothetical_total_peak_power_kW']=1+(3080*9.81*1.25*g/math.sqrt(1+g*g)/.75/1000)
   r['parameters']['emergency_egress'].update(points_xyz_m=pts,parameters=pars,length_m=em['length_m']+7,side_offset_m=off,platform_connectors_xyz_m=[ca,cb],max_cut_m=em['max_cut_m'],max_fill_m=em['max_fill_m'],source_status='candidate corridor only; terminal-to-stair side egress, rescue and non-ambulatory evacuation unverified')
   result.append((r,[(e['from'],r['from'],a,da,pa),(e['to'],r['to'],b,db,pb)],[track,emline,*conn]))
 return result,'no_track_egress_layout' if not result else None
def solve(mode,limit):
 out=[]; summary=[]
 for p0 in source[mode]['pilots']:
  p=next(p for p in old['pilots'] if p['hub_id']==p0['hub_id']);terrain=p0['terrain'];h=p['hub_id'];s=sampler(p,terrain)
  fixed=[e for e in p0['added_edges'] if e['kind']!='inclined_lift']; lifts=[e for e in p0['added_edges'] if e['kind']=='inclined_lift']
  # physical source segments of pre-existing additions only; grid roads abstract, no physical lane footprints yet
  fixedstrips=[strip(a,b,e.get('footprint_halfwidth_m',1.2)) for e in fixed for a,b in zip(e['points_xyz_m'],e['points_xyz_m'][1:])];fixedstrips=[x for x in fixedstrips if x is not None]
  cand={};reject={}
  for e in lifts:
   opts,reason=construct(e,s,polys[h],fixedstrips,limit)
   cand[e['id']]=opts
   if reason:reject[e['id']]=reason
  picked=[]; terminal={}; allparts=[]; allstrips=[]
  # constrained endpoints first; multiple orientation permutations tested, no unchecked overlaps.
  for e in sorted(lifts,key=lambda e:(len(cand[e['id']]),e['id'])):
   for r,ds,strips in cand[e['id']]:
    sub=[(nid,n,poly) for nid,did,a,b,parts in ds for n,poly in parts.items() if n!='common_circulation']
    # common center intentionally shared, other dock, arms, queues cannot intersect. Any physical track or egress strip cannot overlap others.
    if any(hit(x,y) for nid,n,x in sub for oid,m,y in allparts):continue
    if any(hit(x,y) for x in strips for y in allstrips):continue
    if any(hit(x,y) for x in strips for _,_,y in allparts) or any(hit(x,y) for _,_,x in sub for y in allstrips):continue
    picked.append((r,ds,strips));allparts+=sub;allstrips+=strips;break
   else:
    reject.setdefault(e['id'],'shared_station_or_corridor_conflict')
  newnodes=[];added=copy.deepcopy(fixed)
  for r,ds,st in picked:
   added.append(r)
   for nid,did,a,b,parts in ds:
    # dock connector length to doorway + cabin traversed; dock center is modeled reference, not a free teleport
    newnodes.append({'id':did,'x_m':float(b[0]),'y_m':float(b[1]),'z_m':float(b[2]),'z_Hstrict_m':float(b[2]),'z_K5_m':float(b[2]),'terminal_id':nid,'role':'STATION_DOCK'})
    length=float(np.linalg.norm(a-b))
    added.append(dict(id=did+'__access',kind='path',**{'from':nid,'to':did},length_m=length,geometry_pass=True,stepfree_candidate=True,max_segment_grade_pct=0,planned_speed_m_s=1.0,provisional_persons_per_hour=360,points_xyz_m=[a.tolist(),b.tolist()],footprint_halfwidth_m=.9,geometry_class='station_connector_candidate',structure_verified=False,ground_verified=False,capacity_verified=False,ownership_verified=False,terminal_id=nid))
    t=terminal.setdefault(nid,dict(node_id=nid,common_circulation_polygon_xy_m=parts['common_circulation'],shared_passage_persons_per_hour=360,queue_spillover_allowed=False,docks=[]))
    t['docks'].append(dict(dock_node_id=did,lift_edge_id=r['id'],queue_capacity_persons=2,queue_area_m2=3,transfer_length_m=length,polygons_xy_m=parts))
  p1=copy.deepcopy(p0);p1.update(added_edges=added,new_nodes=newnodes,terminal_nodes=list(terminal.values()),rejected_lifts=reject,source_lifts=len(lifts))
  out.append(p1);summary.append(dict(hub_id=h,terrain=terrain,lifts_before=len(lifts),lifts_after=len(picked),terminals=len(terminal),shared_terminals=sum(len(t['docks'])>1 for t in terminal.values()),queue_slots=sum(2*len(t['docks']) for t in terminal.values()),rejections=dict(collections.Counter(reject.values()))))
 return dict(status='synthetic geometry only; stationary cabin/dock/queue and consecutive emergency prototypes; operational, construction, rescue, terrain DEM, street/utility rights not certified',source_sha256={f:digest(P/f) for f in ['w125-access/compact-network.json','w125-access/conflict-pruned-network.json','w125-root/joint-clearance.json','w125-facilities/facility-candidates.json','w123-terrain/pilot-network.json']},source_mode=mode,terrain_formation_limit_m=limit,pilots=out,summary=summary)
for mode in ['pruned','unpruned']:
 for limit in [1.5,3.0]:
  x=solve(mode,limit);path=P/'w126-access'/f'{mode}-{limit}.json';path.write_text(json.dumps(x,indent=2)+'\n'); print(mode,limit,x['summary'],flush=True)
