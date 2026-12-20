"""Reopen the reviewed master. Write Godot coordinates, rest pivots and sparse deltas."""
from pathlib import Path
import sys,struct,json
import bpy,numpy as np
from mathutils.kdtree import KDTree
out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
sys.path.insert(0,str(Path(__file__).parent))
from pinch import opposition
from segments import Blueprint
out.mkdir(parents=True,exist_ok=True)
def coord(c):return [c[0],c[2],-c[1]]
def write(x,typ='f'):
 b=np.asarray(x,dtype='<'+typ).tobytes()
 file.write(struct.pack('<I',len(b)));file.write(b)
def meta(d):
 b=json.dumps(d,separators=(',',':')).encode()
 file.write(struct.pack('<I',len(b)));file.write(b)
def thenar(tri,choices):
 # Split each crease quad across the same diagonal at both resolutions.
 # Preserve winding and all other vertex data including opposition weights.
 for quad in choices:
  vertices=set(quad)
  a,b=quad[:2]
  selected=[i for i,face in enumerate(tri) if all(v in vertices for v in face)]
  assert len(selected)==2 and len(set(tri[selected[0]])|set(tri[selected[1]]))==4
  s,t=selected
  if a in tri[s] and b in tri[s]:continue
  edges=[(v,f[(i+1)%3]) for f in (tri[s],tri[t]) for i,v in enumerate(f)]
  loop={i:j for i,j in edges if (j,i) not in edges}
  assert loop[loop[a]]==b
  tri[s]=[a,loop[a],b]
  tri[t]=[b,loop[b],a]
 return tri
