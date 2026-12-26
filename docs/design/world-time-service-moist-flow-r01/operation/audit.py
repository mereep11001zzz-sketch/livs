#!/usr/bin/env python3
"""Independent exact-partition and route-timetable checks, negative mutation checks."""
import json,gzip,hashlib,collections,copy,math
from pathlib import Path
P=Path(__file__).resolve().parent.parent
def read(p):
 f=P/p
 return json.loads(gzip.decompress(f.read_bytes()) if p.endswith('.gz') else f.read_bytes())
def sha(p):return hashlib.sha256((P/p).read_bytes()).hexdigest()
D='w123-demand/pilot-demand.json';N='w123-terrain/pilot-network.json';S='w126-operation/staff-duty-plan.json'
d={x['hub_id']:x for x in read(D)['pilots']}; n={x['hub_id']:x for x in read(N)['pilots']}; plan=read(S)
assert all(sha(k)==v for k,v in plan['source_sha256'].items())
def partition(h):
 e={x['cohort_id']:x for x in d[h['hub_id']]['base_activity_ledger']['episodes'] if x['role']=='WORK'}
 pool={f'{k}#{i:03d}' for k,v in e.items() for i in range(1,v['persons']+1)}
 assigned=[x['worker_id'] for x in h['workers']]; rest=h['unassigned_worker_ids']
 if len(set(assigned))!=len(assigned) or len(set(rest))!=len(rest) or set(assigned)&set(rest) or set(assigned)|set(rest)!=pool:return False
 c=collections.Counter(x['original_cohort_id'] for x in h['workers'])
 return all(x['original_persons']==e[x['cohort_id']]['persons'] and x['replaced_persons']==c[x['cohort_id']] and x['remaining_persons']+x['replaced_persons']==x['original_persons'] for x in h['ordinary_work_cohorts'])
def duty(w):
 s,t=w['duty_span_min'];return w['depart_min']==w['departure_min'] and 240<=w['departure_min']<=s<t<=1440 and t-s<=390 and w['return_departure_min']==t and all(s<=a<b<=t and b-a<=240 for a,b in w['work_min'])
def route(h,edges,source,target,t,path):
 if path is None:return None
 for i in path:
  a,b,w,beg,end,wait=edges[i];assert source in (a,b)
  source=b if source==a else a;t=max(t,beg)+wait+w
  assert t<=end+1e-8
 assert source==target
 return t
rows=[]; checked=0; visits=0
for v in plan['variants']:
 pr=v['geometry_case']=='conflict_pruned'
 op=read('w125-operation/'+('pruned-' if pr else '')+'operation-scenarios.json.gz')
 A=read('w125-access/'+('conflict-pruned-network.json' if pr else 'compact-network.json'))
 ap={r['hub_id']:r for r in A['pilots'] if r['terrain']=='Hstrict'}
 for h in v['hubs']:
  hid=h['hub_id']; src=next(x for x in op['results'] if x['hub_id']==hid and x['scenario']==v['scenario']); assert partition(h)
  orig={x['worker_id']:x for x in src['assigned_staff']};assert set(orig)=={x['worker_id'] for x in h['workers']}
  power={x['edge_id'] for x in src['lift_power_rows'] if x['conditional_edge_enabled']}
  ed={e['id']:(e['from'],e['to'],e['length_m']/66,0,1440,0) for e in n[hid]['edges'] if e['walk_ok']}
  for e in ap[hid]['added_edges']:
   if not e['geometry_pass']:continue
   if e['kind']=='inclined_lift':
    if e['id'] not in power:continue
    cy=e['cycle'];ed[e['id']]=(e['from'],e['to'],cy['travel_seconds_one_way']/60,*cy['opening_minutes'],cy['headway_seconds_per_direction']/60)
   else:ed[e['id']]=(e['from'],e['to'],e['length_m']/e['planned_speed_m_s']/60,0,1440,0)
  for w in h['workers']:
   o=orig[w['worker_id']];assert duty(w) and not w['actual_skill_verified']
   for k in ('facility_id','skill','duty_span_min','work_min','job_kind','origin_zone'):assert w[k]==o[k]
   assert w['original_cohort_id']==o['source_cohort_id'] and w['worker_id'].startswith(w['original_cohort_id']+'#')
   a=route(h,ed,w['origin_zone'],w['facility_node'],w['departure_min'],w['planned_route_out_edge_ids'])
   b=route(h,ed,w['facility_node'],w['origin_zone'],w['return_departure_min'],w['planned_route_back_edge_ids'])
   for k,t in [('planned_arrival_headway_no_queue_min',a),('planned_return_headway_no_queue_min',b)]:
    assert w[k] is None if t is None else abs(w[k]-t)<1e-8
   assert w['planned_on_time_proxy']==(a is not None and a<=w['shift_start_min'])
   assert w['planned_return_proxy']==(b is not None and b<=1440)
   checked+=1;visits+=len(w['planned_route_out_edge_ids'] or [])+len(w['planned_route_back_edge_ids'] or [])
  rows.append(dict(variant=v['geometry_case'],scenario=v['scenario'],hub_id=hid,exact_workers=h['local_worker_count_exact'],replaced=len(h['workers']),remaining=len(h['unassigned_worker_ids']),on_time_proxy=sum(w['planned_on_time_proxy'] for w in h['workers']),return_proxy=sum(w['planned_return_proxy'] for w in h['workers']),unreachable_out=sum(w['planned_route_out_edge_ids'] is None for w in h['workers']),unreachable_back=sum(w['planned_route_back_edge_ids'] is None for w in h['workers'])))
h=plan['variants'][0]['hubs'][0]
bad=copy.deepcopy(h);bad['workers'].append(copy.deepcopy(h['workers'][0]));dup=not partition(bad)
bad=copy.deepcopy(h);bad['unassigned_worker_ids'].append(h['workers'][0]['worker_id']);double=not partition(bad)
bad=copy.deepcopy(h);bad['ordinary_work_cohorts'][0]['remaining_persons']+=1;extra=not partition(bad)
bad=copy.deepcopy(h['workers'][0]);bad['return_departure_min']-=1;return_bad=not duty(bad)
assert all((dup,double,extra,return_bad))
out={'status':'PASS planned roster and route replay; no actual joint arrival or operations claimed','staff_records_checked':checked,'route_edge_visits_checked':visits,'negative_tests':{'duplicate_staff':dup,'staff_general_double_count':double,'extra_ordinary_person':extra,'early_fake_return':return_bad},'source_sha256_match':True,'plan_sha256':sha(S),'rows':rows}
(P/'w126-operation/audit.json').write_text(json.dumps(out,indent=2)+'\n');print(checked,visits)
