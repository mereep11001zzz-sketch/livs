from pathlib import Path
import json,hashlib
P=Path(__file__).resolve().parent;src=P.parent/'w124-facilities/facility-candidates.json';a=json.loads(src.read_text())
out=[]
for r in a['facilities']:
 assert r['terrain']=='Hstrict' and r['operating_capacity_verified'] is False and r['actual_certified_capacity'] is None
 if not r['pass']:assert r['persons_h']==r['concurrent']==0
 assert r['persons_h']<=r['original_budget']['persons_h'] and r['concurrent']<=r['original_budget']['concurrent']
 out.append(dict(hub_id=r['hub_id'],facility_id=r['facility_id'],node=r['node_id'],persons_h=r['persons_h'],concurrent=r['concurrent'],opening_min=r['opening_min'],geometry_screen_pass=r['pass'],actual_operation_verified=False))
(P/'facilities-adapted.json').write_text(json.dumps({'source':'w124-facilities/facility-candidates.json','source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'facilities':out},indent=2)+'\n')
print('facility candidates',len(out),'pass',sum(r['geometry_screen_pass'] for r in out))
