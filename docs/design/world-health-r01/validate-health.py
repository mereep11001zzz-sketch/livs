from pathlib import Path
from collections import Counter
import json,gzip,sys
O=Path(__file__).parent
def j(p):return json.loads(Path(p).read_text())
src=j(O/'health-input.json');Z={x['zone_id']:x for x in src['zones']};rpt=j(O/'health-review.json');rows=json.loads(gzip.decompress((O/'zone-health-envelopes.json.gz').read_bytes()));rs=j(O/'referral-route-surveys.json')
assert len(rows)==len(Z)==len(rs)==528
assert Counter(r['kind'] for r in rows)=={'urban':356,'rural':172}
assert sum(r['population'] for r in rows if r['kind']=='urban')==350000000
assert sum(r['population'] for r in rows if r['kind']=='rural')==150000000
assert len(set(x['country_id'] for x in rows))==172 and sum(x['population'] for x in rows)==500000000
c=Counter()
for r in rows:
 z=Z[r['zone_id']];assert r['population']==z['population'] and r['age_cohorts']==z['age_cohorts']
 assert sum(r['workload_points_allocated'].values())<=r['workload_points_available_test']
 used=0
 for k,s in rpt['services'].items():
  d=r['request_envelope'][k];m=r['service_ceiling'][k];c[k]+=d
  assert r['kind']==z['kind']
  assert r['equipment_limit_test'][k]==(d*rpt['scenarios']['base']['equipment_'+r['kind']]+50)//100
  assert r['access_limit_test'][k]==(d*rpt['scenarios']['base']['access_'+r['kind']]+50)//100
  assert r['staff_limit'][k]==r['workload_points_allocated'][k]//s['work_points']
  assert m==min(d,r['staff_limit'][k],r['equipment_limit_test'][k],r['access_limit_test'][k])
  assert m+r['unconnected_at_ceiling'][k]==d;used+=m*s['work_points']
 assert used+r['workload_points_unused_test']==r['workload_points_available_test']
 assert not r['actual_staff_facility_or_patient_assigned']
assert c['primary']+c['specialist']==50000000
D=Path(sys.argv[1]);links={a['id']:a for p in ['road-corridors.json','sea-corridors.json'] for a in j(D/'world-transport-r01'/p)}
count=0
for r in rs:
 route=r['route']
 if not route:continue
 prev=r['local_hub']
 for leg in route['legs']:
  e=links[leg['route_id']];assert e['from_country']==e['to_country']==r['country_id']
  if e['mode']=='road':assert set(e['crossed_territories'])=={r['country_id']}
  assert prev==leg['from'] and {leg['from'],leg['to']}=={e['from_hub'],e['to_hub']} and leg['length_km']==e['length_km']
  prev=leg['to'];count+=1
 assert prev==r['specialist_hub_survey'] and abs(sum(l['length_km'] for l in route['legs'])-route['length_km'])<.001
assert count==rpt['route_leg_references']
f=j(O/'health-fixture-results.json');assert f['count']==f['passed']==32
v={'countries':172,'zones':528,'population':500000000,'service_types':6,'zone_service_checks':3168,'referral_leg_checks':count,'clinic_request_envelope_preserved':50000000,'normalized_zone_kind_counts':{'urban':356,'rural':172},'normalized_zone_population':{'urban':350000000,'rural':150000000},'staff_points_not_double_allocated':True,'synthetic_checks_passed':32,'actual_health_capacity_verified':False}
(O/'validation.json').write_text(json.dumps(v,indent=2)+'\n');print(v)
