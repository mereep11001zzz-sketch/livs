from pathlib import Path
import json,hashlib,math,sys
P=Path(__file__).resolve().parent;src=P.parent/'w125-access'/('conflict-pruned-network.json' if '--pruned' in sys.argv else 'compact-network.json');a=json.loads(src.read_text())
out=[]
for p in a['pilots']:
 if p['terrain']!='Hstrict':continue
 cities=[]
 assert p['replaces_W124_additions']
 for e in p['added_edges']:
  if not e['geometry_pass']:continue
  kind=e['kind'];assert kind in ['stairs','ramp','path','bridge','inclined_lift']
  assert e['structure_verified'] is False and e['ground_verified'] is False and e['capacity_verified'] is False
  if kind=='ramp':assert e['max_segment_grade_pct']<=7.5+1e-9
  d=dict(id=e['id'],a=e['from'],b=e['to'],length_km=e['length_m']/1000,grade=(e['max_segment_grade_pct'] or 0)/100,modes=['walk'],access_class='lift' if kind=='inclined_lift' else kind,geometry_pass=True,stepfree_pass=bool(e['stepfree_candidate']),persons_h={'walk':e['provisional_persons_per_hour']},kmh=e['planned_speed_m_s']*3.6,structural_and_ground_unverified=True)
  if kind=='inclined_lift':
   c=e['cycle'];assert c['single_cabin'] and c['shared_two_direction_total']
   tt=math.ceil(c['travel_seconds_one_way']/5);dt=math.ceil(c['dwell_seconds_each_terminal']/5);hd=2*(tt+dt)
   d.update(lift_cabin_capacity=int(c['cabin_persons']),lift_direction_headway_ticks=hd,lift_travel_ticks=tt,lift_opening_min=c['opening_minutes'])
   assert 2*d['lift_cabin_capacity']*720/hd<=c['shared_persons_per_hour']+1e-8
  cities.append(d)
 out.append(dict(hub_id=p['hub_id'],nodes=p['new_nodes'],edges=cities))
(P/('access-pruned-adapted.json' if '--pruned' in sys.argv else 'access-adapted.json')).write_text(json.dumps({'source':str(src.relative_to(P.parent)),'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'scope':'Unverified compact alternative edges only; joint corridor conflicts remain unresolved. Evacuation stairs are not public routes. Lift seconds rounded up to 5s, actual alternating schedule 05:00–23:00.','pilots':out},indent=2)+'\n')
print('candidate geometry edges',sum(len(x['edges']) for x in out),'lift',sum(e['access_class']=='lift' for x in out for e in x['edges']))
