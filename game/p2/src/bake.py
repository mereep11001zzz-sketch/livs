"""Reopen the reviewed master. Write Godot coordinates, rest pivots and sparse deltas."""
from pathlib import Path
import sys,struct,json
import bpy,numpy as np
from mathutils.kdtree import KDTree
out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
sys.path.insert(0,str(Path(__file__).parent))
from pinch import opposition
out.mkdir(parents=True,exist_ok=True)
def coord(c):return [c[0],c[2],-c[1]]
def write(x,typ='f'):
 b=np.asarray(x,dtype='<'+typ).tobytes()
 file.write(struct.pack('<I',len(b)));file.write(b)
def meta(d):
 b=json.dumps(d,separators=(',',':')).encode()
 file.write(struct.pack('<I',len(b)));file.write(b)
def emit(o,small=False):
 src=o.data
 mapping=np.arange(len(src.vertices))
 mesh=src
 if small:
  proxy=bpy.data.objects.new('test',src);bpy.context.scene.collection.objects.link(proxy)
  mod=proxy.modifiers.new('Budget','DECIMATE');mod.ratio=.535 if pinch else .47
  if pinch and o.name.startswith('Skin'):
   # Preserve topology of the contact hand while decimating the rest.
   proxy.data=src.copy()
   for g in o.vertex_groups:proxy.vertex_groups.new(name=g.name)
   mask=proxy.vertex_groups.new(name='BudgetMask')
   keep=src.attributes['ProtectedFace'].data
   def anterior(v):
    z=arm.data.bones['Ribs'].head_local.z
    return abs(v.co.x)<.194 and -.14<v.co.z-z<.185 and v.co.y<.036
   mask.add([v.index for v in src.vertices if not anterior(v) and not keep[v.index].value and v.index!=802 and (abs(v.co.x)<.204 or v.co.z>1.29) and not (abs(v.co.x)<.065 and .75<v.co.z<.99)],1.,'REPLACE')
   mod.vertex_group=mask.name
   mod.vertex_group_factor=1.
  deps=bpy.context.evaluated_depsgraph_get()
  mesh=proxy.evaluated_get(deps).to_mesh()
  kd=KDTree(len(src.vertices))
  for v in src.vertices:kd.insert(v.co,v.index)
  kd.balance()
  mapping=np.array([kd.find(v.co)[1] for v in mesh.vertices])
 mesh.calc_loop_triangles()
 write([coord(v.co) for v in mesh.vertices])
 write([coord(v.normal) for v in mesh.vertices])
 groups={g.index:names.index(g.name) for g in o.vertex_groups}
 bones=[];weights=[]
 for k in mapping:
  gs=sorted([(g.weight,groups[g.group]) for g in src.vertices[int(k)].groups],reverse=True)[:4]
  if not growth and o.name.startswith('Skin'):
   if k in pinch:gs=pinch[k]
   point=src.vertices[int(k)].co
   if point.z<.60:
    gs=[(x,i) for x,i in gs if not names[i].startswith(('Hand','Digit','Tip'))]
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
  a=sum(w for w,i in gs);assert a>.75, (o.name,k,a)
  bones.append([i for w,i in gs]+[0]*(4-len(gs)))
  weights.append([w/a for w,i in gs]+[0.]*(4-len(gs)))
 write(bones,'i');write(weights)
 write([list(t.vertices)[::-1] for t in mesh.loop_triangles],'i')
 keys=list(src.shape_keys.key_blocks)[1:] if src.shape_keys else []
 keys=[k for k in keys if k.name!="Open"] # Blender preview only. The runtime hinge drives the jaw.
 face=not growth and o.name.startswith('Skin')
 meta([k.name for k in keys]+(['Pigment','Points'] if face else []))
 if keys:
  base=np.array([coord(v.co) for v in src.vertices])
  for k in keys:
   delta=(np.array([coord(v.co) for v in k.data])-base)[mapping]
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
  meta(dict(bones=bones,pinch=extra,face=face,eye=coord(arm['eye']),crown=coord(arm['crown'])))
  for small in [False,True]:emit(bpy.data.objects['Skin'+sex],small)
  if alt:continue
  for name in ['Structure','Muscle','Support']:emit(bpy.data.objects[name+sex])
