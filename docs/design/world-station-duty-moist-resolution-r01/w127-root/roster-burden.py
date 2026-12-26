"""Independent comparison of duty timing and travel burden for unchanged IDs."""
import json, pathlib, collections, hashlib, sys
p=pathlib.Path
old=json.load(open('w126-operation/staff-duty-plan.json'))
new=json.load(open(sys.argv[1] if len(sys.argv)>1 else 'w127-staff/staff-duty-plan.json'))
base=next(x for x in old['variants'] if x['geometry_case']=='conflict_pruned' and x['scenario']=='candidate_75pct')
byhub={h['hub_id']:h for h in base['hubs']}
res=[]
for v in new['variants']:
 if v['scenario']=='targeted_100pct_upper':continue
 for h in v['hubs']:
  b=byhub[h['hub_id']];orig={w['worker_id']:w for w in b['workers']};cand={w['worker_id']:w for w in h['workers']}
  assert len(orig)==len(cand) and orig.keys()==cand.keys()
  work=lambda w:sum(y-x for x,y in w['work_min'])
  # Compare skill, origin cohort, total duty time, and job-slot coverage.
  def slots(ws):return collections.Counter((w['facility_id'],w['skill'],tuple(map(tuple,w['work_min'])),tuple(w['duty_span_min'])) for w in ws)
  assert slots(orig.values())==slots(cand.values())
  assert all(orig[k]['origin_zone']==w['origin_zone'] and orig[k]['skill']==w['skill'] for k,w in cand.items())
  shift=[orig[k]['depart_min']-w['depart_min'] for k,w in cand.items()]
  new_reachable=[k for k,w in cand.items() if w['planned_arrival_headway_no_queue_min'] is not None];both=[k for k in new_reachable if orig[k]['planned_arrival_headway_no_queue_min'] is not None]
  res.append({'new_proxy_reachable':len(new_reachable),'both_proxy_reachable':len(both),'earlier_departure_both_reachable_person_min':sum(max(0,orig[k]['depart_min']-cand[k]['depart_min']) for k in both),'max_earlier_departure_both_reachable_min':max((orig[k]['depart_min']-cand[k]['depart_min'] for k in both),default=0),'scenario':v['scenario'],'hub':h['hub_id'],'workers':len(cand),'same_skill_reassignments':sum(orig[k]['facility_id']!=w['facility_id'] for k,w in cand.items()),'work_person_min':sum(work(w) for w in cand.values()),'changed_individual_work_duration':sum(work(orig[k])!=work(w) for k,w in cand.items()),'max_individual_work_duration_change_min':max(abs(work(orig[k])-work(w)) for k,w in cand.items()),'earlier_departure_person_min':sum(max(0,d) for d in shift),'later_departure_person_min':sum(max(0,-d) for d in shift),'earliest_departure_min':min(w['depart_min'] for w in cand.values()),'max_earlier_departure_min':max(shift),'pre_0500':sum(w['depart_min']<300 for w in cand.values())})
print(json.dumps({'scope':'Same worker/skill/cohort and exact job-slot multisets, planned departure burden only. Sleep and off-duty activity not modeled.','rows':res},indent=2))
