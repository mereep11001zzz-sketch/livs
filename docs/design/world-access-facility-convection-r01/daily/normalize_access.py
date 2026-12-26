from pathlib import Path
import json,hashlib
P=Path(__file__).resolve().parent;src=P.parent/'w124-access/network-candidate.json'; a=json.loads(src.read_text())
out=[]
for p in a['pilots']:
 if p['terrain']!='Hstrict':continue
 cities=[]
 for e in p['added_edges']:
  if not e['geometry_pass']:continue
  kind=e['kind']; assert kind in ['stairs','ramp','path','bridge']
  assert e['structure_verified'] is False and e['ground_verified'] is False and e['capacity_verified'] is False
  if kind=='ramp':
   assert e['max_segment_grade_pct']<=7.5+1e-9 and e['parameters']['max_rise_per_run_m']<=.75+1e-8 and e['parameters']['width_clear_m']>=1.8
  cities.append(dict(id=e['id'],a=e['from'],b=e['to'],length_km=e['length_m']/1000,grade=(e['max_segment_grade_pct'] or 0)/100,modes=['walk'],access_class=kind,geometry_pass=True,stepfree_pass=kind=='ramp',persons_h={'walk':e['provisional_persons_per_hour']},kmh=e['planned_speed_m_s']*3.6,structural_and_ground_unverified=True))
 out.append(dict(hub_id=p['hub_id'],nodes=p['new_nodes'],edges=cities))
(P/'access-adapted.json').write_text(json.dumps({'source':'w124-access/network-candidate.json','source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'pilots':out},indent=2)+'\n')
print('candidate geometry edges',sum(len(x['edges']) for x in out))
