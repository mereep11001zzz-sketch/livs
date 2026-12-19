"""Add editable knee drivers and replace the legacy bony knee proxies."""
import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent))
from knee_form import setup,sleeve,sections,smooth
from extremities import game,blender,points
from foot import coords
from pinch import comps
from segments import Blueprint

def author(s):
 blue=Blueprint(s)
 rig=blue.arm
 head,height,tubercle,upper=setup(s)
 spec={'height':height*.001,'tubercle':(tubercle*.001).tolist(),'upper':(upper*.001).tolist()}
 offsets=json.loads(rig['segment_offsets'])
 legs={side:game(rig.data.bones['Shin'+side].head_local)for side in 'LR'}
 bpy.context.view_layer.objects.active=rig
 rig.hide_set(False)
 bpy.ops.object.mode_set(mode='EDIT')
 for side,d in zip('LR',[1,-1]):
  for label,offset in [('Patella',head),('Wrap',np.zeros(3))]:
   child=rig.data.edit_bones.new(label+side)
   child.parent=rig.data.edit_bones['Thigh'+side]
   child.head=Vector(blender(legs[side]+[d,1,1]*offset))
   child.tail=child.head+Vector((0,0,.019))
   for group in offsets.values():
    if 'Shin'+side in group:group[label+side]=group['Shin'+side]
 bpy.ops.object.mode_set(mode='OBJECT')
 rig['segment_offsets']=json.dumps(offsets,separators=(',',':'))
 skin=bpy.data.objects['Skin'+s]
 v=points(skin)
 for side,d in zip('LR',[1,-1]):
  skin.vertex_groups.new(name='Wrap'+side)
  p=(v-legs[side])*[d,1,1]
  foc,q=sleeve(p)
  for i in np.where((v[:,0]*d>0)&(foc>.00001))[0]:
   a=p[i,1]
   entries={skin.vertex_groups[g.group].name:g.weight for g in skin.data.vertices[int(i)].groups}
   assert set(entries)<=set(['Thigh'+side,'Shin'+side]),(side,i,entries)
   for label in ['Thigh','Shin','Wrap']:
    target=q[i] if label=='Wrap' else (1.-q[i])*float((a>0)==(label=='Thigh'))
    value=target*foc[i]+entries.get(label+side,0.)*(1.-foc[i])
    g=skin.vertex_groups[label+side]
    if value>.000001:g.add([int(i)],float(value),'REPLACE')
    elif label+side in entries:g.remove([int(i)])
 if 'arm_paths' not in rig:
  rig['knee']=json.dumps(spec)
  return
 arm=json.loads(rig['arm_paths']);foot=json.loads(rig['foot_paths'])
 for layer in ('Structure','Muscle'):
  name=layer+s
  old=bpy.data.objects[name]
  names=[g.name for g in old.vertex_groups]
  source=points(old)
  if layer=='Muscle':
   # Redirect the existing anterior thigh bundle into the broad upper
   # edge of the tendon. Keep its driver, winding and proximal endpoint.
   spec['bellies']={}
   for side,d in zip('LR',[1,-1]):
    lo=280 if side=='L' else 840
    rings=np.arange(lo,lo+70).reshape(7,10)
    for i in rings.ravel():
     assert names[max(old.data.vertices[int(i)].groups,key=lambda g:g.weight).group]=='Thigh'+side
    assert np.linalg.norm((source[rings[-1]].mean(0)-legs[side])-[0,-6,12])<11
    spec['bellies'][side]=lo
    for j,(dy,width,height) in enumerate([(105,28,12),(61,23,10),(28,16,6),(0.04,8,1.9)],3):
     ids=rings[j]
     p=source[ids]
     x,_,z=(p-p.mean(0)).T
     p=legs[side]+upper*[d,1,1]+np.column_stack([x/np.max(abs(x))*width,np.full(10,dy),z/np.max(abs(z))*height])
     for key in old.data.shape_keys.key_blocks:
      delta=coords(key.data)[ids]-blender(source[ids])
      if j>=5:
       delta=np.broadcast_to(blender(np.array(offsets.get(key.name,{}).get('Shin'+side,[0]*3))*1000.),(10,3))
      for i,v in zip(ids,blender(p)+delta):key.data[int(i)].co=Vector(v)
     for i,v in zip(ids,blender(p)):old.data.vertices[int(i)].co=Vector(v)
  keep=np.ones(len(source),bool)
  sections_by_side={}
  if layer=='Structure':
   old.data.calc_loop_triangles()
   t=np.array([t.vertices[:] for t in old.data.loop_triangles])
   owner=np.array([names[max(x.groups,key=lambda g:g.weight).group] for x in old.data.vertices])
   for side,d in zip('LR',[1,-1]):
    previous={}
    for label in ('Thigh','Shin'):
     for g in comps(owner==label+side,t):
      local=(source[g]-legs[side])*[d,1,1]
      if local[:,1].min()>100 or local[:,1].max()<-100:continue
      keep[g]=False
      if np.ptp(local[:,1])>300:
       shaft='Femur' if label=='Thigh' else 'Fibula' if local[:,0].mean()>10 else 'Tibia'
       previous[shaft]=local
    assert set(previous)=={'Femur','Fibula','Tibia'}
    sections_by_side[side]=sections(s,previous)[0]
   assert (~keep).sum()==728
  else:
   for side in 'LR':sections_by_side[side]=sections(s)[1]
  index=np.r_[0,keep.cumsum()]
  for path in arm[layer]+foot[layer]:
   assert keep[path[-2]:path[-1]].all()
   path[-2:]=[int(index[k]) for k in path[-2:]]
  faces=[]
  for poly in old.data.polygons:
   ids=list(poly.vertices)
   if keep[ids].all():faces.append(tuple(index[ids]))
   else:assert not keep[ids].any()
  start=int(index[-1])
  paths=spec[layer]=[]
  added=[];binding=[]
  for side,d in zip('LR',[1,-1]):
   for label,(xyz,tri,driver)in sections_by_side[side].items():
    added.extend(legs[side]+xyz*[d,1,1])
    end=start+len(xyz)
    paths.append([label,side,start,end])
    faces.extend((start+(tri if d==1 else tri[:,::-1])).tolist())
    if layer=='Structure':
     binding.extend([{driver+side:1.}]*len(xyz))
    else:
     a,b=('Shin','Patella') if label=='Ligament' else ('Patella','Thigh')
     binding.extend([{a+side:1.-q,b+side:q}for q in driver])
    start=end
  added=np.array(added)
  extra=blue.fields(added[:,[0,2,1]]*[1,-1,1])
  extra={n:q[:,[0,2,1]]*[1,1,-1] for n,q in extra.items()}
  # Rigid insertion faces. Blend axial leg edits into the shafts.
  for n,q in extra.items():
   if n not in ['TrunkLength','PelvicHeight','Femur','Shin','Pelvis']:continue
   for label,side,lo,hi in paths:
    span=slice(lo-index[-1],hi-index[-1])
    r=abs(added[span,1]-legs[side][1])
    mix=smooth(60,160,r)[:,None] if label in ('Tibia','Femur','Fibula') else np.zeros((len(r),1))
    joint=np.array(offsets.get(n,{}).get('Shin'+side,[0]*3))*1000.
    q[span]=q[span]*mix+(1.-mix)*joint
  mesh=bpy.data.meshes.new(name+' Knee')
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
  for i,owners in enumerate(binding):
   for label,wt in owners.items():
    if wt>.000001:
     g=obj.vertex_groups.get(label) or obj.vertex_groups.new(name=label)
     g.add([int(index[-1])+i],float(wt),'REPLACE')
  obj.modifiers.new('Drive','ARMATURE').object=rig
  obj.hide_set(True);obj.hide_render=True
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
  obj['PlantarPaths']=json.dumps(foot[layer])
  obj['KneePaths']=json.dumps(paths)
  print(name,len(near),'retained',len(added),'new',len(paths),'parts')
  bpy.data.objects.remove(old,do_unlink=True)
 rig['arm_paths']=json.dumps(arm,separators=(',',':'))
 rig['foot_paths']=json.dumps(foot,separators=(',',':'))
 rig['knee']=json.dumps(spec,separators=(',',':'))

if __name__=='__main__':
 target=Path(sys.argv[-1]).resolve()
 assert not target.exists() and target.stem==Path(bpy.data.filepath).stem in ('Adults','Forearm')
 for s in 'MF':author(s)
 bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
