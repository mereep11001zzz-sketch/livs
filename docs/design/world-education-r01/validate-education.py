import json,gzip
from pathlib import Path
from collections import Counter,defaultdict
O=Path(__file__).parent
def j(n):return json.loads((O/n).read_text())
src=j('education-demographic-input.json');age={r['country_id']:r['age_counts_0_to_99_plus_100'] for r in src['country_age_counts']};Z={r['zone_id']:r for r in src['zones']};rows=json.loads(gzip.decompress((O/'zone-education-envelopes.json.gz').read_bytes()))
rpt=j('education-review.json');stage=rpt['stages'];bycountry=defaultdict(Counter)
assert len(rows)==len(Z)==528 and len(age)==172
assert Counter(r['kind'] for r in rows)=={'urban':356,'rural':172}
assert sum(r['population'] for r in rows if r['kind']=='urban')==350000000
assert sum(r['population'] for r in rows if r['kind']=='rural')==150000000
for r in rows:
 z=Z[r['zone_id']];assert r['population']==z['population'] and r['household_candidate_count']==z['household_candidate_count'] and r['special_group_residents']==z['special_group_residents']
 bycountry[r['country_id']].update(r['age_youth_bands'])
 assert r['kind']==z['kind'] and sum(r['age_youth_bands'].values())==z['age_cohorts']['0_17']
 cfg=rpt['scenarios']['base']; knd=r['kind']
 for k,d in r['stage_demand_seats'].items():
  assert r['stage_room_seats_test'][k]==(d*cfg[knd]+50)//100
  assert r['stage_access_ceiling_test'][k]==(d*cfg['access_'+knd]+50)//100
 assert r['stage_demand_seats']['childcare']==(r['age_youth_bands']['0_5']*(40 if knd=='urban' else 30)+50)//100
 assert r['stage_demand_seats']['tertiary']==(z['age_cohorts']['18_29']*(35 if knd=='urban' else 22)+50)//100
 assert sum(r['staff_allocated_by_stage'].values())<=r['qualified_teaching_FTE_test_available']
 for k,n in zip(stage,rpt['students_per_FTE_test']):
  assert r['stage_teaching_seats_test'][k]==r['staff_allocated_by_stage'][k]*n
  d=r['stage_demand_seats'][k];m=r['stage_service_ceiling'][k]
  assert m==min(d,r['stage_room_seats_test'][k],r['stage_teaching_seats_test'][k],r['stage_access_ceiling_test'][k]) and m+r['unserved_seats_at_ceiling'][k]==d
 assert sum(r['adult_training_module_role_candidates'].values())==r['stage_demand_seats']['adult_training']
 assert not r['actual_school_teacher_or_student_assigned']
for cid,c in bycountry.items():
 a=age[cid];assert [c[k] for k in ['0_5','6_11','12_14','15_17']]==[sum(a[:6]),sum(a[6:12]),sum(a[12:15]),sum(a[15:18])]
for k,r in rpt['comparisons'].items():assert r['total_demand_seats']==r['total_service_ceiling']+r['total_unserved_seats'] and sum(r['staff_allocated_by_stage'].values())<=r['qualified_teaching_FTE_test_available']
assert sum(r['population'] for r in rows)==500000000
f=j('education-fixture-results.json');assert f['count']==f['passed']==32
v={'countries':172,'zones':528,'population':500000000,'stage_count':7,'scenario_count':4,'zone_stage_checks':528*7,'country_age_cohorts_exact':True,'normalized_zone_kind_counts':{'urban':356,'rural':172},'normalized_zone_population':{'urban':350000000,'rural':150000000},'zone_policy_inputs_checked':True,'teacher_FTE_not_double_allocated':True,'synthetic_tests_passed':32,'actual_education_capacity_verified':False}
(O/'validation.json').write_text(json.dumps(v,indent=2)+'\n');print(v)
