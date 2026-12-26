from pathlib import Path
import json,math,hashlib,heapq,collections,numpy as np
P=Path(__file__).resolve().parent.parent
# Reuse exact W124 terrain sampler and path geometry functions, but not its builder execution.
src=(P/'w124-access/build-access.py').read_text().split('out=[];summary=[]')[0]
exec(compile(src,'w124-access/build-access.py','exec'))
A=json.loads((P/'w124-access/network-candidate.json').read_text()); oldadd={(r['hub_id'],r['terrain']):r for r in A['pilots']}
F=json.loads((P/'w124-facilities/facility-candidates.json').read_text())
facpol=collections.defaultdict(list)
for q in F['facilities']:
 if q['placement'] is not None and q['pass']:
  facpol[q['hub_id']].append(np.asarray(q['placement']['polygon_m'],float))
# Exact polygon/axis-aligned corridor separating axes. Padding is a conservative additional corridor margin.
def box_collision(pts,polys,pad):
 pts=np.asarray(pts);box=np.array([[pts[:,0].min()-pad,pts[:,1].min()-pad],[pts[:,0].max()+pad,pts[:,1].max()+pad]])
 for poly in polys:
  if not (box[1,0]<poly[:,0].min() or box[0,0]>poly[:,0].max() or box[1,1]<poly[:,1].min() or box[0,1]>poly[:,1].max()):return True
 return False
def direct_ramp(d,z0,z1):
 dz=z1-z0;n=max(1,math.ceil(abs(dz)/.75));adv=(d-(n+1)*2)/n
 if adv<3 or abs(dz/n)/adv>.075:return None
 pts=[[0,0,z0]];x=0
 for j in range(n):
  x+=2;pts.append([x,0,z0+dz*j/n]);x+=adv;pts.append([x,0,z0+dz*(j+1)/n])
 pts.append([d,0,z1]);return pts,dict(run_count=n,max_rise_per_run_m=abs(dz/n),run_horizontal_m=adv,max_running_grade_pct=abs(dz/n)/adv*100,width_clear_m=1.8,landing_clear_size_m=[2,2],cross_slope_design_pct=0)
def station(a,z,s,pad=2.2):
 a=np.asarray(a);xy=np.array([[x,y] for x in np.linspace(-pad,pad,5) for y in np.linspace(-pad,pad,5)])+a
 g,ok=s(xy);return np.all(ok) and np.max(np.abs(xy))<=600+1e-6 and np.max(np.abs(z-g))<=1.5
def tripsets(p,terrain,es,mode):
 ns=[n['id'] for n in p['nodes']];adj=collections.defaultdict(set);k='_K5' if terrain=='K5' else ''
 for e in p['edges']:
  g=e['max_grade_K5_pct'] if terrain=='K5' else e['max_grade_Hstrict_pct']
  if e['geometry_class']=='district' and e['walk'+k+'_ok'] and (mode!='stepfree' or g<=5):
   adj[e['from']].add(e['to']);adj[e['to']].add(e['from'])
 for e in es:
  if mode=='stepfree' and e['kind']=='stairs':continue
  adj[e['from']].add(e['to']);adj[e['to']].add(e['from'])
 reachable={}
 for r in p['residential']:
  seen={r};q=[r]
  while q:
   for b in adj[q.pop()]-seen:seen.add(b);q.append(b)
  reachable[r]=seen
 h=p['hub_id'];out={}
 for e in dm[h]['trips']:
  if e['direction']!='outbound':continue
  r=e['origin'];role=e['destination'];dest=[role]+[q['additional_candidate_grid_node'] for q in at[(terrain,h)]['proposed_additional_roles'] if q['role']==role and r in q['residential_zones']]
  if any(v in reachable[r] for v in dest):out[e['trip_id']]=e['persons']
 return out
