"""Articulate the existing adult skin and place phalanges on the edited rays.
Run against a P2.34 Adults or Forearm copy. Dimensions in mm, Y up, Z forward.
The coordinates are landmarks of these two particular meshes."""
from pathlib import Path
import bpy,bmesh,sys,json
import numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent))
from extremities import Extremities,game,blender,points,smooth
from pinch import opposition

# Thumb CMC, MCP, IP, bony endpoint. Other fingers MCP, PIP, DIP, bony endpoint.
RAYS={
'M':[
 [(-8,-29,28),(-22,-49,61.5),(-32,-75,69),(-36,-105,82)],
 [(10,-110,51),(1,-157,50),(-9,-183,55),(-13,-201,56)],
 [(17,-117,22),(17,-162,23),(6,-191,25),(0,-216,26)],
 [(22,-114,-7),(18,-163,-8),(10,-188,-9),(5,-209,-8)],
 [(17,-118,-33),(11,-150,-34),(5,-166,-35),(1,-180,-35)]],
'F':[
 [(1,-22,19),(-5,-33,43),(-8,-57,49),(-11,-82,61)],
 [(15,-84,29),(14,-118,29),(9,-137,31),(7,-151,31)],
 [(21,-82,8),(18,-124,8),(12,-147,8),(10,-163,8)],
 [(20,-84,-14),(19,-120,-18),(15,-140,-20),(15,-153,-21)],
 [(16,-85,-35),(12,-107,-39),(11,-118,-40),(11,-126,-40)]]}

def chain(i,side):
 return [k+str(i)+side for k in (('Digit','Mcp','Tip') if i==0 else ('Digit','Tip','Dip'))]

def vertex_weights(e,raw):
 # Record exactly the groups used for both the editor skin and the game.
 obj=e.skin
 for side in e.sides:
  for n in ['Web'+side,'Mcp0'+side]+['Dip'+str(i)+side for i in range(1,5)]:
   obj.vertex_groups.new(name=n)
 coords=points(obj)
 for j,gs in raw.items():
  p=coords[j]
  if p[1]<e.w[1]-265:continue
  side='L' if p[0]>0 else 'R'
  v=(p-e.w*[1 if side=='L' else -1,1,1])*[1 if side=='L' else -1,1,1]
  weights={}
  def add(k,a):weights[k]=weights.get(k,0)+a
  for w,n in gs:
   if not n.startswith(('Digit','Tip')):
    add(n,w);continue
   i=int(n[-2])
   base,bend,end,_=e.rays[i]
   names=chain(i,side)
   if i==0:
    if n.startswith('Tip'):add(n,w);continue
    # The broad web glides across the two first thumb segments. Keep its
    # twist independent of the skeletal plane used to orient the knuckle.
    add("Web"+side,w)
   else:
    # Keep the established index contact field. Place the other proximal
    # creases on their own joints, especially the shorter little finger.
    band=(22 if e.male else 15)*(.79 if i==4 else 1)
    b=float(smooth(-v[1],-bend[1]-band,-bend[1]+band)) if i!=1 or not e.male else float(n.startswith('Tip'))
    d=float(smooth(-v[1],-end[1]-band*.78,-end[1]+band*.78))
    add(names[0],w*(1-b));add(names[1],w*b*(1-d));add(names[2],w*b*d)
  keep=sorted([(w,n) for n,w in weights.items() if w>1e-6],reverse=True)[:4]
  t=sum(w for w,n in keep)
  assert t>.75
  for k in [g.group for g in obj.data.vertices[j].groups]:obj.vertex_groups[k].remove([j])
  for w,n in keep:obj.vertex_groups[n].add([j],w/t,'REPLACE')

