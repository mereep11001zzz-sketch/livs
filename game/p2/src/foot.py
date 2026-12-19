"""Replace only the two Foot groups on the P2.35 internal debug meshes."""
import bpy,json,sys,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from segments import Blueprint
from extremities import foot_fields,blender
from foot_form import frame,anatomy

def coords(points):
 v=np.empty(3*len(points),dtype='f')
 points.foreach_get('co',v)
 return v.reshape(-1,3)

def author(s):
 origin,Q=frame(s)
 blue=Blueprint(s)
 rig=blue.arm
 arm=json.loads(rig['arm_paths'])
 ankle=blue.points['FootL']
 book={}
 for layer,parts in anatomy(s).items():
  name=layer+s
  old=bpy.data.objects[name]
  names=[g.name for g in old.vertex_groups]
  keep=np.array([names[max(v.groups,key=lambda g:g.weight).group] not in ('FootL','FootR') for v in old.data.vertices])
  assert (~keep).sum()==dict(Structure=1008,Muscle=140,Support=0)[layer]
  if layer=='Muscle':assert sorted(set(np.where(~keep)[0]//70))==[35,55]
  index=np.r_[0,keep.cumsum()]
  for path in arm[layer]:
   assert keep[path[3]:path[4]].all()
   path[3:5]=[int(index[k]) for k in path[3:5]]
  faces=[]
  for poly in old.data.polygons:
   ids=list(poly.vertices)
   if keep[ids].all():faces.append(tuple(index[ids]))
   else:assert not keep[ids].any()
  start=int(index[-1])
  paths=book[layer]=[]
  added=[]
  for side,sign in zip('LR',[1,-1]):
   for label,(v,t) in parts.items():
    coords_mm=(origin+v@Q.T)*[sign,1,1]
    added.extend(coords_mm)
    end=start+len(v)
    paths.append([label,side,start,end])
    faces.extend((start+(t if sign==1 else t[:,::-1])).tolist())
    start=end
  added=np.array(added)
  extra=blue.fields(added[:,[0,2,1]]*[1,-1,1])
  extra={n:q[:,[0,2,1]]*[1,1,-1] for n,q in extra.items()}
  extra.update(foot_fields(added,s,ankle[2],ankle[0],False))
  mesh=bpy.data.meshes.new(name+' Plantar')
  near=coords(old.data.vertices)[keep]
  mesh.from_pydata(np.vstack([near,blender(added)]).tolist(),[],faces)
  mesh.update()
  assert not mesh.validate()
  for poly in mesh.polygons:poly.use_smooth=True
  old.name=name+'.previous'
  obj=bpy.data.objects.new(name,mesh)
  old.users_collection[0].objects.link(obj)
  obj.matrix_world=old.matrix_world
  for mat in old.data.materials:mesh.materials.append(mat)
  groups=[obj.vertex_groups.new(name=n) for n in names]
  for j,i in enumerate(np.where(keep)[0]):
   for g in old.data.vertices[int(i)].groups:groups[g.group].add([j],g.weight,'REPLACE')
  for label,side,lo,hi in paths:
   group=obj.vertex_groups.get('Foot'+side) or obj.vertex_groups.new(name='Foot'+side)
   group.add(list(range(lo,hi)),1.,'REPLACE')
  obj.modifiers.new('Drive','ARMATURE').object=rig
  obj.hide_set(True);obj.hide_render=True
  if layer=='Support':
   ids=np.full(start,-1,dtype='i')
   old.data.attributes['SkinVertex'].data.foreach_get('value',ids[:len(keep)])
   mesh.attributes.new('SkinVertex','INT','POINT').data.foreach_set('value',ids)
   obj['FasciaStart']=old['FasciaStart']
  keys=old.data.shape_keys.key_blocks
  for n in dict.fromkeys([*keys.keys(),*extra]):
   q=extra.get(n,np.zeros_like(added))
   if n not in keys and np.max(abs(q))<.001:continue
   k=obj.shape_key_add(name=n,from_mix=False)
   if n in keys:
    k.slider_min=keys[n].slider_min;k.slider_max=keys[n].slider_max
    prior=coords(keys[n].data)[keep]
   else:
    k.slider_min=-1.
    prior=near
   k.data.foreach_set('co',np.vstack([prior,blender(added+q)]).astype('f').ravel())
  obj['SectionPaths']=json.dumps(arm[layer])
  obj['PlantarPaths']=json.dumps(paths)
  print(name,len(near),'retained',len(added),'new',len(paths),'parts')
  bpy.data.objects.remove(old,do_unlink=True)
 rig['arm_paths']=json.dumps(arm,separators=(',',':'))
 rig['foot_paths']=json.dumps(book,separators=(',',':'))

if __name__=='__main__':
 target=Path(sys.argv[-1]).resolve()
 assert not target.exists() and target.stem==Path(bpy.data.filepath).stem=='Adults'
 for s in 'MF':author(s)
 bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
