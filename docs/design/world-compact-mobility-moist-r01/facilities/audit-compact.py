from pathlib import Path
import json,hashlib,math
P=Path(__file__).resolve().parent; R=P.parent
d=json.load(open(P/'facility-candidates.json'));w=json.load(open(R/'w124-facilities/facility-candidates.json'))
base={(r['hub_id'],r['facility_id']):r for r in w['facilities']};rows=d['facilities']
def bounds(q):return [q['x_m'],q['y_m'],q['x_m']+q['w_m'],q['y_m']+q['d_m']]
def ov(a,b):return min(a[2],b[2])-max(a[0],b[0])>1e-7 and min(a[3],b[3])-max(a[1],b[1])>1e-7
assert len(rows)==17 and len({(r['hub_id'],r['facility_id']) for r in rows})==17
roompairs=0; count_floors=0; recs=[]
for r in rows:
 b=base[r['hub_id'],r['facility_id']]
 if b['pass']:
  assert b==r;continue
 assert r['node_id']==b['node_id'] and r['original_budget']==b['original_budget'] and not r['operating_capacity_verified'] and r['actual_certified_capacity'] is None
 if not r['pass']:
  assert r['conditional_capacity']=={'persons_h':0,'concurrent':0};continue
 l=r['layout'];p=r['placement'];assert l['floors']>=2 and l['floors']==len(l['floor_plans']); assert l['gross_area_m2']==l['footprint_area_m2']*l['floors']
 assert l['vertical_lift_throughput_h_candidate']>=r['persons_h'];assert r['concurrent']<=sum(f['desk_slots'] for f in l['floor_plans'])
 assert sum(r['service_requirements']['staff_by_role'].values())==r['service_requirements']['staff_required_simultaneous']
 assert p['max_cut_m']<=1.5 and p['max_fill_m']<=1.5 and p['approach_max_abs_formation_m']<=1.5
 assert p['approach_max_grade_pct']<=100/12+1e-9
 cores=None
 for f in l['floor_plans']:
  count_floors+=1; assert abs(f['z_offset_m']-3.6*f['floor_index'])<1e-8;rr=f['rooms']; sp=next(q for q in rr if q['name']=='spine'); assert sp['d_m']==2
  cv={q['name']:bounds(q) for q in rr if q['name'] in ['stair A','stair B','lift/lobby']}
  if cores is None:cores=cv
  else:assert all(all(abs(a-b)<1e-7 for a,b in zip(cores[k],cv[k])) for k in cores)
  for i,q in enumerate(rr):
   a=bounds(q)
   assert a[0]>=-l['length_m']/2-1e-7 and a[2]<=l['length_m']/2+1e-7 and a[1]>=-l['width_m']/2-1e-7 and a[3]<=l['width_m']/2+1e-7
   if q!=sp:assert abs(a[3]-sp['y_m'])<1e-7
   for b2 in rr[i+1:]:roompairs+=1;assert not ov(a,bounds(b2))
  g=f['vertical_cores'];assert abs(g['stairs_per_floor']*g['stair_riser_m']-3.6)<1e-8 and 2*g['stair_landing_m']+g['stair_main_run_m']<=6.8 and g['stair_two_flights_width_m']<=6.4
  assert g['lift_shaft_m'][0]<=4.4 and g['lift_shaft_m'][1]+g['lift_waiting_clear_m'][1]<=6.4
 recs.append({'hub_id':r['hub_id'],'facility_id':r['facility_id'],'floors':l['floors'],'desk_slots_per_floor':[f['desk_slots'] for f in l['floor_plans']],'gate':r['persons_h'],'concurrent':r['concurrent'],'footprint_m2':l['footprint_area_m2'],'gross_m2':l['gross_area_m2'],'verified_second_exit':False,'vertical_service_actual_verified':False})
res={'status':'candidate dimensional/contract checks only; not building or lift or fire certification','unchanged_W124_passing_records':15,'tested_compact_records':len(recs),'floor_count':count_floors,'room_pair_checks':roompairs,'records':recs,'source_sha256':hashlib.sha256((P/'facility-candidates.json').read_bytes()).hexdigest()}
(P/'audit.json').write_text(json.dumps(res,indent=2));print(res)