def select(p,terrain,cand,mode,selected=[]): # greedy route expansion, route objective weighted incremental works; then removal of redundant choices
 adj=collections.defaultdict(list);key='_K5' if terrain=='K5' else '';chosen={e['id']:e for e in selected}
 for e in p['edges']:
  g=e['max_grade_K5_pct'] if terrain=='K5' else e['max_grade_Hstrict_pct']
  if e['geometry_class']=='district' and e['walk'+key+'_ok'] and (mode!='stepfree' or g<=5):
   for a,b in [(e['from'],e['to']),(e['to'],e['from'])]:adj[a].append((b,e['length_m'],'',None))
 for e in cand:
  if mode=='stepfree' and e['kind']=='stairs':continue
  for a,b in [(e['from'],e['to']),(e['to'],e['from'])]:adj[a].append((b,e['length_m'],e['id'],e))
 def path(a,targets):
  heap=[(0,a)];dist={a:0};pred={}
  while heap:
   d,u=heapq.heappop(heap)
   if d!=dist[u]:continue
   if u in targets:
    res=[]
    while u!=a:
     v,e=pred[u];res.append(e);u=v
    return res
   for v,l,id,e in adj[u]:
    # Large infrastructure costs prioritized; compare alternatives, not construction budget.
    w=l+ (0 if not id or id in chosen else (500+3*l if e['kind']=='inclined_lift' else (350+2*l if e['kind']=='ramp' else 200+2*l)))
    q=d+w
    if q<dist.get(v,float('inf')):dist[v]=q;pred[v]=(u,e);heapq.heappush(heap,(q,v))
  return []
 h=p['hub_id'];groups=collections.Counter()
 for ep in dm[h]['trips']:
  if ep['direction']=='outbound':groups[(ep['origin'],ep['destination'])]+=ep['persons']
 for (r,role),ppl in sorted(groups.items(),key=lambda x:(-x[1],x[0])):
  dest=[role]+[q['additional_candidate_grid_node'] for q in at[(terrain,h)]['proposed_additional_roles'] if q['role']==role and r in q['residential_zones']]
  for e in path(r,set(dest)):
   if e is not None:chosen[e['id']]=e
 return list(chosen.values())
