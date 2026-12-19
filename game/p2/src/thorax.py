"""Sculpt the anterior layers on P2.16 adult masters. Millimetres in game axes."""
from pathlib import Path
import bpy,sys,numpy as np
from mathutils.bvhtree import BVHTree
from math import pi
def read(points):
 v=np.array([p.co[:] for p in points])*1000
 return v[:,[0,2,1]]*[1,1,-1]
def native(v):return ((v[:,[0,2,1]]*[1,-1,1])/1000).astype('f')
def write(d,v):d.foreach_set('co',native(v).ravel())
def step(x,a,b):
 t=np.clip((x-a)/(b-a),0.,1.)
 return t*t*(3-2*t)
def bump(x):return np.maximum(0,1-x*x)**2
def key(o,name,base,delta):
 if not o.data.shape_keys:o.shape_key_add(name='Basis')
 keys=o.data.shape_keys.key_blocks
 k=keys.get(name) or o.shape_key_add(name=name,from_mix=False)
 k.slider_min=-1
 write(k.data,base+delta)
def reset(o,new):
 old=read(o.data.vertices)
 if o.data.shape_keys:
  for k in o.data.shape_keys.key_blocks:write(k.data,read(k.data)+new-old)
 write(o.data.vertices,new)
 o.data.update()

