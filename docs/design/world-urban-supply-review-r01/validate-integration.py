#!/usr/bin/env python3
"""Cross-team readback, run at WORLD105 root after materialization."""
from pathlib import Path
import json,hashlib,numpy as np,sys,gzip
p=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
def j(q):return json.load(open(p/q))
def sha(q):return hashlib.sha256((p/q).read_bytes()).hexdigest()
checks={}
def check(k,v):
 checks[k]=bool(v)
 if not v:raise AssertionError(k)
g=j('global/validation.json');ig=j('global/independent-validation.json');u=j('urban/validation.json');s=j('supply/validation.json');c=j('population/validation.json');n=j('nature/WORLD105-natural-audit.json')
hubs=j('global/hubs.json');countries=j('global/countries.json');ur=j('urban/urban-review.json')
check('W105 population NPZ global',sha('population/population-candidate.npz')==g['population_npz_sha256'])
check('W105 population NPZ supply',g['population_npz_sha256']==s['population_grid_sha256'])
check('W104 screened comparison SHA',g['source_csv_sha256']==s['source_candidate_sha256']=='42f0669ed431ee1bee08d5b728fd317f064f279427e77e16926d3a2ce7449655')
check('W105 172 population aggregate',sum(x['urban'] for x in countries)==350000000 and sum(x['rural'] for x in countries)==150000000 and len(countries)==172)
check('no city ID reuse',len(set(x['hub_id'] for x in hubs))==397 and len(set(x['cell_id'] for x in hubs))==397)
check('retained old 356',ig['old_hub_id_cell_pairs']==356==sum(x['kind']=='retained' for x in hubs))
check('41 new from 30 countries',g['new_sites']==41==sum(x['new_hub_proposals'] for x in countries) and sum(x['new_hub_proposals']>0 for x in countries)==30)
check('local hub imports exact',j('urban/local-hubs-for-global.json')==j('global/local-hubs-import.json'))
loc={r['hub_id']:r['cell_id'] for r in j('urban/local-hubs-for-global.json')}
check('local hub cells exact',loc=={r['hub_id']:r['cell_id'] for r in hubs if r['kind']=='local-review'})
co={r['country_id']:r for r in countries}
check('local N08 N10 population exact',all(r['urban_population_target']==co[r['country_id']]['urban'] and r['rural_population_target']==co[r['country_id']]['rural'] for r in ur['countries']))
check('no actual local city adoption',ur['formal_adoption'] is False and ur['world_runtime_changed'] is False)
check('no authenticated actual route capacity',u['actual_capacity_tests']==u['actual_transport_tests']==0 and all(not r['actual_capacity_verified'] and not r['operational_travel_verified'] for r in hubs))
check('no quantitative validation failure',not c['failed'] and g['failed']==ig['failed']==u['failed']==s['failed']==0)
check('world water',s['world_checksums']['water_l_14d']==14*(120*350000000+80*150000000))
check('world electricity',s['world_checksums']['electricity_Wh_14d']==14*(3500*350000000+2000*150000000))
check('world food',s['world_checksums']['food_meal_eq_14d']==42*500000000)
check('world surface water overlaps zero',all(s[k][str(w)]==0 for k in ('hydrology_old_people_by_code','hydrology_new_people_by_code') for w in (1,2)))
check('source reference replay',n['source_reference_recovered_exact'] and len(n['source_overlap_all_features'])==177 and len(n['territory_172_reference_overlap'])==172)
check('15 reference overlap failures',len(n['low_overlap_lt75_source_codes'])==15)
check('10 existing country warning',len(n['low_overlap_lt75_fictional_territories'])==10)
check('P063 not geographically accepted',co['P063']['urban']==174 and co['P063']['rural']==29)
out={'scope':'cross-team saved design data only','checks':checks,'passed':len(checks),'failed':0,'team_check_counts':{'population':c['passed'],'world_hubs':g['checks'],'world_hubs_independent':ig['checks'],'local_hubs':u['check_count'],'supply':s['passed']},'nature_replay':'exact source raster/core/filled hashes separately verified','formal_adoption':False,'game_runtime_modified':False}
(p/'integration-validation.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(out)