def emit(o,small=False):
 src=o.data
 mapping=np.arange(len(src.vertices))
 mesh=src
 bed=src.shape_keys.key_blocks.get('FlexorBed') if src.shape_keys else None
 if bed:bed.value=0.
 if small:
  proxy=bpy.data.objects.new('test',src);bpy.context.scene.collection.objects.link(proxy)
  mod=proxy.modifiers.new('Budget','DECIMATE');mod.ratio=(.535 if sex=="M" else .59) if pinch else .47
  if pinch and o.name.startswith('Skin'):
   # Match the P2.36 reduction above 225 mm instead of reallocating
   # forefoot detail from the shoulders and hips of the reduced cage.
   if 'Toe1L' in names:
    mod.ratio={'M':.58867151,'F':.63495278,'MX':.58398944,'FX':.63291073}[sex+('X' if alt else '')]
   if 'WrapL' in names:
    mod.ratio={'M':.60738850,'F':.68126541,'MX':.60163248,'FX':.67838085}[sex+('X' if alt else '')]
   # Preserve topology of the contact hand while decimating the rest.
   proxy.data=src.copy()
   for g in o.vertex_groups:proxy.vertex_groups.new(name=g.name)
   mask=proxy.vertex_groups.new(name='BudgetMask')
   # Preserve the distribution below 1.37m on these specific masters.
   # Ratios calibrated using Blender 4.4.0. Check world positions again
   # after any topology change rather than assuming the count is enough.
   if not alt and 'skull' in bpy.data.objects['Structure'+sex]:
    mod.ratio=.6062341995239258 if sex=='M' else .734251741886139
   elif alt and not growth and sex=='F':
    mod.ratio=.7017128782272339
   keep=src.attributes['ProtectedFace'].data
   cavity=set(o.get("oral_cavity",[]))
   def anterior(v):
    z=arm.data.bones['Ribs'].head_local.z
    shoulder=arm.data.bones['ArmL'].head_local
    hip=arm.data.bones['ThighL'].head_local
    x,y,h=abs(v.co.x),v.co.y,v.co.z
    # Preserve the five web spaces and plantar contact faces. A coarse
    # triangle across an MTP joint can cut the moving support pad.
    # Avoid bridging the philtrum to the nasal sill under negative
    # nose, lip and age edits. Keep these short loops on both F rigs.
    if sex=="F" and v.index in cavity and y>-.085:return True
    if sex=='F' and 1.482<h<1.531 and x<.039 and y<-.088:return True
    if 'Toe1L' in names and h<.079 and -y>.041:return True
    if sex=="M" and "Toe1L" in names and .071<h<.135 and x<.081 and -.012<y<.048:return True
    # Protect the flexion crease against long bridges across the joint.
    if 'WrapL' in names:
     dy=h-arm.data.bones['ShinL'].head_local.z
     if sex=='F' and -.108<dy<.105:return True
     if sex=='M' and abs(dy)<.068 and -.038<y<.04:return True
    if not alt and x>shoulder.x-.052 and shoulder.z-.23<h<shoulder.z+.06:return True
    if sex=="M":return x<.194 and -.14<h-z<.185 and y<.036
    if abs(x-shoulder.x)<.063 and -.13<h-shoulder.z<.055:return True
    if abs(x-hip.x)<.045 and .005<h-hip.z<.113 and y<-.035:return True
    if abs(h-arm.data.bones['FootL'].head_local.z)<.042:return True
    return x<.194 and -.14<h-z<.185 and y<.036
   mask.add([v.index for v in src.vertices if not anterior(v) and not keep[v.index].value and v.index!=802 and (abs(v.co.x)<.204 or v.co.z>1.29) and not (abs(v.co.x)<.065 and .75<v.co.z<.99)],1.,'REPLACE')
   mod.vertex_group=mask.name
   mod.vertex_group_factor=1.
  deps=bpy.context.evaluated_depsgraph_get()
  mesh=proxy.evaluated_get(deps).to_mesh()
  kd=KDTree(len(src.vertices))
  for v in src.vertices:kd.insert(v.co,v.index)
  kd.balance()
  mapping=np.array([kd.find(v.co)[1] for v in mesh.vertices])
 if growth and small:
  from growth_contact import clean_surface
  clean_surface(mesh)
 if bed:
  # Collapse the constant preview into bind after mapping, so reduction and
  # the posed sculpt reference keep their P2.56c vertex correspondence.
  neutral=np.array([v.co[:] for v in mesh.vertices])
  step=np.array([v.co[:] for v in bed.data])-np.array([v.co[:] for v in src.vertices])
  if not small:mesh=src.copy()
  mesh.vertices.foreach_set('co',(neutral+step[mapping]).astype('f').ravel())
  mesh.update()
 mesh.calc_loop_triangles()
 write([coord(v.co) for v in mesh.vertices])
 write([coord(v.normal) for v in mesh.vertices])
 groups={g.index:names.index(g.name) for g in o.vertex_groups}
 bones=[];weights=[]
 for k in mapping:
  gs=sorted([(g.weight,groups[g.group]) for g in src.vertices[int(k)].groups],reverse=True)[:4]
  if growth and .47<src.vertices[int(k)].co.z<.65:
   p=src.vertices[int(k)].co
   total=sum(w for w,i in gs if names[i].startswith('Thigh'))
   if total>0 and abs(p.x)<.044:
    f=min(1.,max(.0,.5+.5*p.x/.044))
    left=f*f*(3-2*f)
    gs=[(w,i) for w,i in gs if not names[i].startswith('Thigh')]
    gs=sorted(gs+[(total*left,names.index('ThighL')),(total*(1.-left),names.index('ThighR'))],reverse=True)[:4]
  if growth and src.vertices[int(k)].co.z<.35:
   assert not any(names[i].startswith(('Hand','Digit','Tip','Dip','Mcp')) for w,i in gs)
  if not growth and o.name.startswith('Skin'):
   if k in pinch and 'Dip1L' not in names:gs=pinch[k]
   point=src.vertices[int(k)].co
   if point.z<.60:
    gs=[(x,i) for x,i in gs if not names[i].startswith(('Hand','Digit','Tip','Dip','Mcp'))]
   # Across the midline an exclusive left/right assignment shears the skin.
   if .78<point.z<1.08 and abs(point.x)<.054:
    joint=sum(w for w,i in gs if names[i].startswith('Thigh'))
    if joint>0:
     width=.054*min(1.,(point.z-.78)/.055)
     f=max(0.,min(1.,.5+.5*point.x/width))
     left=f*f*(3-2*f)
     gs=[(w,i) for w,i in gs if not names[i].startswith('Thigh')]
     gs.extend([(joint*left,names.index('ThighL')),(joint*(1-left),names.index('ThighR'))])
     gs=sorted(gs,reverse=True)[:4]
  if not growth:
   # Add a twist helper below the elbow without changing the IK chain.
   split=[]
   for w,i in gs:
    if names[i] in ('ForeL','ForeR') and 'Roll'+names[i][-1] in names:
     side=names[i][-1]
     start=arm.data.bones[names[i]].head_local
     axis=arm.data.bones['Hand'+side].head_local-start
     t=max(0.,min(1.,(((src.vertices[int(k)].co-start).dot(axis)/axis.length_squared)-.17)/.67))
     f=t*t*(3-2*t)
     if f>0:split.append((w*f,names.index('Roll'+side)))
     w*=1-f
    if w>0:split.append((w,i))
   gs=sorted(split,reverse=True)[:4]
  a=sum(w for w,i in gs);assert a>.75, (o.name,k,a)
  bones.append([i for w,i in gs]+[0]*(4-len(gs)))
  weights.append([w/a for w,i in gs]+[0.]*(4-len(gs)))
 write(bones,'i');write(weights)
 triangles=[list(t.vertices)[::-1] for t in mesh.loop_triangles]
 if "thenar_diagonals" in o:
  inverse=dict(zip(mapping,range(len(mapping))))
  choices=[[inverse[j] for j in face] for face in json.loads(o["thenar_diagonals"])]
  thenar(triangles,choices)
 write(triangles,'i')
 keys=list(src.shape_keys.key_blocks)[1:] if src.shape_keys else []
 keys=[k for k in keys if k.name not in ("Open","FlexorBed")] # Blender preview only. The runtime hinge drives the jaw.
 face=not growth and o.name.startswith('Skin')
 meta([k.name for k in keys]+(['Pigment','Points'] if face else []))
 if keys:
  base=np.array([coord(v.co) for v in src.vertices])
  # Evaluate the smooth part on the actual reduced cage. Keep any hand edits
  # on top of the procedural field through the original nearest vertex map.
  correction={}
  if face and small:
   model=Blueprint(sex)
   before=model.fields(np.array([v.co[:] for v in src.vertices])*1000)
   after=model.fields((neutral if bed else np.array([v.co[:] for v in mesh.vertices]))*1000)
   if src.shape_keys.key_blocks.get("HeelSeat"):
    from extremities import foot_fields,game
    foot=game(arm.data.bones['FootL'].head_local)
    def distal(v):
     return {k:q[:,[0,2,1]]*[1,-1,1] for k,q in foot_fields(game([x.co[:] for x in v]),sex,foot[1],foot[0]).items()}
    before.update(distal(src.vertices))
    after.update(distal(mesh.vertices))
   for name,field in after.items():
    q=(field-before[name][mapping])*.001
    correction[name]=q[:,[0,2,1]]*[1,1,-1]
  for k in keys:
   ref=base
   if k.name in ('SculptReach','SculptCarry'):
    # A sculpt is a posed example. Only send edits relative to its frozen reference.
    ref=np.array([coord(v.vector) for v in src.attributes[k.name+'Reference'].data])
   full=np.array([coord(v.co) for v in k.data])-ref
   if ref is not base:
    origin=np.array(coord(arm.data.bones['ForeL'].head_local))
    outside=np.linalg.norm(base-origin,axis=1)>.125
    if np.any(np.linalg.norm(full[outside],axis=1)>1.e-6):
     raise ValueError('Elbow sculpt outside supported zone: '+k.name)
   delta=full[mapping]
   if k.name=='BellyGrip' and not alt and (face or o.name.startswith('Support')):
    from contraction import transfer
    owners=(np.array(weights)*(np.array(bones)==names.index('ArmL'))).sum(axis=1)
    moved=transfer(sex,'Skin' if face else 'Support',np.array([v.co[:] for v in mesh.vertices])*1000.,owners)
    delta=moved[:,[0,2,1]]*[.001,.001,-.001]
   if k.name=='Quadriceps' and small and face and 'thigh' in arm:
    from thigh import transfer
    # Evaluate the actual coarse point. A nearby fine vertex can sit in
    # the next compartment, especially on the anterior/lateral boundary.
    quad=transfer(sex,np.array([v.co[:] for v in mesh.vertices])*1000.)
    delta=quad[:,[0,2,1]]*[.001,.001,-.001]
   if k.name in correction and not (sex=='M' and k.name=='Ankle'):delta+=correction[k.name]
   ii=np.flatnonzero(np.linalg.norm(delta,axis=1)>1.e-6)
   write(ii,'i');write(delta[ii])
 if face:
  paint=src.color_attributes['Pigment'].data
  colors=np.array([list(v.color)[:3] for v in paint])[mapping]
  active=np.flatnonzero(colors.min(1)<.999)
  write(active,'i');write(colors[active])
  target=list(arm['landmarks'])
  inverse=dict(zip(mapping,range(len(mapping))))
  assert all(i in inverse for i in target),[i for i in target if i not in inverse]
  write([inverse[i] for i in target],'i')
  write(np.zeros((len(target),3)))
 print(o.name,'far' if small else 'near',len(mapping),len(mesh.loop_triangles),len(keys))
 if small:bpy.data.objects.remove(proxy,do_unlink=True)