class Chest:
 def __init__(self,s):
  self.sex=s
  self.m=s=='M'
  # Centre of the support field, reference radius and lower trunk height.
  self.cx,self.cy,self.rx,self.ry,self.belt=(62,1294,65,82,1070) if self.m else (54,1235,55,68,1015)
  self.arm=bpy.data.objects['Drive.'+s]
  self.skin=bpy.data.objects['Skin'+s]
  self.v=read(self.skin.data.vertices)
  self.skin.data.calc_loop_triangles()
  self.tree=BVHTree.FromPolygons(self.v.tolist(),[list(t.vertices) for t in self.skin.data.loop_triangles],all_triangles=True)
 def front(self,x,y):
  hit=self.tree.ray_cast((float(x),float(y),400.),(0,0,-1))[0]
  if hit is None or hit.z<30:raise ValueError((self.sex,x,y,hit))
  return hit.z
 def field(self,v):
  x,y,z=v.T
  a=abs(x);side=np.sign(x);dy=y-self.cy
  dx=(a-self.cx)/self.rx
  h=dy/self.ry
  zero=x*0.
  def d(X=zero,Y=zero,Z=zero):return np.column_stack([X,Y,Z])
  edge=step(a,183 if self.m else 149,143 if self.m else 112)
  rib=edge*step(dy,-200,-85)*step(dy,151,45)
  wall=step(z,36,100 if self.m else 75)
  fore=step(z,14,70)
  mass=step(a,0,28)*bump(dx*.87)*bump(h*.83)*wall
  pad=step(a,0,34)*bump(dx*.72)*bump(h*.72)*wall
  pec=step(a,7,53)*step(a,166 if self.m else 135,91 if self.m else 77)*bump((dy-21)/127)*fore
  waist=bump((y-self.belt)/(132 if self.m else 115))*edge
  return dict(RibWidth=d(x*rib*.085),RibDepth=d(Z=z*rib*.108),
   Pectoral=d(Z=12*pec),Abdominal=d(Z=14*waist*bump(a/112)*fore),
   Waist=d(x*waist*.115),
   Chest=d(Z=mass*(26 if self.m else 31)),
   ChestWidth=d(side*(a-self.cx)*.28*pad),
   ChestHeight=d(Y=16*pad),ChestSet=d(side*10*pad),
   ChestProfile=d(Z=-h*mass*17))
 def surface(self):
  # The anterior contour stays part of the original manifold, including the axillary transition.
  fields=self.field(self.v)
  base=self.v+fields['Chest']*(.24 if self.m else .49)
  reset(self.skin,base)
  for name,q in fields.items():key(self.skin,name,base,q)
  self.skin['ThoraxControls']=' '.join(fields)
  self.skin['ThoraxReference_mm']=[self.cx,self.cy,self.rx,self.ry]
 def skeleton(self):
  o=bpy.data.objects['Structure'+self.sex]
  v=read(o.data.vertices)
  for name,q in self.field(v).items():
   if name not in ('RibWidth','RibDepth'):continue
   for p in o.data.vertices:
    if o.vertex_groups[p.groups[0].group].name not in ['Ribs','Spine']:q[p.index]=0
   key(o,name,v,q)
 def muscle(self):
  o=bpy.data.objects['Muscle'+self.sex]
  v=read(o.data.vertices)
  rib=o.vertex_groups['Ribs']
  pec=np.zeros_like(v)
  zero=np.ones(len(v))
  # Four broad bands on each side, sternocostal origins below the clavicular origin.
  for sign,side,start in [(1,'L',0),(-1,'R',1)]:
   arm=o.vertex_groups['Arm'+side]
   cl=o.vertex_groups.get('Clavicle'+side) or o.vertex_groups.new(name='Clavicle'+side)
   for j,index in enumerate([27+22*start,29+22*start,31+22*start,4+12*start]):
    ids=np.arange(index*70,index*70+70)
    for g in [rib,arm,cl]:g.remove(ids.tolist())
    for i in range(7):
     t=i/6
     x=([14,39,69,102,142,179,212] if self.m else [13,33,57,84,105,126,172])[i]
     if j==3:x+=[26,16,7,0,0,0,0][i]
     band=(j-1.5)
     y=self.cy+([9,12,15,26,60,102,83] if self.m else [9,9,11,15,67,67,41])[i]+band*([42,41,39,34,22,9,5] if self.m else [35,35,33,25,3.1,2.7,2.5])[i]
     if j==3:y+=([23,15,5,0,0,0,0] if self.m else [20,9,0,-5,0,0,0])[i]
     floor=([112,108,99,84,58,21,18] if self.m else [95,86,76,58,10,10,16])[i]
     if j==3:floor-=[17,10,4,0,0,0,0][i]
     thick=([4,14,18,17,10,5,3] if self.m else [3,13,15,14,5,4,3])[i]
     if j==3:thick*=.78
     ry=([18,21,20,17,10,4,2] if self.m else [15,18,17,14,1.8,1.55,1.4])[i]
     blend=[0.,0.,0.,.05,.26,.68,1.][i]
     for k in range(10):
      u=2*pi*k/10*sign
      n=int(ids[10*i+k])
      f=.5+.5*np.sin(u)
      v[n]=[x*sign,y+ry*np.cos(u),floor+thick*f]
      pec[n,2]=8*f*np.sin(pi*t)*[0,1,1,1,.31,.1,0][i] if i not in [0,6] else 0.
      if blend>0:arm.add([n],blend,'REPLACE')
      if blend<1:(cl if j==3 else rib).add([n],1-blend,'REPLACE')
      zero[n]=1.-blend
  for j in ([6,18] if self.m else [32,54]):
   p=v[70*j:70*(j+1)]
   p[:,2]+=18*step(p[:,1],self.cy-135,self.cy-70)
  reset(o,v)
  key(o,'Pectoral',v,pec)
  for name,q in self.field(v).items():
   if name in ('RibDepth','RibWidth','Waist'):key(o,name,v,q*zero[:,None])
 def support(self):
  old=bpy.data.objects['Support'+self.sex]
  old.name='Support16'+self.sex
  # Keep the hip and gluteal volumes and the three existing subcutaneous sheets.
  keep=np.array([i for i in range(len(old.data.vertices)) if i//70 not in (2,5)])
  ids=dict(zip(keep,range(len(keep))))
  verts=list(read(old.data.vertices)[keep]);faces=[]
  for p in old.data.polygons:
   if p.vertices[0] in ids:faces.append([ids[j] for j in p.vertices])
  off=len(verts)
  blend=[];links=[];weights=[]
  sides=32
  for side in [-1,1]:
   # One closed lens with a deep and a superficial surface, sharing the outer edge.
   rings=[]
   for j in range(17):
    theta=pi*j/16
    r=np.sin(theta)
    count=1 if j in (0,16) else sides
    row=[]
    for k in range(count):
     u=2*pi*k/count
     x=side*self.cx+r*(45 if self.m else 35)*np.cos(u)
     y=self.cy+r*(54 if self.m else 42)*np.sin(u)
     z=self.front(x,y)
     hit,normal,index,_=self.tree.ray_cast((x,y,400.),(0.,0.,-1.))
     triangle=list(self.skin.data.loop_triangles[index].vertices)
     mat=np.vstack([self.v[triangle,:2].T,np.ones(3)])
     bary=np.linalg.solve(mat,[x,y,1.])
     links.append(triangle);weights.append(bary)
     q=bary@self.field(self.v[triangle])['Chest'][:,2]
     # Editable initial depth measured from each independent surface.
     amount=.24 if self.m else .49
     z+=q*amount-5.4-(1-np.cos(theta))*(4.7 if self.m else 5.4)
     row.append(len(verts));verts.append([x,y,z]);blend.append((1+np.cos(theta))*.5)
    if j:
     prev=rings[-1]
     for k in range(sides):
      n=(k+1)%sides
      faces.append([prev[0],row[k],row[n]] if j==1 else [prev[k],row[0],prev[n]] if count==1 else [prev[k],row[k],row[n],prev[n]])
    rings.append(row)
  mesh=bpy.data.meshes.new('Subcutaneous.'+self.sex)
  v=np.asarray(verts)
  mesh.from_pydata(native(v).tolist(),[],faces)
  mesh.update()
  for p in mesh.polygons:p.use_smooth=True
  o=bpy.data.objects.new('Support'+self.sex,mesh)
  old.users_collection[0].objects.link(o);o.location=old.location
  mesh.materials.append(old.data.materials[0])
  groups=[o.vertex_groups.new(name=g.name) for g in old.vertex_groups]
  for j,i in enumerate(keep):
   for g in old.data.vertices[int(i)].groups:groups[g.group].add([j],g.weight,'REPLACE')
  o.vertex_groups['Ribs'].add(list(range(off,len(v))),1.,'REPLACE')
  o.modifiers.new('Drive','ARMATURE').object=self.arm
  o.hide_set(True);o.hide_render=True
  origin=np.array([old.data.attributes['SkinVertex'].data[int(i)].value for i in keep])
  mesh.attributes.new('SkinVertex','INT','POINT').data.foreach_set('value',np.r_[origin,np.full(len(v)-off,-1)].astype('i'))
  o['FasciaStart']=off
  k=self.skin.data.shape_keys.key_blocks
  mapping=np.where(origin>=0)[0]
  for name,q in self.field(v).items():
   dv=read(k[name].data)-read(k[0].data)
   q[off:]=np.sum(dv[np.asarray(links)]*np.asarray(weights)[:,:,None],axis=1)
   if name in ['Chest','ChestProfile']:q[off:]*=(1.-(.4 if self.m else .27)*(1.-np.array(blend)[:,None]))
   q[:off]=0.
   q[mapping]=dv[origin[mapping]]
   key(o,name,v,q)
  for shape in list(old.data.shape_keys.key_blocks)[1:]:
   if o.data.shape_keys.key_blocks.get(shape.name):continue
   q=np.zeros_like(v)
   q[:off]=(read(shape.data)-read(old.data.vertices))[keep]
   key(o,shape.name,v,q)
  print(self.sex,'front support start',off,'ends',len(v))
if __name__=='__main__':
 dest=Path(sys.argv[-1]).resolve()
 assert not dest.exists()
 for tag in 'MF':
  chest=Chest(tag)
  chest.surface()
  if dest.stem=='Adults':
   chest.skeleton();chest.muscle();chest.support()
 bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
