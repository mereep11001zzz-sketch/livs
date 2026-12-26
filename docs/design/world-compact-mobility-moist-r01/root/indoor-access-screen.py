from pathlib import Path
import json,collections,math,hashlib
P=Path(__file__).resolve().parent.parent
def read(f):return json.loads((P/f).read_text())
F='w125-facilities/facility-candidates.json';D='w123-demand/pilot-demand.json';A='w123-common/local-service-alternatives.json'
f=read(F);d={r['hub_id']:r for r in read(D)['pilots']};a={(r['hub_id'],r['terrain']):r for r in read(A)['results']}
def split_count(n,weights):
 exact=[n*w/sum(weights) for w in weights];r=[int(x) for x in exact]
 for i in sorted(range(len(r)),key=lambda i:(-(exact[i]-r[i]),i))[:n-sum(r)]:r[i]+=1
 return r
def area(p):return abs(sum(x[0]*y[1]-y[0]*x[1] for x,y in zip(p,p[1:]+p[:1])))/2
rows=[]
for r in f['facilities']:
 l=r['layout']
 if 'floor_plans' not in l:continue
 h=r['hub_id'];fid=r['facility_id'];loc=r['node_id'];fl=l['floor_plans']
 assert len(fl)==l['floors']==3 and abs(area(r['placement']['polygon_m'])-l['footprint_area_m2'])<1e-6
 assert abs(l['gross_area_m2']-l['footprint_area_m2']*l['floors'])<1e-6
 slots=[p['desk_slots'] for p in fl];assert sum(slots)==l['physical_nominal_concurrent'] and sum(slots)>=r['concurrent']
 pair_count=0;core=fl[0]['vertical_cores']
 for floor in fl:
  assert abs(floor['z_offset_m']-floor['floor_index']*l['floor_to_floor_m'])<1e-9
  c=floor['vertical_cores'];assert abs(c['stairs_per_floor']*c['stair_riser_m']-l['floor_to_floor_m'])<1e-9
  for k in ['stairA_origin_xy_m','stairB_origin_xy_m','lift_shaft_m','lift_car_m']:
   assert all(abs(x-y)<1e-8 for x,y in zip(c[k],core[k]))
  rooms=floor['rooms']
  for i,x in enumerate(rooms):
   assert x['x_m']>=-l['length_m']/2-1e-7 and x['x_m']+x['w_m']<=l['length_m']/2+1e-7 and x['y_m']>=-l['width_m']/2-1e-7 and x['y_m']+x['d_m']<=l['width_m']/2+1e-7
   for y in rooms[i+1:]:
    pair_count+=1
    ovx=min(x['x_m']+x['w_m'],y['x_m']+y['w_m'])-max(x['x_m'],y['x_m'])
    ovy=min(x['y_m']+x['d_m'],y['y_m']+y['d_m'])-max(x['y_m'],y['y_m'])
    assert not (ovx>1e-7 and ovy>1e-7)
 mapping={(q['role'],z):q['additional_candidate_grid_node'] for q in a[h,'Hstrict']['proposed_additional_roles'] for z in q['residential_zones']}
 eps=[e for e in d[h]['base_activity_ledger']['episodes'] if e['role']==r['role'] and mapping.get((e['role'],e['origin_zone']))==loc]
 total=sum(e['persons'] for e in eps);assert total<=r['original_budget']['concurrent']
 results=[]
 for pct in [0,10,20,100]:
  # Priority ground allocation to step-free users before ordinary; fixed floor assignment retained across day.
  group=[]
  for e in sorted(eps,key=lambda e:(e['departure_hour'],e['cohort_id'])):
   o,s=split_count(e['persons'],(100-pct,pct))
   group.extend([{'ep':e,'profile':'stepfree','persons':s},{'ep':e,'profile':'ordinary','persons':o}])
  ground=slots[0]; hh=[0]*24;h_all=[0]*24;stepfree=0;upper_stepfree=0;upper_all=0
  for g in sorted(group,key=lambda x:(x['profile']!='stepfree',x['ep']['departure_hour'],x['ep']['cohort_id'])):
   n=g['persons'];take=min(ground,n);ground-=take;up=n-take;upper_all+=up
   e=g['ep'];h_all[e['departure_hour']]+=up;h_all[e['return_departure_hour']]+=up
   if g['profile']=='stepfree':
    stepfree+=n;upper_stepfree+=up;hh[e['departure_hour']]+=up;hh[e['return_departure_hour']]+=up
  cap=l['vertical_lift_throughput_h_candidate'];assert cap==l['lift_passengers_per_cycle_candidate']*3600/l['lift_cycle_s_candidate']
  assert upper_all<=sum(slots[1:]);assert upper_stepfree<=stepfree
  results.append({'stepfree_pct_assumed':pct,'planned_work_people':total,'stepfree_people':stepfree,'upper_floor_work_people':upper_all,'upper_floor_stepfree_people':upper_stepfree,'lift_movements_peak_h_stepfree_only':max(hh),'lift_movements_peak_h_if_all_upper_use_lift':max(h_all),'planning_lift_total_movements_h':cap,'stepfree_peak_within_lift_nominal':max(hh)<=cap,'all_upper_peak_within_lift_nominal':max(h_all)<=cap,'lift_outage_upper_stepfree_activities_at_risk':upper_stepfree,'no_resident_move':True})
 rows.append({'hub_id':h,'facility_id':fid,'footprint_m2':l['footprint_area_m2'],'gross_m2':l['gross_area_m2'],'slots_by_floor':slots,'checked_room_pairs':pair_count,'door_and_stair_geometry_checks_passed':True,'nominal_work_hypothetical_people':total,'scenarios':results,'actual_vertical_access_verified':False})
out={'scope':'Independent floor geometry and nominal scheduled lift-movement budget; priority stepfree ground desks assumed. Planned departure/return hours, not arrival simulation, staff/visitors/mobility aids/weight/cabin dispatch/queuing/evacuation unverified. No actual building operation. Failure indicates risk, pass is nominal only.','source_sha256':{p:hashlib.sha256((P/p).read_bytes()).hexdigest() for p in [F,D,A]},'rows':rows}
(P/'w125-root/indoor-access-screen.json').write_text(json.dumps(out,indent=2)+'\n')
for r in rows:
 print(r['hub_id'],r['slots_by_floor'],r['nominal_work_hypothetical_people'],r['checked_room_pairs'])
 for q in r['scenarios']:print(q['stepfree_pct_assumed'],q['stepfree_people'],q['upper_floor_stepfree_people'],q['lift_movements_peak_h_stepfree_only'],q['lift_movements_peak_h_if_all_upper_use_lift'],q['all_upper_peak_within_lift_nominal'])
