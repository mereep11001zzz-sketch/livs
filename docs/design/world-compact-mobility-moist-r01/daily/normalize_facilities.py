from pathlib import Path
import json,hashlib,math
P=Path(__file__).resolve().parent;src=P.parent/'w125-facilities/facility-candidates.json';a=json.loads(src.read_text())
out=[]
for r in a['facilities']:
 assert r['terrain']=='Hstrict' and r['operating_capacity_verified'] is False and r['actual_certified_capacity'] is None
 if not r['pass']:assert r['persons_h']==r['concurrent']==0
 assert r['persons_h']<=r['original_budget']['persons_h'] and r['concurrent']<=r['original_budget']['concurrent']
 l=r['layout'];il=None
 if l.get('floors',1)>1 and r['pass']:
  il=dict(cabin_capacity=int(l['lift_passengers_per_cycle_candidate']),cycle_ticks=math.ceil(l['lift_cycle_s_candidate']/5),ground_floor_slots=l['floor_plans'][0]['desk_slots'],floor_desk_slots=[x['desk_slots'] for x in l['floor_plans']])
  assert il['ground_floor_slots']>0 and sum(il['floor_desk_slots'])>=r['concurrent']
  assert l['vertical_lift_throughput_h_candidate']>=r['persons_h']
 out.append(dict(hub_id=r['hub_id'],facility_id=r['facility_id'],node=r['node_id'],persons_h=r['persons_h'],concurrent=r['concurrent'],opening_min=r['opening_min'],geometry_screen_pass=r['pass'],actual_operation_verified=False,interior_lift=il))
(P/'facilities-adapted.json').write_text(json.dumps({'source':'w125-facilities/facility-candidates.json','source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'facilities':out},indent=2)+'\n')
print('facility candidates',len(out),'pass',sum(r['geometry_screen_pass'] for r in out),'multifloor',sum(r['interior_lift'] is not None for r in out))
