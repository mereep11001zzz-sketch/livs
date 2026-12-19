"""Stylized anterior dentition for the P2 expression test. Coordinates in mm from eye height."""
import math,numpy as np
def shapes(sex):
 male=sex=='M'
 lip=-78.8 if male else -74.8
 for lower in (False,True):
  vertices=[];faces=[]
  direction=-1 if lower else 1
  span=([0,7.4,14.4,21.2] if lower else [0,9.2,16.7,23.8]) if male else ([0,6.7,13.,19.4] if lower else [0,8.6,15.4,22.3])
  front=(111.5 if male else 103.5)-(5.2 if lower else 0.)
  depth=4.5 if not lower else 3.7
  height=(10.6 if not lower else 7.6) if male else (9.9 if not lower else 5.6)
  for side in [-1,1]:
   for index,(left,right) in enumerate(zip(span,span[1:])):
    base=len(vertices)
    center=.5*(left+right)*side
    half=(right-left-.12)*.5
    border=lip-(5.3 if lower else 4.)+(.55 if index==1 else 0.)*direction
    for k,(u,scale) in enumerate([(0,.69),(.08,.90),(.23,.98),(.64,1),(.93,.88),(1,.61)]):
     for j in range(12):
      th=math.tau*j/12
      cx,cz=math.cos(th),math.sin(th)
      x=center+half*scale*math.copysign(abs(cx)**.54,cx)
      z=front-.022*x*x+depth*.5*(scale*math.copysign(abs(cz)**.63,cz)-1)
      y=border+direction*((height-(2.2 if lower and not male and index==2 else 0.))*u+(.46+index*.32)*cx*cx*(1-u))
      vertices.append([x,y,z])
      if k:
       a=base+k*12+j
       b=base+k*12+(j+1)%12
       faces.append([a-12,b-12,b,a])
    faces.extend([list(range(base+11,base-1,-1)),list(range(base+60,base+72))])
  yield 'Lower' if lower else 'Upper',np.asarray(vertices),faces
 # Tongue dorsum with shallow median groove.
 v=[];f=[]
 for row in range(1,12):
  a=np.pi*row/12
  for col in range(24):
   u=math.tau*col/24
   x=math.cos(u)*math.sin(a)*(19 if male else 14)
   y=lip-(6.6 if male else 5.6)+np.cos(a)*(6.9 if male else 5.8)
   y-=max(0.,np.cos(a))*.9*np.exp(-.15*x*x)
   z=(75. if male else 75.)+np.sin(u)*np.sin(a)*(19 if male else 13)
   v.append([x,y,z])
   i=(row-1)*24+col;j=(row-1)*24+(col+1)%24
   if row>1:f.append([i-24,j-24,j,i])
 f.extend([list(range(23,-1,-1)),list(range(240,264))])
 yield 'Tongue',np.asarray(v),f

if __name__=='__main__':
 import bpy,sys,bmesh
 from pathlib import Path
 path=Path(sys.argv[-1]).resolve()
 assert not path.exists()
 bpy.ops.wm.read_factory_settings(use_empty=True)
 for s in 'MF':
  collection=bpy.data.collections.new('Anterior arch '+s)
  bpy.context.scene.collection.children.link(collection)
  for name,v,faces in shapes(s):
   label=s+'.'+name
   mesh=bpy.data.meshes.new(label)
   mesh.from_pydata(v[:,[0,2,1]]*[.001,-.001,.001],[],faces)
   mesh.update()
   bm=bmesh.new()
   bm.from_mesh(mesh)
   bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
   bm.to_mesh(mesh);bm.free()
   for f in mesh.polygons:f.use_smooth=True
   obj=bpy.data.objects.new(label,mesh)
   obj.location=(.04 if s=='F' else -.04,0.,.001*(1672.32 if s=='M' else 1553.5))
   obj['pivot']='Head' if name=='Upper' else 'Mandible'
   obj['follow']=.65 if name=='Tongue' else (0. if name=='Upper' else 1.)
   mat=bpy.data.materials.new(label)
   mat.diffuse_color=(.53,.13,.14,1.) if name=='Tongue' else (.92,.84,.72,1.)
   mesh.materials.append(mat)
   collection.objects.link(obj)
 bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
