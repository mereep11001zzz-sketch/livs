"""Check design-slot joins. Does not verify physical locomotion or actual occupancy."""
import csv,json,hashlib
from pathlib import Path
from collections import defaultdict
P=Path(__file__).parent
d=P.parent/'w131-district/district-input.json';a=P.parent/'w131-assets/fixtures.json'
D=json.loads(d.read_text());A=json.loads(a.read_text())
rooms={r['id']:r for b in D['buildings'] for f in b['floorplans'] for r in f['rooms']}
assets={x['id']:x for x in A['fixtures']}
garden=next(b['garden'] for b in D['buildings'] if b['id']=='D-NATURE')
mapping={
 ('D-HOME','meal'):('F1:living_kitchen','table','FX03','seating unresolved; meal counted as consumption only'),
 ('D-HOME','wash'):('F1:bath','sink','FX14','one sink'),
 ('D-HOME','cook'):('F1:living_kitchen','kitchen','FX06','one worktop'),
 ('D-HOME','rest_minigame'):('F1:living_kitchen','chair','FX02','one chair'),
 ('D-HOME','rest_plain'):('F1:bedroom','bed','FX05','bedroom assignment below'),
 ('D-WORK','work'):('F1:workshop','workbench','FX08','one bench'),
 ('D-WORK','lunch_packed'):('F1:staff','desk','FX03','seat not established'),
 ('D-STORE','purchase'):('F1:checkout','counter','FX07','one transaction simultaneously'),
 ('D-STORE','shift'):('F1:checkout','counter','FX07','staff provision, not second transaction'),
 ('D-SCHOOL','school'):('F1:classroom_A','desk','FX03','one of three desks; chair not specified'),
 ('D-SCHOOL','shift'):('F1:classroom_A','desk','FX03','teacher desk separate'),
 ('D-SCHOOL','lunch_packed'):('F1:classroom_A','desk','FX03','seat not established'),
 ('D-CLINIC','consult'):('F1:exam','exam_couch','FX09','one client'),
 ('D-CLINIC','shift'):('F1:exam','desk',None,'staff desk; no registered FX03 for clinic'),
 ('D-SERVICE','shift'):('F1:desk','counter','FX10','staff provision'),
 ('D-SERVICE','ride'):('F1:waiting','chair','FX02','wait seats only; one ride seat synthetic'),
 ('D-SERVICE','leisure'):('F1:waiting','chair','FX02','not asserting all leisure actors seated'),
 ('D-SPORT','exercise'):('F1:movement',None,None,'movement zones; no bench assumed'),
 ('D-NATURE','leisure'):('garden','garden_bench','FX12','outdoor bench candidate')
}
rows=list(csv.DictReader(open(P/'event-log.csv')))
slots=[];resource_claims=defaultdict(list)
for x in rows:
 b=x['place_id'];act=x['action'];s,typ,fx,notes=mapping[(b,act)]
 if act=='rest_plain':
  if int(x['start_min'])<1380:s='F1:bedroom'
  else:s={'aya':'F1:bedroom','ren':'F2:bedroom_A','mio':'F2:bedroom_B'}[x['actor_id'].split('-')[-1]]
 rid=b+':'+s
 if s=='garden':
  r=None;items=[garden['bench']];door=None
 else:
  r=rooms[rid];items=[i for i in r['items'] if i['type']==typ];door=r['door']
 if fx:assert b in assets[fx]['places'],(b,fx)
 if typ:assert items,rid
 item=items[0] if items else None
 diff=None
 if fx and item:
  x0,z0,x1,z1=item['bbox'];foot=sorted([x1-x0,z1-z0]);target=sorted(assets[fx]['dimensions_m'][:2]);diff=max(abs(i-j) for i,j in zip(foot,target))
 if act in ['wash','cook','purchase','consult','rest_minigame','rest_plain','work'] and x['status']=='ok':
  resource_claims[(x['scenario'],rid,typ)].append((int(x['start_min']),int(x['end_min'])))
 slots.append(dict(scenario=x['scenario'],actor_id=x['actor_id'],action=act,requested_min=x['requested_min'],start_min=x['start_min'],end_min=x['end_min'],status=x['status'],place_id=b,room_id=rid,door_design_ref=(rid+':door' if door else ''),fixture_id=fx or '',item_type=typ or '',item_footprint_m=(json.dumps(item['bbox']) if item else ''),footprint_max_diff_m=(round(diff,6) if diff is not None else ''),notes=notes))
for k,claims in resource_claims.items():
 claims.sort()
 assert all(i[1]<=j[0] for i,j in zip(claims,claims[1:])),k
assert len(slots)==len(rows)
with (P/'room-action-bridge.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(slots[0]));w.writeheader();w.writerows(slots)
out=dict(status='design-room-reference-and-exclusive-slots-only',source_sha256={str(x.relative_to(P.parent)):hashlib.sha256(x.read_bytes()).hexdigest() for x in (a,d)},rows=len(slots),room_refs=len(set(x['room_id'] for x in slots)),fixture_refs=sorted(set(x['fixture_id'] for x in slots)-{''}),exclusive_resource_groups=len(resource_claims),exclusive_resource_claims=sum(map(len,resource_claims.values())),overlap_groups=0,footprint_differences=sorted(set((x['room_id'],x['fixture_id'],x['footprint_max_diff_m']) for x in slots if isinstance(x['footprint_max_diff_m'],float) and x['footprint_max_diff_m']>.001)),unverified=['physical indoor paths and vertical travel','dining has one modeled chair but three diners; body posture and seating unverified','asset layer actual placement rotation and clearance; dimensions not automatically overridden','room occupancy and emergency egress capability','fixture type has not been instantiated as production entity','driver and ride outside building synthetic','exercise body dynamics','room permissions and facility access after-hours'])
(P/'room-bridge-results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(out)