def drive(e):
 arm=e.arm
 b=arm.data
 old=[[a.name,a.parent.name if a.parent else '',(game(a.head_local)*.001).tolist()] for a in b.bones]
 mesh=e.skin.data
 mesh.calc_loop_triangles()
 raw,_=opposition(e.sex,points(e.skin)*.001,np.array([list(t.vertices)[::-1] for t in mesh.loop_triangles]),old)
 raw={int(j):[(w,old[i][0]) for w,i in gs] for j,gs in raw.items()}
 e.joints={n:np.array(p)*1000 for n,_,p in old}
 e.w=e.joints['HandL'];e.ankle=e.joints['FootL']
 e.bilateral='HandR' in e.joints
 e.sides='LR' if e.bilateral else 'L'
 e.male=e.sex=='M'
 e.rays=np.array(RAYS[e.sex],float)
 offsets=json.loads(arm['segment_offsets'])
 bpy.context.view_layer.objects.active=arm
 arm.hide_set(False)
 bpy.ops.object.mode_set(mode='EDIT')
 for side in e.sides:
  mirror=[1 if side=='L' else -1,1,1]
  web=b.edit_bones.new('Web'+side)
  web.parent=b.edit_bones['Hand'+side]
  web.head=Vector(blender((e.w+e.rays[0,0])*mirror))
  web.tail=Vector(blender((e.w+e.rays[0,2])*mirror))
  for i,ray in enumerate(e.rays):
   parent=b.edit_bones['Hand'+side]
   for j,name in enumerate(chain(i,side)):
    bone=b.edit_bones.get(name) or b.edit_bones.new(name)
    bone.use_connect=False
    bone.parent=parent
    start=(e.w+ray[j])*mirror
    stop=(e.w+ray[j+1])*mirror
    bone.head=Vector(blender(start));bone.tail=Vector(blender(stop))
    bone.use_connect=j>0
    e.joints[name]=start
    parent=bone
    for k,changes in offsets.items():
     if 'Hand'+side in changes:changes[name]=changes['Hand'+side]
     elif name in changes:del changes[name]
 bpy.ops.object.mode_set(mode='OBJECT')
 names=list(e.joints)
 for k,field in e.fields(np.array(list(e.joints.values()))).items():
  for name,d in zip(names,field):
   if name.startswith(('Digit','Tip','Dip','Mcp')) and np.linalg.norm(d)>.001:
    offsets.setdefault(k,{})[name]=(d*.001).tolist()
 # Palm breadth also changes the thumb arch; depth and thenar fullness
 # are separate from this bony offset.
 for side in e.sides:
  n='Mcp0'+side
  for k in ('Hand','PalmDepth','Thenar'):
   changes=offsets[k]
   axis=e.rays[0,2]-e.rays[0,0]
   a=e.rays[0,1]-e.rays[0,0]
   along=a@axis/(axis@axis)
   arch=a-axis*along
   arch/=np.linalg.norm(arch)
   arch[0]*=(1 if side=='L' else -1)
   origin=np.asarray(changes.get('Digit0'+side,[0,0,0]))
   end=np.asarray(changes.get('Tip0'+side,[0,0,0]))
   changes[n]=(origin+(end-origin)*along+arch*((.00255 if e.male else .00195) if k=='Hand' else 0.)).tolist()
 for changes in offsets.values():
  for side in e.sides:
   if "Digit0"+side in changes:changes["Web"+side]=changes["Digit0"+side]
 arm['segment_offsets']=json.dumps(offsets,separators=(',',':'))
 arm['finger_chains']=json.dumps([[chain(i,side) for i in range(5)] for side in e.sides])
 vertex_weights(e,raw)
 return offsets

