import json,gzip
from pathlib import Path
from collections import Counter,defaultdict
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import maximum_flow
O=Path(__file__).parent
def j(n):return json.loads((O/n).read_text())
rows=json.loads(gzip.decompress((O/'zone-housing-comparison.json.gz').read_bytes()))
z={r['zone_id']:r for r in j('housing-zone-input.json')['zones']};c={r['country_id']:r for r in j('country-housing-input.json')}
rpt=j('housing-review.json');gross=rpt['gross_net_area_m2_by_capacity']['gross'];group=Counter();areas=Counter()
for r in rows:
 a=z[r['zone_id']];assert r['population']==a['population'] and r['household_need']==a['household_count_candidate']
 group[r['country_id']]+=r['population'];areas[r['country_id'],r['kind']]+=r['candidate_mixed_use_footprint_m2']
 stock=r['stock_units_by_capacity'];repair=r['repair_unavailable_by_capacity'];usable=r['usable_units_by_capacity']
 assert r['gross_floor_used_candidate_m2']==sum(x*y for x,y in zip(stock,gross))<=r['gross_floor_cap_m2'] and all(s==a+b for s,a,b in zip(stock,repair,usable))
 assert sum(r['demand_groups_size_budget'])==r['household_need'] and sum(r['supply_groups_size_cost'])==sum(usable)
 for mode in ('size_only_ceiling','size_and_affordability_ceiling'):
  mat=np.zeros((38,38),dtype=np.int64)
  for i,n in enumerate(r['demand_groups_size_budget']):mat[0,1+i]=n
  for k,n in enumerate(r['supply_groups_size_cost']):mat[19+k,37]=n
  for i,n in enumerate(r['demand_groups_size_budget']):
   for k,m in enumerate(r['supply_groups_size_cost']):
    if k//3>=i//3 and (mode=='size_only_ceiling' or r['reference_costs'][k]<=r['reference_budgets'][i]):mat[1+i,19+k]=min(n,m)
  assert maximum_flow(csr_matrix(mat),0,37).flow_value==r[mode],(r['zone_id'],mode)
 m=r['size_and_affordability_ceiling']
 assert sum(r['matched_by_household_group'])==sum(r['used_by_stock_group'])==m
 assert r['household_need']==m+r['unmatched_households_at_ceiling'] and sum(usable)==m+r['unassigned_usable_units_at_ceiling']
 assert not r['actual_dwelling_ids_assigned'] and not r['actual_occupancy_or_price_verified']
assert len(rows)==len(z)==528 and len(group)==len(c)==172 and sum(group.values())==500000000
for cid,q in c.items():
 assert q['population']==group[cid]
 for k in ['urban','rural']:assert areas[cid,k]==round(q[k+'_footprint_km2']*1000000)
assert sum(r['household_need'] for r in rows)==236058650 and sum(r['special_group_residents_separate'] for r in rows)==4250000
f=j('housing-fixture-results.json');assert f['count']==f['passed']==32
v={'status':'independent design group-flow verification, no actual housing','countries':172,'zones':528,'households':236058650,'population':500000000,'independent_maxflow_checks':1056,'footprint_preserved':True,'synthetic_fixtures_passed':32,'actual_housing_verified':False}
(O/'validation.json').write_text(json.dumps(v,indent=2)+'\n');print(v)