growth=Path(bpy.data.filepath).stem=='Growth'
alt=growth or Path(bpy.data.filepath).stem=='Forearm'
for sex in ('M' if growth else 'MF'):
 arm=bpy.data.objects['Drive.'+sex]
 names=[b.name for b in arm.data.bones]
 with (out/('Growth.bin' if growth else sex+('X' if alt else '')+'.bin')).open('wb') as file:
  bones=[[b.name,b.parent.name if b.parent else '',coord(b.head_local)] for b in arm.data.bones]
  pinch={};extra={}
  if not growth:
   skin=bpy.data.objects['Skin'+sex].data
   skin.calc_loop_triangles()
   pinch,extra=opposition(sex,np.array([coord(v.co) for v in skin.vertices]),
    np.array([list(t.vertices)[::-1] for t in skin.loop_triangles]),bones)
  face={} if growth else dict(center=coord(arm['socket']),radius=arm['radius'],hinge=coord(arm['hinge']),degrees=arm['degrees'])
  offsets=json.loads(arm.get("segment_offsets","{}"))
  if not growth:
   for side in 'LR':
    if 'Hand'+side not in names:continue
    parent='Fore'+side
    helper='Roll'+side
    bones.append([helper,parent,bones[names.index(parent)][2]])
    names.append(helper)
    for changes in offsets.values():
     if parent in changes:changes[helper]=changes[parent]
  cranial={}
  if not alt and 'skull' in bpy.data.objects['Structure'+sex]:
   skull=json.loads(bpy.data.objects['Structure'+sex]['skull'])
   parts=skull['parts']
   cranial['cranium']={d:[parts['Condyle'+d][0],parts['Facet'+d][1]-14] for d in 'LR'}
   assert max(max(v) for v in cranial['cranium'].values())+14<=1946
  meta(dict(**cranial,**({"thigh":json.loads(arm["thigh"])} if "thigh" in arm else {}),**({"knee":json.loads(arm["knee"])} if "knee" in arm else {}),**({"foot_paths":json.loads(arm["foot_paths"])} if "foot_paths" in arm else {}),**({"arm_paths":json.loads(arm["arm_paths"]),"arm_bindings":json.loads(arm["arm_bindings"])} if "arm_paths" in arm else {}),segments=offsets,bones=bones,pinch=extra,face=face,eye=coord(arm['eye']),crown=coord(arm['crown'])))
  for small in [False,True]:emit(bpy.data.objects['Skin'+sex],small)
  if alt:continue
  for name in ['Structure','Muscle','Support']:emit(bpy.data.objects[name+sex])
