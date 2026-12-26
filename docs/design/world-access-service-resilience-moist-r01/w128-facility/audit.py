from diagnose import *
import numpy as np
T=12
rows=[];checks=0
for h in staff:
 a=R[h];c=city(h);facs={f['id']:f for f in c['facilities']};arr={e['worker_id']:e['tick'] for e in a['staff_events'] if e['kind']=='arrive'}
 for f in staff[h]['facilities']:
  req=f['staff_by_role'];fid=f['facility_id']
  if req is None or not req:continue
  open_=np.zeros(1440*T,dtype=bool)
  for x,y in facs[fid]['opening_min']:open_[x*T:y*T]=True
  skill={k:np.zeros(1440*T,dtype=np.int16) for k in req}
  workers=[w for w in staff[h]['workers'] if w['facility_id']==fid]
  for w in workers:
   if w['worker_id'] not in arr:continue
   for x,y in w['work_min']:
    z=max(x*T,arr[w['worker_id']])
    if z<y*T:skill[w['skill']][z:y*T]+=1
  full=open_.copy();missing={}
  for k,n in req.items():
   q=skill[k];full &=q>=n
   missing[k]=float(np.maximum(0,n-q[open_]).sum()/T)
  assert full.sum()==a['service_gate_ticks'].get(fid,0),(h,fid,full.sum(),a['service_gate_ticks'].get(fid))
  checks+=len(full)
  d=next(v for v in diagnostic(h,c)['facilities'] if v['facility_id']==fid)
  rows.append(dict(hub=h,facility=fid,staff_assigned=len(workers),staff_reached=sum(w['worker_id'] in arr for w in workers),wait=d['wait'],service_minutes=float(full.sum()/T),missing_qualified_person_minutes=missing,total_missing_person_minutes=sum(missing.values())))
for mode in ['voluntary','all_roles']:
 ms=json.loads((P/(mode+'-mapping.json')).read_text())['mappings'];result=json.load(gzip.open(P/(mode+'-replay.json.gz')))
 for h in ['N18-U04','N21-U05']:
  c=city(h);by={e['cohort_id']:e for e in c['episodes']};facs={f['id']:f for f in c['facilities']}
  a=next(q for q in result if q['hub']==h);base=R[h]
  assert a['totals']['requested_tours']==base['totals']['requested_tours']
  assert set(a['by_cohort'])==set(base['by_cohort'])
  for k in a['by_cohort']:assert a['by_cohort'][k]['requested_tours']==base['by_cohort'][k]['requested_tours']; checks+=1
  for x in ms:
   if x['hub_id']!=h:continue
   e=by[x['cohort_id']];assert not e.get('staff') and e['facility_id']==x['from_facility'] and e['persons']==x['persons'];assert e['role']==facs[x['facility_id']]['role'];assert base['by_cohort'][e['cohort_id']]['out_facility_queue']==x['persons'];assert x['persons']==sum(x['profile_counts']);checks+=5
  for k,v in a['peak_concurrent'].items():
   if facs[k]['concurrent'] is not None:assert v<=facs[k]['concurrent'];checks+=1
  assert a['totals']['home_returned']+sum(v for k,v in a['totals'].items() if k in ('out_no_path','out_facility_queue','return_edge_queue','out_edge_queue','return_no_path','out_travel_end','return_travel_end','return_gate_queue','activity_end'))==a['totals']['requested_tours']
(P/'audit.json').write_text(json.dumps(dict(checks=checks,skill_gap=rows),indent=2))
print(checks, [(h,sum(x['total_missing_person_minutes'] for x in rows if x['hub']==h and x['wait'])) for h in staff])