def structure(e,offsets):
 obj=bpy.data.objects['Structure'+e.sex]
 mesh=obj.data
 bm=bmesh.new()
 bm.from_mesh(mesh)
 dv=bm.verts.layers.deform.active
 names={g.index:g.name for g in obj.vertex_groups}
 remove=[v for v in bm.verts if any(names[i].startswith(('Digit','Tip','Hand')) for i in v[dv].keys())]
 assert len(remove)==2240,len(remove)
 bmesh.ops.delete(bm,geom=remove,context='VERTS')
 shape=bm.verts.layers.shape
 blocks=list(shape.keys())
 def link(name,start,stop,r,parent_name,next_name):
  group=obj.vertex_groups.get(name) or obj.vertex_groups.new(name=name)
  axis=stop-start
  length=np.linalg.norm(axis)
  axis/=length
  orth=np.cross(axis,[0,0,1])
  orth/=np.linalg.norm(orth)
  other=np.cross(axis,orth)
  inset=min(.21*length,r*.73+.8)
  rings=[]
  for t,f in zip([.0,.052,.13,.35,.62,.82,.92,.977,1.],[.40,.83,1.03,.86,.77,.95,1.05,.84,.47]):
   ring=[]
   u=(inset+(length-2.*inset)*t)/length
   for k in range(10):
    a=k*np.pi*.2
    # Dorsal bow along the metacarpal and proximal shafts.
    bow=0.
    if e.male and name.startswith('Digit') and name[5]!='0':
     bow=[0,3.15,4.45,2.1,2.8][int(name[5])]*np.sin(np.pi*(.11+.92*u))**2
    if not e.male and name.startswith('Hand'):
     bow=2.5*np.sin(np.pi*u)**2
    p=start+(stop-start)*u+r*f*(orth*np.cos(a)+.91*other*np.sin(a))
    p[0]+=bow*(1 if name.endswith('L') else -1)
    if e.male and name.startswith('Digit1'):
     p[2]-=.72*np.sin(np.pi*u)
    if name.startswith('Digit0'):
     # Dorsopalmar camber keeps the metacarpal clear of the concave web.
     curve=np.sin(np.pi*max(0.,min(1.,(u-.24)/.78)))**.66
     dx,dy,dz=(.35,-1.15,-.25) if e.male else (1.45,-2.7,-.56)
     p+=curve*np.array([dx*(1 if name.endswith('L') else -1),dy,dz])
    v=bm.verts.new(blender(p))
    v[dv][group.index]=1.
    for key in blocks:
     changes=offsets.get(key,{})
     x=np.array(changes.get(parent_name,[0,0,0]))
     y=np.array(changes.get(next_name,x))
     if next_name is None and key=='Digits':
      y=e.fields(np.array([stop]))['Digits'][0]*.001
     v[shape[key]]=Vector(blender(p+1000*((1.-u)*x+u*y)))
    ring.append(v)
   rings.append(ring)
  for a,b in zip(rings,rings[1:]):
   for k in range(10):
    face=bm.faces.new((a[k-1],a[k],b[k],b[k-1]));face.smooth=True
  bm.faces.new(rings[0][::-1]);bm.faces.new(rings[-1])
 for side in 'LR':
  mirror=[1 if side=='L' else -1,1,1]
  for i,ray in enumerate(e.rays):
   names_chain=chain(i,side)+[None]
   centers=(e.w+ray)*mirror
   scale=(1 if e.male else .77)*(1 if i!=4 else .74)
   if i:
    base=(e.w+np.array([6 if e.male else 14,-28 if e.male else -23,ray[0,2]*.56]))*mirror
    link('Hand'+side,base,centers[0],scale*3.12,'Hand'+side,names_chain[0])
   for j in range(3):
    link(names_chain[j],centers[j],centers[j+1],scale*(([2.92,2.28,2.45] if e.male else [2.46,2.02,2.38]) if i==0 else [3.22,2.95,2.48])[j],names_chain[j],names_chain[j+1])
  # Carpal centres are tied to wrist translation, not to finger length.
  from carpus import bones
  for label,verts,faces in bones(e.sex):
   group=obj.vertex_groups['Hand'+side]
   block=[]
   for p in (verts+e.w)*mirror:
    v=bm.verts.new(blender(p))
    block.append(v)
    v[dv][group.index]=1.
    for key in blocks:
     motion=np.asarray(offsets.get(key,{}).get('Hand'+side,[0.,0.,0.]))
     v[shape[key]]=Vector(blender(p+1000*motion))
   for face in faces:
    order=face if side=='L' else face[::-1]
    tri=bm.faces.new([block[i] for i in order]);tri.smooth=True
 obj['carpals']=json.dumps([key for key,_,_ in bones(e.sex)])
 bm.to_mesh(mesh)
 bm.free()
 mesh.update()
 print(obj.name,'replaced',len(remove),'total',len(mesh.vertices),'keys',len(blocks))

if __name__=='__main__':
 dest=Path(sys.argv[-1]).resolve()
 assert dest.stem in ('Adults','Forearm') and not dest.exists()
 for sex in 'MF':
  e=Extremities.__new__(Extremities)
  e.sex=sex
  e.arm=bpy.data.objects['Drive.'+sex]
  e.skin=bpy.data.objects['Skin'+sex]
  fields=drive(e)
  if e.bilateral:structure(e,fields)
  print(sex,len(e.arm.data.bones),'bones')
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
