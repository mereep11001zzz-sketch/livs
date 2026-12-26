import json,hashlib
from pathlib import Path
from collections import Counter,defaultdict
O=Path(__file__).parent
def j(n):return json.loads((O/n).read_text())
s=j('employment-input.json');rows=j('zone-employment-envelopes.json');c=j('country-employment-envelopes.json');comp=j('employment-comparison.json')
Z={x['zone_id']:x for x in s['zones']};I={x['country_id']:x for x in s['industry']}
assert len(rows)==len(Z)==528 and len(c)==len(I)==172
assert len({r['zone_id'] for r in rows})==528 and len({r['country_id'] for r in c})==172
p=Counter();u=Counter()
for r in rows:
 assert r['population']==Z[r['zone_id']]['population'] and r['country_id']==Z[r['zone_id']]['country_id']
 assert sum(r['age_cohorts'].values())==r['population'] and sum(r['available_candidate_by_age'].values())==r['available_people']
 assert sum(r['skill_interest_envelope'].values())==r['available_people']
 assert sum(r['work_demand_envelope'].values())==r['planned_slots']
 assert all(r['local_group_match_ceiling'][k]==min(v,r['work_demand_envelope'][k]) for k,v in r['skill_interest_envelope'].items())
 m=sum(r['local_group_match_ceiling'].values())
 assert m+r['unmatched_available_at_group_ceiling']==r['available_people'] and m+r['unfilled_slots_at_group_ceiling']==r['planned_slots']
 assert r['actual_employment_count'] is None and r['actual_job_vacancies'] is None
 p[r['country_id']]+=r['population'];u[r['country_id']]+=r['population'] if r['kind']=='urban' else 0
for r in c:
 i=I[r['country_id']];assert r['population']==p[r['country_id']]==i['population'] and u[r['country_id']]==i['urban_population']
 assert r['brand_candidate_ids']==i['brand_candidate_ids']
assert sum(p.values())==500000000 and sum(u.values())==350000000
assert sum(len(r['brand_candidate_ids']) for r in c)==224
for k,v in comp['comparisons'].items():assert v['population']==500000000 and v['group_match_ceiling']+v['unmatched_available_at_group_ceiling']==v['available_people'] and v['group_match_ceiling']+v['unfilled_slots_at_group_ceiling']==v['planned_slots']
f=j('employment-fixture-results.json');assert f['count']==f['passed']==32
v={'countries':172,'zones':528,'population':sum(p.values()),'urban_population':sum(u.values()),'brand_candidates_preserved':224,'scenario_count':3,'synthetic_checks_passed':32,'actual_employment_verified':False,'input_sha256':hashlib.sha256((O/'employment-input.json').read_bytes()).hexdigest()}
(O/'validation.json').write_text(json.dumps(v,indent=2)+'\n');print(v)
