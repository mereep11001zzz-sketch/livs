"""Independent outcome partition from immutable W127 replay, no invented persons."""
import gzip,json,hashlib,collections,pathlib
p=pathlib.Path('w127-daily/combined-exact-only.json.gz')
data=json.load(gzip.open(p,'rt'))
reason=['out_no_path','out_edge_queue','out_travel_end','out_facility_queue','return_no_path','return_edge_queue','return_travel_end','return_gate_queue','activity_end']
tot=collections.Counter();rows=[];cohorts=[]
for h in data['results']:
 t=h['totals'];assert t['requested_tours']==t['home_returned']+sum(t[k] for k in reason)
 tot.update({k:t[k] for k in ['requested_tours','home_returned']+reason})
 for axis in ['by_profile','by_role','by_cohort']:
  for k in ['requested_tours','home_returned']+reason:assert t[k]==sum(x.get(k,0) for x in h[axis].values()),(axis,k,h['hub_id'])
 for cid,v in h['by_cohort'].items():
  if any(v.get(k,0) for k in reason):
   cohorts.append({'hub':h['hub_id'],'cohort':cid,'staff':cid in h['staff_outcomes'],'demand':v['requested_tours'],'home':v['home_returned'],'fail':{k:v[k] for k in reason if v.get(k)}})
 rows.append({'hub':h['hub_id'],'totals':{k:t[k] for k in ['requested_tours','home_returned']+reason},'profile':{k:{q:v.get(q,0) for q in ('out_no_path','out_facility_queue')} for k,v in h['by_profile'].items()},'role':{k:{q:v.get(q,0) for q in ('out_no_path','out_facility_queue')} for k,v in h['by_role'].items()}})
out={'source':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'source_inputs':data['source_sha256'],'result':dict(tot),'hubs':rows,'failing_cohorts':cohorts,'note':'Cohort counts are exact. Individual identity is directly available only for assigned staff. No attribution to a fabricated individual for aggregate cohort waits.'}
pathlib.Path('w128-root/baseline-diagnosis.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(dict(tot));print('affected cohort records',len(cohorts));print('staff',[(r['hub'],r['cohort'],r['fail']) for r in cohorts if r['staff']][:5]);print('staff not home',sum(sum(r['fail'].values()) for r in cohorts if r['staff']))
