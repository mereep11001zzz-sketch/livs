#!/usr/bin/env python3
import collections,copy,gzip,hashlib,json,math,sys
from pathlib import Path
B=Path(__file__).resolve().parent.parent;P=B/'w127-staff'/ (sys.argv[1] if len(sys.argv)>1 else '')
old=json.loads((B/'w126-operation/staff-duty-plan.json').read_text())
new=json.loads((P/'staff-duty-plan.json').read_text())
demand={h['hub_id']:h for h in json.loads((B/'w123-demand/pilot-demand.json').read_text())['pilots']}
base={v['scenario']:v for v in old['variants'] if v['geometry_case']=='conflict_pruned'}
def audit(v):
 checks=0;rows=[]
 prior=base['targeted_100pct_upper' if v['scenario']=='targeted_100pct_upper' else 'candidate_75pct']
 for old,h in zip(prior['hubs'],v['hubs']):
  assert h['hub_id']==old['hub_id']
  A={w['worker_id']:w for w in old['workers']};N={w['worker_id']:w for w in h['workers']}
  assert len(N)==len(h['workers'])==len(A) and set(N)==set(A);checks+=1
  if v['scenario'].startswith('exact_duration'):
   assert all(N[i]['work_min']==A[i]['work_min'] and N[i]['duty_span_min']==A[i]['duty_span_min'] for i in N);checks+=len(N)*2
  eps={x['cohort_id']:x for x in demand[h['hub_id']]['base_activity_ledger']['episodes'] if x['role']=='WORK'}
  cnt=collections.Counter(w['original_cohort_id'] for w in N.values())
  for id,w in N.items():
   a=A[id];assert w['original_cohort_id']==a['original_cohort_id'] and w['origin_zone']==a['origin_zone'] and w['skill']==a['skill'];checks+=3
   e=eps[w['original_cohort_id']];assert id in {e['cohort_id']+'#'+str(i+1).zfill(3) for i in range(e['persons'])};assert w['origin_zone']==e['origin_zone'];checks+=2
   assert 240<=w['depart_min']<=w['shift_start_min']<w['shift_end_min']<=1440 and all(w['shift_start_min']<=x<y<=w['shift_end_min'] for x,y in w['work_min']);checks+=1
  for c in h['ordinary_work_cohorts']:
   assert c['original_persons']==eps[c['cohort_id']]['persons']==c['remaining_persons']+cnt[c['cohort_id']];checks+=1
  coverage=lambda ws:collections.Counter((w['facility_id'],w['skill'],minute) for w in ws for a,b in w['work_min'] for minute in range(a,b))
  assert coverage(N.values())==coverage(A.values());checks+=1
  bins=lambda ws:collections.Counter(w['depart_min']//15 for w in ws)
  mins=lambda ws:sum(b-a for w in ws for a,b in w['work_min'])
  rows.append(dict(hub_id=h['hub_id'],workers=len(N),shift_changed=sum(N[i]['duty_span_min']!=A[i]['duty_span_min'] for i in N),facility_changed=sum(N[i]['facility_id']!=A[i]['facility_id'] for i in N),departure_earlier_person_min=sum(max(0,A[i]['depart_min']-N[i]['depart_min']) for i in N),departure_later_person_min=sum(max(0,N[i]['depart_min']-A[i]['depart_min']) for i in N),peak_departures_per_15min=max(bins(N.values()).values()),old_peak=max(bins(A.values()).values()),nominal_work_person_min=mins(N.values()),role_facility_minute_cells=len(coverage(N.values()))))
 return checks,rows
checks=0;rows=[]
for q in new['variants']:
 n,r=audit(q);checks+=n;rows.append(dict(scenario=q['scenario'],hubs=r))
negative=[]
v=next(q for q in new['variants'] if q['scenario']=='matched_staggered_75pct')
for label in ['duplicate','skill','time','coverage','origin','cohort']:
 q=copy.deepcopy(v);ws=q['hubs'][0]['workers'];w=ws[0]
 if label=='duplicate':ws[1]['worker_id']=w['worker_id']
 elif label=='skill':w['skill']='wrong'
 elif label=='time':w['depart_min']=w['shift_start_min']+1
 elif label=='coverage':w['work_min'][0][0]+=1
 elif label=='origin':w['origin_zone']='wrong'
 elif label=='cohort':w['original_cohort_id']='wrong'
 try:audit(q)
 except (AssertionError,KeyError):negative.append(label)
assert len(negative)==6
out=dict(checks=checks,negative_rejected=negative,rows=rows)
(P/'audit.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=1))
raw=(P/'staff-duty-plan.json').read_bytes()
(P/'staff-duty-plan.json.gz').write_bytes(gzip.compress(raw,mtime=0))
assert gzip.decompress((P/'staff-duty-plan.json.gz').read_bytes())==raw
