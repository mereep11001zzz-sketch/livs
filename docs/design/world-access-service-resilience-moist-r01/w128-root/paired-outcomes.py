"""Independent matched demand and exact assigned staff identity comparison.
Aggregate cohort improvement does not imply identities of unmodeled individuals.
"""
import collections,gzip,json,glob,pathlib,hashlib
P=pathlib.Path('.')
reasons=['out_no_path','out_edge_queue','out_travel_end','out_facility_queue','return_no_path','return_edge_queue','return_travel_end','return_gate_queue','activity_end']
def read(p):return json.load(gzip.open(p,'rt'))
def check(doc):
 rows={}
 for h in doc['results']:
  d=h['by_cohort'];assert h['totals']['requested_tours']==sum(v['requested_tours'] for v in d.values())
  for k,v in d.items():
   vals={q:v.get(q,0) for q in ['requested_tours','home_returned']+reasons}
   assert vals['requested_tours']==vals['home_returned']+sum(vals[q] for q in reasons),(h['hub_id'],k,vals)
   rows[h['hub_id'],k]=vals
 return rows
base=check(read('w127-daily/combined-exact-only.json.gz'))
base_staff={k for k in base if '#' in k[1]}
out=[]
for f in sorted(glob.glob('w128-daily/*.json.gz')):
 doc=read(f);cur=check(doc)
 assert set(base)==set(cur),(f,len(set(base)^set(cur)))
 assert all(base[k]['requested_tours']==cur[k]['requested_tours'] for k in base)
 assert {k for k in cur if '#' in k[1]}==base_staff
 rows=[]
 for k,v in base.items():
  w=cur[k]
  if v!=w:
   rows.append({'hub':k[0],'cohort':k[1],'exact_staff_id':k in base_staff,'baseline':v,'trial':w,'net_returned':w['home_returned']-v['home_returned']})
 out.append({'file':f,'sha256':hashlib.sha256(P.joinpath(f).read_bytes()).hexdigest(),'matched_cohort_records':len(base),'matched_staff':len(base_staff),'home_gain':sum(max(0,r['net_returned']) for r in rows),'home_regression':sum(max(0,-r['net_returned']) for r in rows),'staff_end_home_gain':sum(max(0,r['net_returned']) for r in rows if r['exact_staff_id']),'staff_end_home_regression':sum(max(0,-r['net_returned']) for r in rows if r['exact_staff_id']),'changed':rows})
(P/'w128-root/paired-outcomes.json').write_text(json.dumps({'scope':'Paired cohort count gains and losses, not measured individual outcomes except staff IDs. World time/roster inputs immutable checked by daily replay audit.','cases':out},indent=2)+'\n')
for a in out:print(a['file'],a['home_gain'],a['home_regression'],len(a['changed']))