out=[];summ=[]
for p in old['pilots']:
 h=p['hub_id'];nd={n['id']:n for n in p['nodes']};ng={(round(n['x_m']),round(n['y_m'])):n for n in p['nodes'] if n['role'] not in ('ALT','ALT_ROUTE') and abs(n['x_m'])<600.1 and abs(n['y_m'])<600.1}
 e0={frozenset((e['from'],e['to'])):e for e in p['edges'] if e['geometry_class']=='district'}
 for terrain in ['K5','Hstrict']:
  zkey='z_K5_m' if terrain=='K5' else 'z_Hstrict_m';gkey='max_grade_K5_pct' if terrain=='K5' else 'max_grade_Hstrict_pct';s=sampler(p,terrain);cand=[];rejs=collections.Counter();base=oldadd[(h,terrain)]['added_edges']
  # Rather than copy long W124 ramps, test shorter straight ramps over a single existing district edge.
  if h in ('N18-U04','N21-U05','N25-U02'):
   for (x,y),a in sorted(ng.items()):
    ax=np.array([a['x_m'],a['y_m']]);za=a[zkey]
    for dx,dy in [(100,0),(0,100)]:
     for N in (1,2,3):
      b=ng.get((x+N*dx,y+N*dy))
      if b is None:continue
      chain=[ng.get((x+j*dx,y+j*dy)) for j in range(N+1)]
      if any(v is None for v in chain):continue
      links=[e0.get(frozenset((u['id'],v['id']))) for u,v in zip(chain,chain[1:])]
      if any(e is None for e in links):continue
      if max(e[gkey] for e in links)<=5:continue
      bx=np.array([b['x_m'],b['y_m']]);d=float(np.linalg.norm(bx-ax));zb=b[zkey];dz=abs(zb-za);grade=dz/d*100
      # Preserve same native cell for endpoints and intermediate land/geometry.
      if any(v['nearest_native_cell_id']!=p['center_native_cell_id'] for v in chain):continue
      if N==1:
       rr=direct_ramp(d,za,zb)
       if rr:
        pts,meta=rr;pts=transform(pts,ax,bx);chk,err=path_screen(pts,s,1.2,limit=1.5)
        if chk and not box_collision(np.array(pts)[:,:2],facpol[h],1.2):
         id=f'W125_{terrain}_{links[0]["id"]}_ramp'
         cand.append(dict(id=id,from_=a['id'],to=b['id'],kind='ramp',geometry_pass=True,stepfree_candidate=True,planned_speed_m_s=.9,provisional_persons_per_hour=450,max_segment_grade_pct=meta['max_running_grade_pct'],parameters=meta,points_xyz_m=pts,source_edge_ids=[links[0]['id']],footprint_halfwidth_m=1.2,**chk))
      # Inclined lift/short funicular candidate, straight constant-grade horizontal track; no macro edges.
      if grade<5 or grade>45 or dz>60 or d>300.1:rejs['lift_grade_span_rise']+=1;continue
      if not station(ax,za,s) or not station(bx,zb,s):rejs['station_terrain']+=1;continue
      pts=[[*ax,za],[*bx,zb]];chk,err=path_screen(pts,s,1.5,limit=1.5)
      if chk is None:rejs['lift_'+err]+=1;continue
      # Egress on separate parallel hillside stairway: 3.5m lateral offset and real same native cell clearance.
      direction=(bx-ax)/d;normal=np.array([-direction[1],direction[0]]);escape=None
      for side in (1,-1):
       off=normal*3.5*side
       sta=stair(d,za,zb)
       if sta is None:continue
       spp,sm=sta;spts=transform(spp,ax+off,bx+off);sp,err=path_screen(spts,s,1.2,limit=2)
       # connectors from platform to evacuation stair; at grade <=12% or stair, no level exit claim if steep
       c1,er=path_screen([[*ax,za],[*(ax+off),za]],s,1.2,limit=1.5)
       c2,er=path_screen([[*bx,zb],[*(bx+off),zb]],s,1.2,limit=1.5)
       if sp and c1 and c2 and not box_collision(np.array(spts)[:,:2],facpol[h],1.2):
        escape=dict(points_xyz_m=spts,parameters=sm,length_m=sp['length_m']+c1['length_m']+c2['length_m'],footprint_halfwidth_m=1.2,side_offset_m=side*3.5,platform_connectors_xyz_m=[[[*ax,za],[*(ax+off),za]],[[*bx,zb],[*(bx+off),zb]]],max_cut_m=sp['max_cut_m'],max_fill_m=sp['max_fill_m'],stepfree=False,source_status='candidate only; rescue and non-ambulatory evacuation not verified')
        break
      if escape is None:rejs['emergency_stair_screen']+=1;continue
      if box_collision(np.array(pts)[:,:2],facpol[h],2.2):rejs['existing_facility_footprint']+=1;continue
      length=chk['length_m'];travel=length/1.25+8;dwell=25;roundtrip=2*(travel+dwell);seats=8;both=2*seats*3600/roundtrip;rise=dz;power=(2400+8*85)*9.81*1.25*(rise/length)/.75/1000+1.0
      id=f'W125_{terrain}_{links[0]["id"]}_{N}_lift'
      cand.append(dict(id=id,from_=a['id'],to=b['id'],kind='inclined_lift',geometry_pass=True,stepfree_candidate=True,planned_speed_m_s=1.25,provisional_persons_per_hour=both,max_segment_grade_pct=grade,points_xyz_m=pts,source_edge_ids=[e['id'] for e in links],footprint_halfwidth_m=1.5,**chk,station_rectangles_xy_m=[[[float(x) for x in a+np.array([i,j])] for i,j in [(-2.2,-2.2),(2.2,-2.2),(2.2,2.2),(-2.2,2.2)]] for a in (ax,bx)],parameters={'landing_clearance_m':[4.4,4.4],'cabin_clear_space_m':[2.2,1.6],'door_clear_m':1.0,'track_clear_width_m':3.0,'hypothetical_total_peak_power_kW':power,'rated_mass_kg_assumption':3080,'support_and_foundation_verified':False,'emergency_egress':escape},cycle={'single_cabin':True,'shared_two_direction_total':True,'cabin_persons':seats,'travel_seconds_one_way':travel,'dwell_seconds_each_terminal':dwell,'roundtrip_cycle_seconds':roundtrip,'headway_seconds_per_direction':roundtrip,'shared_persons_per_hour':both,'max_cruise_speed_m_s':1.25,'opening_minutes':[300,1380],'power_required':True,'power_loss_no_service':True}))
   # Retain W124 stairs only for walking if necessary; no long W124 ramps, compare separate base scenario.
   for e in base:
    if e['kind']=='stairs':cand.append(dict(e,from_=e['from'],stepfree_candidate=False))
  else:
   cand=[dict(e,from_=e['from'],stepfree_candidate=e['kind']=='ramp') for e in base]
  for e in cand:
   e['from']=e.pop('from_');e.update(geometry_class='synthetic_compact_district_'+e['kind'],structure_verified=False,ground_verified=False,ownership_verified=False,capacity_verified=False)
  chosen=select(p,terrain,cand,'stepfree');chosen=select(p,terrain,cand,'walk',chosen)
  # Remove any addition preserving exact trip identities in both classes. Baseline check independent of capacities.
  targets={m:tripsets(p,terrain,chosen,m) for m in ['walk','stepfree']}
  for e in sorted(chosen,key=lambda q:q['length_m'],reverse=True):
   tr=[u for u in chosen if u['id']!=e['id']]
   if all(tripsets(p,terrain,tr,m)==x for m,x in targets.items()):chosen=tr
  record=dict(hub_id=h,terrain=terrain,added_edges=chosen,new_nodes=[],replaces_W124_additions=True,old_W124_additions_retained_separate=True,candidate_counts=dict(collections.Counter(e['kind'] for e in cand)),rejections=dict(rejs))
  out.append(record);ss=dict(hub_id=h,terrain=terrain,old_W124_additions=len(base),old_W124_length_m=sum(e['length_m'] for e in base),compact_additions=len(chosen),compact_track_and_route_length_m=sum(e['length_m']for e in chosen),emergency_stair_length_m=sum(e.get('parameters',{}).get('emergency_egress',{}).get('length_m',0) for e in chosen),kinds=dict(collections.Counter(e['kind'] for e in chosen)),stepfree={k:sum(v.values()) for k,v in [('W123',tripsets(p,terrain,[],'stepfree')),('W124',tripsets(p,terrain,base,'stepfree')),('compact',targets['stepfree'])]},walk={k:sum(v.values()) for k,v in [('W123',tripsets(p,terrain,[],'walk')),('W124',tripsets(p,terrain,base,'walk')),('compact',targets['walk'])]})
  summ.append(ss);print(ss,flush=True)
doc=dict(status='geometry and operation hypothesis only; no actual lift construction, certified accessibility, staff, power supply or engineering capacity. W124 source kept, W123 original graph untouched. Candidate track plus separate emergency stairs require later safety and rescue design.',source_sha256={'W124_access':digest(P/'w124-access/network-candidate.json'),'W124_facilities':digest(P/'w124-facilities/facility-candidates.json'),'W123_network':digest(P/'w123-terrain/pilot-network.json'),'W123_demand':digest(P/'w123-demand/pilot-demand.json'),'W123_roles':digest(P/'w123-common/local-service-alternatives.json')},pilots=out,summary=summ)
(P/'w125-access/compact-network.json').write_text(json.dumps(doc,indent=2)+'\n')
