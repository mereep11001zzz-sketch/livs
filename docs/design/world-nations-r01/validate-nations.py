from pathlib import Path
import json,hashlib,copy
import numpy as np
from scipy import ndimage as ndi
P=Path(__file__).resolve().parent;D=P.parent
a=json.loads((P/'nations-review.json').read_text());r=np.load(D/'world-resources-r01/resources-candidate.npz');L=r['landmask'];M=r['mainland_reporting'];H,W=L.shape
assert hashlib.sha256(L.tobytes()).hexdigest()==a['source_hashes']['land']
assert hashlib.sha256(M.tobytes()).hexdigest()==a['source_hashes']['mainland_reporting']
names={'civilization':'world-civilization-r01/civilization-review.json','history':'world-history-r01/history-review.json','calendar':'world-calendar-r01/calendar-review.json'}
for k,p in names.items():assert hashlib.sha256((D/p).read_bytes()).hexdigest()==a['source_hashes'][k]
cv={x['id'] for x in json.loads((D/names['civilization']).read_text())['nodes']};events={x['event_id'] for x in json.loads((D/names['history']).read_text())['events']}
cc,_=ndi.label(L)
def check(a):
 countries=a['countries'];f=a['families']
 assert len(countries)==30 and len(f)==19 and a['world_country_count_target']==[150,200] and a['do_not_use_as_borders'] and a['language_or_culture_not_sole_national_identity']
 for k in ['id','name_ja','name_en','cell_id','primary_language_candidate_id']:assert len({x[k] for x in countries})==30
 fl={z:x['id'] for x in f for z in x['language_ids']}
 assert len(fl)==30 and sum(len(x['language_ids']) for x in f)==30
 assert {v['region_id'] for x in countries for v in x['history_links']}==cv
 for n in countries:
  y,x=divmod(n['cell_id'],W);assert L[y,x] and r['terrain_eligible'][y,x] and not r['seasonal_water_risk'][y,x] and M[y,x]==n['mainland_reporting']
  assert n['family_candidate_id']==fl[n['primary_language_candidate_id']] and all(k in fl for k in n['other_language_contact_candidates'])
  for v in n['history_links']:
   assert all(k in events for k in v['event_ids'])
   assert (v['relation']=='context')==n['local_predecessors_to_design']
  if n['mainland_reporting']==0:assert (cc==cc[y,x]).sum()>=100
  assert n['country_status'].startswith('prototype')
check(a)
neg=[]
for k,f in [('duplicate language ID',lambda b:b['countries'][1].update(primary_language_candidate_id=b['countries'][0]['primary_language_candidate_id'])),('invalid family',lambda b:b['countries'][0].update(family_candidate_id='MISSING')),('context as direct ancestry',lambda b:b['countries'][0]['history_links'][0].update(relation='direct')),('country count changed',lambda b:b.update(world_country_count_target=[30,30])),('prototype used as border',lambda b:b.update(do_not_use_as_borders=False))]:
 b=copy.deepcopy(a);f(b)
 try:check(b)
 except AssertionError:neg.append(k)
 else:raise AssertionError(k)
out={'status':'design data integrity only','prototypes':30,'language_varieties':30,'families':19,'island_sample_points':4,'prior_history_regions_linked':17,'needs_local_predecessor_design':sum(n['local_predecessors_to_design'] for n in a['countries']),'negative_cases_rejected':neg,'max_anchor_snap_km':max(n['anchor_distance_km'] for n in a['countries']),'source_hashes_match':True,'borders_or_actual_national_profiles_adopted':False,'image_sha256':hashlib.sha256((P/'LIVS-WORLD-NATIONS-01.png').read_bytes()).hexdigest()}
(P/'validation.json').write_text(json.dumps(out,indent=2)+'\n');print(out)
