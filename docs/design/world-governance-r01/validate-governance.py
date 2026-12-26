from pathlib import Path
import json,csv,collections
P=Path(__file__).resolve().parent;D=P.parent
read=lambda p:json.loads(p.read_text())
r=read(P/'country-governance-candidates.json');v=read(P/'review.json');t=read(P/'governance-templates.json')
c=list(csv.DictReader(open(D/'world-cities-r01/countries.tsv'),delimiter='\t'));h={a['hub_id']:a for a in csv.DictReader(open(D/'world-cities-r01/urban-centers.tsv'),delimiter='\t')}
n=read(D/'world-nations-r01/nations-review.json')['countries'];old={a['id']:a['political_direction'] for a in n}
assert len(r)==172 and [(a['country_id'],a['country_ja'],a['population']) for a in r]==[(a['id'],a['country_ja'],int(a['population'])) for a in c]
assert sum(a['population'] for a in r)==500000000 and sum(a['urban_population'] for a in r)==350000000
assert len({a['government_seat_id'] for a in r})==172 and len({a['government_seat_ja'] for a in r})==172
for a in r:
 assert a['constitutional_form_id'] in t['forms'] and a['territorial_form_id'] in t['territorial']
 assert a['country_id']==h[a['government_seat_id']]['country_id']==h[a['primary_economic_hub']]['country_id']
 assert a['prior_political_direction']==old.get(a['country_id'])
 assert not a['capital_adopted'] and not a['sovereignty_or_constitution_adopted']
 if a['territorial_form_id']=='F':assert a['legislature_chambers']==2
assert sum(not a['seat_is_primary'] for a in r)==12
assert collections.Counter(a['constitutional_form_id'] for a in r)==v['constitutional_models']
assert collections.Counter(a['territorial_form_id'] for a in r)==v['territorial_models']
f=read(P/'governance-fixture-results.json');assert all(x['result']==x['expected'] for x in f['tests'])
result=dict(status='candidate reference and procedure checks only',country_count=len(r),population=500000000,urban_population=350000000,executive_forms=len(t['forms']),territorial_forms=len(t['territorial']),government_seat_candidates=172,alternative_admin_seats=12,prior_directions_preserved=30,procedure_fixtures=f['test_count'],actual_government_or_legal_system_verified=False,simulation_implemented=False)
(P/'validation.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
