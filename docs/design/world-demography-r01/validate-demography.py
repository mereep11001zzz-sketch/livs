import json,gzip
from pathlib import Path
from collections import Counter,defaultdict
O=Path(__file__).parent
def j(n):return json.loads((O/n).read_text())
x=j('demography-input.json');Z={z['zone_id']:z for z in x['zones']};c=j('present-age-country-candidates.json');h=j('household-zone-candidates.json')
history=json.loads(gzip.decompress((O/'backcast-history-candidate.json.gz').read_bytes()))
C=defaultdict(Counter)
for z in Z.values():C[z['country_id']].update(z['age_cohorts'])
A={r['country_id']:r['age_counts_0_to_99_plus_100'] for r in c}
assert len(A)==len(C)==172 and len(h)==len(Z)==528
for r in c:
 a=A[r['country_id']];v=C[r['country_id']]
 assert len(a)==101 and [sum(a[:18]),sum(a[18:30]),sum(a[30:65]),sum(a[65:])]==[v[k] for k in ['0_17','18_29','30_64','65_plus']]
for r in h:
 assert r['population']==Z[r['zone_id']]['population']
 assert sum(int(size)*n for size,n in r['cohabitation_household_size_counts'].items())+r['non_private_household_or_group_setting_persons']==r['population']
 assert sum(r['cohabitation_household_size_counts'].values())==r['household_count_candidate']
assert sum(map(sum,A.values()))==sum(r['population'] for r in h)==500000000
links={v['id']:v for v in x['cross_border_links']}
state=history['start_age_counts'];n=0;flows=0
for step in history['steps']:
 nexts={}
 for e in step['country_events']:
  cid=e['country_id'];a=state[cid];deaths=e['age_cohort_deaths']
  assert sum(a)==e['start_population'] and all(0<=d<=p for p,d in zip(a,deaths))
  survivors=[p-d for p,d in zip(a,deaths)]
  nexts[cid]=[e['births_candidate']-e['birth_year_losses']]+survivors[:99]+[survivors[99]+survivors[100]]
  n+=1
 for f in step['migration_flows']:
  x,y=f['from'],f['to'];l=links[f['corridor_candidate']]
  assert {x,y}=={l['from_country'],l['to_country']}
  for i,q in enumerate(f['counts'],f['age_start']):
   assert q>=0 and nexts[x][i]>=q
   nexts[x][i]-=q;nexts[y][i]+=q
  flows+=1
 for e in step['country_events']:
  assert sum(nexts[e['country_id']])==e['end_population']
 state=nexts
assert state==A # exact forward replay to W91 anchored age counts
f=j('family-fixture-results.json');assert f['count']==f['passed']==32
v={'status':'independent integer cohort replay and synthetic genealogy fixtures only','countries':172,'zones':528,'current_population':500000000,'country_life_year_balance_checks':n,'migration_flow_records_checked':flows,'forward_age_counts_exact_match':True,'household_person_balance':True,'fixture_tests_passed':32,'actual_individuals_or_households_verified':False}
(O/'validation.json').write_text(json.dumps(v,indent=2)+'\n');print(v)
