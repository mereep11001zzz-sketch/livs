import json,csv,hashlib
from pathlib import Path
P=Path(__file__).resolve().parent;D=P.parent
canonical=json.load(open(D/'world-brands-r01/organization-candidates.json'));r=json.load(open(P/'generation-review.json'));v=r['validation']
assert len(canonical)==224 and hashlib.sha256(json.dumps(canonical,sort_keys=True,ensure_ascii=False).encode()).hexdigest()==v['canonical_sha256']
q=list(csv.DictReader(open(P/'editorial-queue.tsv'),delimiter='\t'))
assert [(x['organization_id'],x['brand_id']) for x in q]==[(x['id'],x['brand_id']) for x in canonical]
n=list(csv.DictReader(open(P/'national-demand-envelopes.tsv'),delimiter='\t'));assert len(n)==172 and sum(int(x['population']) for x in n)==500000000
assert sum(int(x['grocery'])+int(x['diner']) for x in n)==21000000000
for k,total in v['national_service_demand'].items():assert sum(int(x[k]) for x in n)==total
assert v['national_service_demand']['clinic']==50000000
assert len(r['district_fixtures'])==2
for f in r['district_fixtures']:
 a,b=f['initial_result'],f['after_resource_transfer']
 assert len(b['businesses'])>=len(a['businesses'])
 assert b['businesses'][:len(a['businesses'])]==a['businesses']
 assert b['events'][:len(a['events'])]==a['events']
 assert all(x['owner_candidate_slot'] and not x['actual_registered'] and not x['actual_operational'] for x in b['businesses'])
 for st in [a,b]:
  ids=[x['id'] for x in st['businesses']];assert len(ids)==len(set(ids))
  assert all(x['planned_served']+x['unmet']==x['demand'] and x['planned_served']<=x['candidate_capacity'] for x in st['coverage'].values())
  assert min(st['resources'][k] for k in ('capital','labor_hours','slots','owners'))>=0
print('PASS 224 identities, 172 demand envelopes, 2 planning examples, preserved IDs/history and unmet demand; NO real businesses or service provision verified')
