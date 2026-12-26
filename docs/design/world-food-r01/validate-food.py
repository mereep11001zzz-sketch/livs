import json,csv
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parent
def read(n):return json.loads((D/n).read_text())
P=read('country-food-candidates.json');Z=read('food-demand-zones.json')
X=np.load(D/'food-land-comparison.npz');b=X['eligibility_bits'];a=X['exclusive_candidate_use'];f=X['forest_context_survey_only']
assert a.shape==b.shape==f.shape==(1500,3000);assert not np.any((a>0)&f)
assert not np.any((a>0)&(b==0)) and a.max()<=6
keys=['cool_grain','warm_grain','root_crop','vegetables_pulses','orchard','pasture']
for i,k in enumerate(keys):assert np.count_nonzero(a==i+1)==sum(p['allocated_candidate_cells'][k] for p in P) and not np.any((a==i+1)&((b&(1<<i))==0))
assert len(P)==172 and len(Z)==528 and len({x['zone_id'] for x in Z})==528
for p in P:
 g=[z for z in Z if z['country_id']==p['country_id']]
 assert sum(z['population'] for z in g)==p['population']
 assert sum(z['grocery_meal_envelope_14d'] for z in g)==p['grocery_meal_envelope_14d']
 assert sum(z['restaurant_meal_envelope_14d'] for z in g)==p['restaurant_meal_envelope_14d']
 assert sum(p['allocated_candidate_cells'].values())<=p['comparison_cap_cells']
 assert p['actual_crop_yield'] is None and not p['actual_food_adequacy_verified']
assert sum(z['total_meal_envelope_14d'] for z in Z)==21000000000
assert all(z['total_meal_envelope_14d']==z['population']*42 for z in Z)
links=read('food-logistics-review.json')
assert len(links)==673 and len({x['id'] for x in links})==673 and all(not x['actual_trade_verified'] for x in links)
out={'exclusive_cells_replayed':int(np.count_nonzero(a)),'eligibility_errors':0,'forest_survey_overlap':0,'countries_reconciled':len(P),'demand_zones_reconciled':len(Z),'meal_total':21000000000,'actual_supply_verified':0,'logistics_references':len(links)}
(D/'food-validation.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(out)
