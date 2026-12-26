from pathlib import Path
import json,hashlib,collections,math,copy
import numpy as np
P=Path(__file__).resolve().parent.parent
S='w126-operation/staff-duty-plan.json';D='w123-demand/pilot-demand.json'
def read(f):return json.loads((P/f).read_text())
s=read(S);d={r['hub_id']:r for r in read(D)['pilots']}
def check(h):
 hub=h['hub_id'];ep={e['cohort_id']:e for e in d[hub]['base_activity_ledger']['episodes'] if e['role']=='WORK'}
 ids={i+'#'+str(j).zfill(3):e for i,e in ep.items() for j in range(1,e['persons']+1)}
 assigned={x['worker_id']:x for x in h['workers']};unassigned=set(h['unassigned_worker_ids']);assert len(assigned)==len(h['workers']) and len(unassigned)==len(h['unassigned_worker_ids'])
 assert not assigned.keys()&unassigned and set(assigned)|unassigned==set(ids) and len(ids)==h['local_worker_count_exact']
 fac={r['facility_id']:r for r in h['facilities']};assert len(fac)==len(h['facilities'])
 count=collections.Counter(x['original_cohort_id'] for x in assigned.values())
 for e in h['ordinary_work_cohorts']:
  assert e['cohort_id'] in ep and e['original_persons']==ep[e['cohort_id']]['persons'] and e['replaced_persons']==count[e['cohort_id']] and e['original_persons']==e['replaced_persons']+e['remaining_persons']
 assert set(ep)=={x['cohort_id'] for x in h['ordinary_work_cohorts']}
 for i,x in assigned.items():
  e=ids[i];assert e['cohort_id']==x['original_cohort_id'] and e['origin_zone']==x['origin_zone']
  f=fac[x['facility_id']];assert f['facility_node']==x['facility_node'] and x['skill'] in f['staff_by_role'] and f['planned_conditional_open']
  a,b=x['duty_span_min'];assert 0<=x['departure_min']<=a<b<=1440 and b==x['return_departure_min']
  assert x['actual_skill_verified'] is False and f['actual_operating_verified'] is False
  last=a;total=0
  for t,u in x['work_min']:assert last<=t<u<=b;last=u;total+=u-t
  assert total<=390 and b-a<=420
 return fac,assigned
rows=[]
for v in s['variants']:
 for h in v['hubs']:
  f,w=check(h);by=collections.defaultdict(list)
  for x in w.values():by[x['facility_id']].append(x)
  fs=[]
  for id,q in f.items():
   if not q['planned_conditional_open']:continue
   eligible=np.zeros(1440,bool)
   for l,r in q['nominal_opening_min']:eligible[l:r]=True
   plan_common=eligible.copy();proxy_common=eligible.copy()
   for role,req in q['staff_by_role'].items():
    plan=np.zeros(1440,int);proxy=np.zeros(1440,int)
    for x in by[id]:
     if x['skill']!=role:continue
     eta=x['planned_arrival_headway_no_queue_min']
     for l,r in x['work_min']:
      plan[l:r]+=1
      if eta is not None:
       start=max(l,int(math.ceil(eta-1e-9)))
       if start<r:proxy[start:r]+=1
    plan_common &= plan>=req;proxy_common &= proxy>=req
   assert (proxy_common<=plan_common).all()
   fs.append({'facility_id':id,'nominal_open_minutes':int(eligible.sum()),'roster_covered_minutes':int(plan_common.sum()),'headway_proxy_covered_minutes':int(proxy_common.sum()),'headway_proxy_loss_minutes':int(plan_common.sum()-proxy_common.sum())})
  rows.append({'geometry_case':v['geometry_case'],'scenario':v['scenario'],'hub_id':h['hub_id'],'local_worker_population':h['local_worker_count_exact'],'assigned':len(w),'ordinary_remaining':h['local_worker_count_exact']-len(w),'planned_on_time':sum(x['planned_on_time_proxy'] for x in w.values()),'conditional_open_sites':len(fs),'sum_nominal_facility_minutes':sum(x['nominal_open_minutes'] for x in fs),'sum_roster_covered_minutes':sum(x['roster_covered_minutes'] for x in fs),'sum_headway_proxy_covered_minutes':sum(x['headway_proxy_covered_minutes'] for x in fs),'facilities':fs})
neg=[];h0=s['variants'][0]['hubs'][0]
for k in ['duplicate_worker','invented_worker','blended_original_persons','duty_overlaps','unsupported_verified_skill']:
 h=copy.deepcopy(h0)
 if k=='duplicate_worker':h['workers'].append(h['workers'][0])
 if k=='invented_worker':h['workers'][0]['worker_id']='invented'
 if k=='blended_original_persons':h['ordinary_work_cohorts'][0]['remaining_persons']+=1
 if k=='duty_overlaps':h['workers'][0]['work_min'].append(h['workers'][0]['work_min'][0])
 if k=='unsupported_verified_skill':h['workers'][0]['actual_skill_verified']=True
 try:check(h);ok=False
 except (AssertionError,KeyError):ok=True
 neg.append({'case':k,'rejected':ok})
assert all(x['rejected'] for x in neg)
out={'scope':'Independent minute-by-minute role coverage from the planned roster with synthetic staff identities. full-headway no-queue arrival proxy, not shared traffic or actual duty/qualification. Staff replacement removes original WORK count; no person addition. Actual time event replay separate.','source_sha256':{p:hashlib.sha256((P/p).read_bytes()).hexdigest() for p in [S,D]},'rows':rows,'negative_controls':neg}
(P/'w126-root/roster-plan-audit.json').write_text(json.dumps(out,indent=2)+'\n')
for r in rows:print(r['geometry_case'],r['scenario'],r['hub_id'],r['assigned'],r['planned_on_time'],r['sum_roster_covered_minutes'],r['sum_headway_proxy_covered_minutes'])
