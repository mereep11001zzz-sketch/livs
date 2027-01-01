"""Independent analytical sphere-AABB contact and deterministic path probes for R07.
Coordinates are room-local integer mm, not physical body, source diagnostic footrest excluded."""
from pathlib import Path
import json,math
P=Path(__file__).resolve().parent;X=json.loads((P/'FIXTURE-REGISTRY-INPUT.json').read_text())
def distance2(pos,b):
 return sum(max(b[i]-pos[i],0,pos[i]-b[i+3])**2 for i in range(3))
def contacts(pos,r,parts):
 return sorted(x['id'] for x in parts if 'footrest-envelope:diagnostic' not in x['id'] and distance2(pos,x['conservative_box_mm'])<=r*r)
def half(a,b):return (int(a)+int(b))//2
out=[];tests=[]
for v in X['variants']:
 p=v['parts'];name=v['layout'];probes=[]
 def add(label,x,y,z,r):
  pos=[int(x),int(y),int(z)]; cs=contacts(pos,r,p)
  probes.append({'name':label,'position_mm':pos,'radius_mm':r,'solid_contacts':cs,'hit':bool(cs)})
 # independent exact expected contact center; test 33 x 3 around xmin face.
 for part in p:
  b=part['conservative_box_mm'];mid=[half(b[i],b[i+3]) for i in range(3)]
  add(part['id']+' center',*mid,5)
  r=50
  for offset in (r-1,r,r+1):add(part['id']+' offset '+str(offset),b[0]-offset,mid[1],mid[2],r)
 add('empty near entry',200,700,200,150)
 add('empty elevated',200,1000,200,5)
 root=next(x for x in p if x['part_id']=='top');b=root['conservative_box_mm']
 x=half(b[0],b[3]);z=200
 # square axis-aligned movement: exact segment distance to each box via 3D slab, y constant,
 # which for movement along +z is separable. Inflate the sample radius by ceil(sqrt2) =2mm as bound.
 moves=[];pos=[x,700,z]
 for step in range(1,200):
  nxt=[x,700,pos[2]+50]
  # nearest z to closed movement segment, sphere radius 150. Use numeric margins independent.
  ds=[]
  for a in p:
   if 'footrest-envelope:diagnostic' in a['id']:continue
   bb=a['conservative_box_mm'];d2=max(bb[0]-x,0,x-bb[3])**2+max(bb[1]-700,0,700-bb[4])**2+max(bb[2]-nxt[2],0,pos[2]-bb[5])**2
   ds.append((a['id'],d2))
  hit=any(v<=150**2 for _,v in ds)
  guard=any(v<=152**2 for _,v in ds)
  moves.append({'step':step,'before_xz_mm':[x,pos[2]],'attempt_xz_mm':[x,nxt[2]],'exact_hit':hit,'guarded_hit':guard,'nearest_mm':math.sqrt(min(v for _,v in ds))})
  if guard:break
  pos=nxt
 assert moves[-1]['guarded_hit']
 o={'layout':name,'probes':probes,'probe_count':len(probes),'solid_hit_count':sum(r['hit'] for r in probes),'spawn_xz_mm':[x,z],'moves':moves,'expected_stop_xz_mm':[x,pos[2]],'first_guarded_contact_step':moves[-1]['step'],'actual_body_actions':0}
 out.append(o)
 (P/(name+'-contact-probes.txt')).write_text('spawn 200 200\n'+'\n'.join('probe '+' '.join(map(str,r['position_mm']+[r['radius_mm']])) for r in probes)+'\n')
 (P/(name+'-contact-walk.txt')).write_text('spawn '+str(x)+' '+str(z)+'\n'+'move 0 1\n'*(moves[-1]['step']+2))
(P/'CONTACT-ORACLE.json').write_text(json.dumps({'scope':'candidate sphere contact arithmetic; no actual body or product adoption','variants':out},ensure_ascii=False,indent=2)+'\n')
print([(x['layout'],x['probe_count'],x['solid_hit_count'],x['first_guarded_contact_step'],x['expected_stop_xz_mm']) for x in out])
