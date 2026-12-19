"""Add compact anatomical edits to the two adult masters in Blender space."""
from pathlib import Path
import numpy as np
import bpy,sys

def ramp(x,a,b):
 t=np.clip((x-a)/(b-a),0,1)
 return t*t*(3-2*t)

def regions(v,bones,sex):
 x,y,z=v.T
 a=np.abs(x)
 right=np.sign(x)
 p=v.copy()
 p[:,0]=a
 male=sex=='M'
 def joint(name):return np.array(bones[name].head_local)*1000
 def segment(first,last):
  base=joint(first)
  axis=joint(last)-base
  q=p-base
  t=q@axis/float(axis@axis)
  d=q-t[:,None]*axis
  d[:,0]*=right
  return t,d,np.linalg.norm(d,axis=1)
 def taper(t,lo,peak,last,hi):return ramp(t,lo,peak)*ramp(t,hi,last)
 def unit(d):
  return d/np.maximum(1,np.linalg.norm(d,axis=1))[:,None]
 shoulder=joint('ArmL')
 elbow=joint('ForeL')
 hip=joint('ThighL')
 chest=joint('Ribs')
 u,r,dist=segment('ArmL','ForeL')
 arm=taper(u,.17,.41,.67,.96)*ramp(dist,99 if male else 85,71 if male else 62)*ramp(a,shoulder[0]-10,shoulder[0]+18)
 t,d,dist=segment('ThighL','ShinL')
 thigh=taper(t,.21,.38,.64,.94)*ramp(dist,135,104)*ramp(a,24,67)
 front=ramp(-y,-40,46)
 abdomen=taper((z-hip[2])/(chest[2]-hip[2]),.15,.33,.51,.85)*ramp(a,180 if male else 168,125)*ramp(y,61,-64)
 section=unit(np.column_stack((x,y-12,np.zeros_like(x))))
 shapes={}
 shapes['DepotArm']=unit(r)*(10*arm[:,None])
 shapes['DepotThigh']=unit(d)*(15*thigh[:,None])
 shapes['DepotBelly']=section*(22*abdomen[:,None])
 # Attachments do not follow the muscle belly. Use different profiles for each side of a limb.
 shapes['Biceps']=unit(r)*((8+9*front)*arm)[:,None]
 shapes['Quadriceps']=unit(d)*((6+13*front)*thigh)[:,None]
 return shapes

def author(sex):
 o=bpy.data.objects['Skin'+sex]
 keys=o.data.shape_keys.key_blocks
 for name in ['Distribution','Fat']:
  o.shape_key_remove(keys[name])
 b=np.array([v.co[:] for v in keys[0].data])*1000
 arm=bpy.data.objects['Drive.'+sex]
 fields=regions(b,arm.data.bones,sex)
 for name,d in fields.items():
  k=keys.get(name) or o.shape_key_add(name=name,from_mix=False)
  k.slider_min=-1
  k.data.foreach_set('co',np.asarray((b+d)*.001,'f').ravel())
  print(sex,name,np.count_nonzero(np.linalg.norm(d,axis=1)>.001))

def support(sex):
 # Three retained paired proxies (lateral hip, buttock and chest).
 # Replace loose abdominal and thigh ellipsoids with weighted superficial sheets.
 old=bpy.data.objects['Support'+sex]
 old.name='LegacySupport'+sex
 old.hide_set(True)
 old.hide_render=True
 skin=bpy.data.objects['Skin'+sex]
 arm=bpy.data.objects['Drive.'+sex]
 keys=skin.data.shape_keys.key_blocks
 coords=[];polys=[];groups={};source=[]
 def append(o,index,position):
  j=len(coords)
  coords.append(position)
  for g in o.data.vertices[index].groups:
   groups.setdefault(o.vertex_groups[g.group].name,[]).append((j,g.weight))
  return j
 keep={}
 for i,v in enumerate(old.data.vertices):
  if (i//70)%5 in (0,1,3):keep[i]=append(old,i,v.co[:])
 for f in old.data.polygons:
  if all(i in keep for i in f.vertices):polys.append([keep[i] for i in f.vertices])
 off=len(coords)
 for name in ['DepotBelly','DepotArm','DepotThigh']:
  sheet={}
  def delta(j):return keys[name].data[j].co-keys[0].data[j].co
  for f in skin.data.polygons:
   if min(delta(j).length for j in f.vertices)<.00016:continue
   row=[]
   for j in f.vertices:
    if j not in sheet:
     p=keys[0].data[j].co-.002*delta(j).normalized()
     sheet[j]=append(skin,j,p[:])
     source.append(j)
    row.append(sheet[j])
   polys.append(row)
 mesh=bpy.data.meshes.new('Adipose.'+sex)
 mesh.from_pydata(coords,[],polys)
 mesh.update()
 for f in mesh.polygons:f.use_smooth=True
 o=bpy.data.objects.new('Support'+sex,mesh)
 old.users_collection[0].objects.link(o)
 o.location=old.location
 mesh.materials.append(old.data.materials[0])
 for name,weights in groups.items():
  g=o.vertex_groups.new(name=name)
  for i,w in weights:g.add([i],w,'REPLACE')
 o.modifiers.new('Drive','ARMATURE').object=arm
 o.hide_set(True);o.hide_render=True
 o.shape_key_add(name='Basis')
 skin_ids=np.array(source)
 attr=mesh.attributes.new('SkinVertex','INT','POINT')
 attr.data.foreach_set('value',np.r_[np.full(off,-1),skin_ids].astype('i'))
 for key in list(keys)[1:]:
  if key.name in ['Blink','Open','HalfBlink']:continue
  dv=np.array([key.data[j].co-keys[0].data[j].co for j in source])
  if np.abs(dv).max()<1.e-6:continue
  dest=np.array(coords)
  dest[off:]+=dv
  k=o.shape_key_add(name=key.name,from_mix=False)
  k.slider_min=-2;k.slider_max=2
  k.data.foreach_set('co',dest.astype('f').ravel())
 print('support',sex,len(coords),len(source),len(polys))

if __name__=='__main__':
 dest=Path(sys.argv[-1]).resolve()
 assert not dest.exists()
 for sex in 'MF':
  author(sex)
  if dest.stem=='Adults':support(sex)
 bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
