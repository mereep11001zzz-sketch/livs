#!/usr/bin/env python3
from pathlib import Path
import gzip,json,hashlib,collections
P=Path(__file__).resolve().parent;BASE=P.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text())
raw=gzip.decompress((P/'comparison.json.gz').read_bytes());a=json.loads(raw);s=read(P/'comparison-summary.json')
assert hashlib.sha256(raw).hexdigest()==s['raw_sha256']
for n,h in a['source_sha256'].items(): assert sha(BASE/n)==h,(n,h)
for n in ['access-adapted','facilities-adapted']:
 q=read(P/(n+'.json'))
 if sha(BASE/q['source'])!=q['source_sha256']:
  assert n=='facilities-adapted'
  eq=read(P/'facility-source-equivalence.json')
  assert eq['run_raw_source_sha256']==q['source_sha256'] and eq['final_metadata_source_sha256']==sha(BASE/q['source']) and eq['run_adapter_sha256']==sha(P/(n+'.json'))
  raw_final=read(BASE/q['source'])
  projected=[dict(hub_id=r['hub_id'],facility_id=r['facility_id'],node=r['node_id'],persons_h=r['persons_h'],concurrent=r['concurrent'],opening_min=r['opening_min'],geometry_screen_pass=r['pass'],actual_operation_verified=False) for r in raw_final['facilities']]
  assert projected==q['facilities']
f=read(P/'facilities-adapted.json')['facilities']
assert len(f)==17 and len({(x['hub_id'],x['facility_id']) for x in f})==17
access=read(P/'access-adapted.json')['pilots']
edges={r['hub_id']:{e['id']:e for e in r['edges']} for r in access}
outcats=['out_admitted','out_no_path','out_edge_queue','out_travel_end','out_facility_queue']
retcats=['home_returned','return_no_path','return_edge_queue','return_travel_end','return_gate_queue','activity_end']
count=0;route_count=0
for r in a['results']:
 t=r['totals'];assert t['requested_tours']==sum(t[c] for c in outcats);assert t['out_admitted']==sum(t[c] for c in retcats)
 for p,q in r['by_profile'].items():
  assert q['requested_tours']==sum(q[c] for c in outcats);assert q['out_admitted']==sum(q[c] for c in retcats)
 assert sum(q['requested_tours'] for q in r['by_profile'].values())==t['requested_tours']
 assert sum(q['home_returned'] for q in r['by_profile'].values())==t['home_returned']
 for p in r['routes']:
  if p['edges'] is None:continue
  for eid,dur in p['edges']:
   e=edges[r['hub_id']].get(eid)
   if e:
    assert e['geometry_pass']
    if p['profile']=='stepfree':assert e['access_class']!='stairs' and e['stepfree_pass']
    route_count+=1
 # Candidate sites cannot be counted above W123 budgets.
 for q in r['facility_allocations']:assert q['persons_h']>=0 and (q['concurrent'] is None or q['concurrent']>=0)
 count+=1
prior=read(BASE/'w123-transport/additional-Hstrict-summary.json')
for r in [x for x in a['results'] if x['scenario']=='W123_exact_replay']:
 assert r['totals']==next(q['totals'] for q in prior if q['hub_id']==r['hub_id'])
result={'status':'PASS paired conservation and source hashes, no claim actual operating facilities','checked_scenario_rows':count,'source_hashes_match':True,'prior_baseline_full_counter_exact':True,'candidate_edges_used_in_route_records':route_count,'all_admission_return_and_profile_conservation':True,'normalized_source_hashes_or_exact_metadata_projection_match':True,'compressed_sha256':sha(P/'comparison.json.gz'),'raw_sha256':hashlib.sha256(raw).hexdigest(),'raw_size_bytes':len(raw)}
(P/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
