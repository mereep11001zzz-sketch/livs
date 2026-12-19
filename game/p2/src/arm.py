"""Author the stylised arm compartments in a fresh copy of the P2.23 masters.
Coordinates in mm in the game frame. The two cages have separate centrelines.
"""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).parent))
import bpy,bmesh,numpy as np
from mathutils.bvhtree import BVHTree
from thorax import read,native,write,key,step
from segments import Blueprint,unit

FIELDS=('Biceps','Triceps','Flexors','Extensors')
# Horizontal deviation from the joint line at 10% stations, then anterior.
CENTERS={
 'M':(([-8,-9,-9,-6,-3,0,3,8,14,17,16],[-3,-3,-3,-5,-5,-3,0,1,-2,-6,-3]),
      ([16,17,17,17,17,17,16,15,13,12,8],[-3,-4,-4,-5,-5,-5,-4,-4,-4,-4,-3])),
 'F':(([-21,-23,-21,-17,-14,-11,-7,-2,1,3,4],[-11,-12,-10,-9,-9,-10,-10,-11,-11,-5,-1]),
      ([4,5,6,7,9,10,11,11,12,9,4],[0,0,0,1,1,2,2,3,4,3,2]))}

def axis_matrix(a,b):
 d=unit(b-a);x=unit(np.cross([0.,0.,1.],d))
 return np.stack([x,np.cross(d,x),d])
def cross_point(s,kind,t,start,end,axes):
 x,y=[np.interp(t,np.arange(11)*.1,k) for k in CENTERS[s][kind]]
 return start+(end-start)*np.asarray(t)[...,None]+np.asarray(x)[...,None]*axes[0]+np.asarray(y)[...,None]*axes[1]
def v3(p):return np.array([p.x,p.z,-p.y])*1000

class Arm:
 def __init__(self,s):
  self.s=s
  self.rig=bpy.data.objects['Drive.'+s]
  self.joints=np.array([v3(self.rig.data.bones[j+'L'].head_local) for j in ('Arm','Fore','Hand')])
  self.blue=Blueprint(s)
  self.skin=bpy.data.objects['Skin'+s]
  self.v=read(self.skin.data.vertices)
  self.directions()
  self.skin.data.calc_loop_triangles()
  self.t=np.array([x.vertices[:] for x in self.skin.data.loop_triangles])
  self.tree=BVHTree.FromPolygons(self.v.tolist(),self.t.tolist(),all_triangles=True)
  self.deltas={k.name:read(k.data)-self.v for k in list(self.skin.data.shape_keys.key_blocks)[1:] if k.name in (*FIELDS,'Deltoid','Wrist','UpperArm','Forearm','HeadHeight','NeckLength','Shoulders','DepotArm')}
  self.book={}
  self.bindings=[]
 def directions(self):
  v=self.v.copy()
  sign=np.sign(v[:,0]);v[:,0]=abs(v[:,0])
  for kind in (0,1):
   start,end=self.joints[kind:kind+2]
   axes=axis_matrix(start,end)
   t=(v-start)@axes[2]/np.linalg.norm(end-start)
   q=cross_point(self.s,kind,t,start,end,axes)
   radial=(v-q)@axes[:2].T
   radius=np.maximum(1.e-7,np.linalg.norm(radial,axis=1))
   normal=radial/radius[:,None]
   # Affected fibres peak in the belly and vanish before either joint.
   profile=step(t,.21 if not kind else .10,.48 if not kind else .34)*step(t,.87,.59 if not kind else .45)
   profile*=step(radius,87 if self.s=='M' else 60,69 if self.s=='M' else 49)
   # Exclude thorax and thigh using actual ownership, not just a box.
   owns=np.array([sum(g.weight for g in x.groups if self.skin.vertex_groups[g.group].name.startswith(('Arm','Fore'))) for x in self.skin.data.vertices])
   profile*=step(owns,.48,.90)
   if not kind:
    lift=step(t,-.09,.105)*step(t,.55,.20)*step(owns,.08,.65)*step(radius,91,69)
    curved=lift*step(normal[:,0],.05,.80)*(10. if self.s=='M' else 6.)
    shoulder=(normal@axes[:2])*curved[:,None]
    shoulder[:,0]*=sign
    key(self.skin,'Deltoid',self.v,shoulder)
   for j in range(2):
    alignment=normal[:,1]*(1-2*j) if not kind else normal[:,0]*(2*j-1)
    mag=(12. if self.s=='M' else 8.5) if not kind else (7. if self.s=='M' else 4.5)
    amount=mag*profile*step(alignment,-.23,.86)
    delta=(normal@axes[:2])*amount[:,None]
    delta[:,0]*=sign
    key(self.skin,FIELDS[2*kind+j],self.v,delta)
 def fit(self,kind,side):
  self.kind=kind;self.side=side
  self.flip=np.array([1 if side=='L' else -1,1,1])
  self.start,self.end=self.joints[kind:kind+2]
  self.axes=axis_matrix(self.start,self.end)
  self.owner=('Fore' if kind else 'Arm')+side
  self.cache={}
 def center(self,t):return cross_point(self.s,self.kind,t,self.start,self.end,self.axes)
 def ray(self,t,u):
  pair=(round(t,6),round(float(u)%360,5))
  if pair in self.cache:return self.cache[pair]
  r=np.deg2rad(u)
  d=np.array([np.cos(r),np.sin(r)])@self.axes[:2]
  center=self.center(t)
  hit,_,i,_=self.tree.ray_cast((center*self.flip).tolist(),(d*self.flip).tolist())
  if hit is None:raise ValueError((self.s,t,u))
  ids=self.t[i]
  mat=np.vstack([self.v[ids].T,np.ones(3)])
  weights=np.linalg.lstsq(mat,np.r_[hit[:],1],rcond=None)[0]
  length=np.linalg.norm(np.array(hit)*self.flip-center)
  cap=(60 if self.s=='M' else 41) if not self.kind else (50 if self.s=='M' else 35)
  if length>cap+5:
   weights*=0.
   length=cap
  self.cache[pair]=center,d,length,ids,weights
  return self.cache[pair]
 def new(self,layer):
  self.layer=layer
  self.old=bpy.data.objects[layer+self.s]
  self.coords=[];self.faces=[];self.weights=[];self.moves=[]
  self.book[layer]=[]
  self.origin=0
  self.keep=[]
  for v in self.old.data.vertices:
   name=self.old.vertex_groups[max(v.groups,key=lambda g:g.weight).group].name
   if layer=='Structure' and name[:-1] in ('Arm','Fore'):continue
   if layer=='Support' and name[:-1] in ('Arm','Fore'):continue
   if layer=='Muscle' and v.index//70 in (0,1,2,3,12,13,14,15,37,40,59,62):continue
   self.keep.append(v.index)
  self.origin=len(self.keep)
 def record(self,label,begin):
  self.book[self.layer].append([label,self.side,self.kind,begin+self.origin,len(self.coords)+self.origin])
 def add(self,point,owner=None,motion=None):
  self.coords.append(point*self.flip)
  self.weights.append(owner or {self.owner:1.})
  self.moves.append(motion or {})
  return self.origin+len(self.coords)-1
 def join(self,rings,cap=True):
  for a,b in zip(rings,rings[1:]):
   for i in range(len(a)):
    self.faces.append((a[i-1],a[i],b[i],b[i-1]))
  if cap:self.faces+= [tuple(rings[0][::-1]),tuple(rings[-1])]
 def bone(self,label,values):
  begin=len(self.coords);rings=[]
  for t,x,y,rx,ry in values:
   c=self.center(t)+x*self.axes[0]+y*self.axes[1]
   rings.append([self.add(c+np.array([rx*np.cos(u),ry*np.sin(u)])@self.axes[:2]) for u in np.arange(16)*np.pi/8])
  self.join(rings);self.record(label,begin)
 def skeleton(self):
  m=self.s=='M'
  if not self.kind:
   k=1. if m else .79
   self.bone('Humerus',[(t,0,0,x*k,y*k) for t,x,y in [(-.058,8,9),(-.031,16,17),(.022,20,19),(.09,15,15),(.17,10,11),(.36,9,9),(.52,9,9),(.70,8,9),(.78,8,8),(.87,11,9),(.93,16,10),(.97,17,12),(.982,10,8)]])
  else:
   k=1. if m else .77
   self.bone('Ulna',[(t,0,-d*k,rx*k,ry*k) for t,d,rx,ry in [(.004,11,8,5),(.03,9,10,8),(.11,8,8,7),(.22,7,6,6),(.4,7,5,5),(.6,7,4.8,4.7),(.75,6,4,4),(.85,6,4,4),(.94,6,5,5),(.98,6,4,4)]])
   self.bone('Radius',[(t,0,d*k,rx*k,ry*k) for t,d,rx,ry in [(.013,9,5.5,5),(.044,9,7,6),(.09,9,5,5),(.17,8,5,4.5),(.26,8,5,4.5),(.4,7,5,5),(.6,7,4.8,4.7),(.75,6,4,4),(.85,6,4.5,4.2),(.94,6,7,6),(.99,6,7,5)]])
 def skin_point(self,t,u,shell,layer):
  o,d,r,ids,weight=self.ray(t,u)
  # Size a distinct deep boundary, then keep the subcutaneous and skin
  # responses separate from the muscle fibres.
  inner=(.69 if self.s=='M' else .66) if not self.kind else .735
  if layer=='muscle':
   root=(13 if self.s=='M' else 10) if not self.kind else (14 if self.s=='M' else 10.6)
   if not self.kind:root+=((10 if self.s=='M' else 8)*step(t,.16,.04)+(7 if self.s=='M' else 6)*step(t,.82,.93))
   radius=root+shell*(max(root+1,r*inner-1.6)-root)
  elif shell==1:radius=r-(4.6 if self.s=='M' and not self.kind else 3.3)
  else:radius=r*inner+.6
  motion={}
  for k in (*FIELDS,'Deltoid','Wrist','DepotArm'):
   if k not in self.deltas:continue
   q=weight@self.deltas[k][ids]
   if not q.any():continue
   if k=='DepotArm':
    if layer=='muscle' or shell==0:continue
   elif layer=='muscle':
    q=q*max(0.,shell)*.76*step(t,.885,.68)
    if k=='Wrist':q*=.28
   elif shell==0:q=q*(.635 if k=='Biceps' else .76)
   motion[k]=q
  return o+radius*d,motion
 def mantle(self):
  begin=len(self.coords)
  sides=32
  outer=[];inner=[]
  for t in np.linspace(.281 if not self.kind else .225,.788 if not self.kind else .751,15):
   for shell,rings in [(0.,inner),(1.,outer)]:
    row=[]
    for ang in np.arange(sides)*360/sides:
     p,q=self.skin_point(t,ang,shell,'support')
     _,_,_,ids,weights=self.ray(t,ang)
     joint={}
     for ix,wt in zip(ids,weights):
      for g in self.skin.data.vertices[int(ix)].groups:
       key=self.skin.vertex_groups[g.group].name
       joint[key]=joint.get(key,0.)+max(0.,float(wt))*g.weight
     blend=1. if shell else .48
     joint={k:val*blend for k,val in joint.items() if val>.0001}
     joint[self.owner]=joint.get(self.owner,0.)+1.-sum(joint.values())
     self.bindings.append([*map(int,ids),*(np.round(weights*blend,6).tolist())])
     row.append(self.add(p,owner=joint,motion=q))
    rings.append(row)
  self.join(outer,False);self.join(inner,False)
  for j in (0,-1):self.join([outer[j],inner[j]],False)
  self.record('Subcutis',begin)
 def band(self,name,span,angles,depth=(0.,1.),ends=(None,None)):
  # A closed fascicle. Rounded section along the local bone, small end
  # rings which can follow a different anchor from the belly.
  begin=len(self.coords)
  rings=[]
  start,end=span
  for j,t in enumerate(np.linspace(start,end,15)):
   taper=step(t,start,start+(end-start)*.24)*step(t,end,end-(end-start)*.25)
   mid=(angles[0]+angles[1])*.5
   half=(angles[1]-angles[0])*.5
   pts=[]
   for k in range(16):
    th=2*np.pi*k/16
    u=mid+half*np.sign(np.cos(th))*abs(np.cos(th))**.68
    z=.5+.5*np.sign(np.sin(th))*abs(np.sin(th))**.68
    p,q=self.skin_point(t,u,depth[0]+z*(depth[1]-depth[0]),'muscle')
    pts.append((p,q))
   center=np.mean([p for p,q in pts],axis=0)
   owner={self.owner:1.}
   factor=.11+.89*taper
   for anchor,dist in zip(ends,[j,14-j]):
    if anchor is None or dist>2:continue
    pos,n=anchor
    f=[1.,.54,.17][dist]
    center=center*(1.-f)+pos*f
    if name=="Brachialis" and j>11:center+=self.axes[1]*[0,4,1][dist]
    if name.startswith("Biceps") and j>11:center+=self.axes[1]*([0,3,1] if self.s=='M' else [0,5,3])[dist]
    if n!=self.owner:owner={n:f,self.owner:1.-f}
   rings.append([self.add(center+factor*(p-np.mean([v for v,_ in pts],axis=0)),owner,{k:v*taper for k,v in q.items()}) for p,q in pts])
  self.join(rings);self.record(name,begin)
 def muscle(self):
  side=self.side
  if not self.kind:
   A,B,C=self.joints
   fore=axis_matrix(B,C)
   neck=self.center(.005)
   radius=cross_point(self.s,1,.14,B,C,fore)+fore[1]*(18 if self.s=='M' else 14)
   ulna=cross_point(self.s,1,.005,B,C,fore)-fore[1]*(19 if self.s=='M' else 15)
   insertion=self.center(.55)+self.axes[0]*(13 if self.s=='M' else 10)
   acromion=(neck+self.axes[0]*20-self.axes[2]*11,'Clavicle'+side)
   coracoid=(neck+self.axes[1]*18-self.axes[0]*16,'Clavicle'+side)
   self.band('Deltoid',(.01,.55),(-42,44),(.04,.923),(acromion,(insertion,self.owner)))
   self.band('BicepsLong',(.035,.968),(47,92),(.32,1.),((neck+self.axes[1]*23,'Clavicle'+side),(radius,'Fore'+side)))
   self.band('BicepsShort',(.045,.95),(94,144),(.32,1.),(coracoid,(radius-self.axes[0]*4,'Fore'+side)))
   self.band('Brachialis',(.29,.96),(49,142),(0.,.285),((self.center(.30)+self.axes[1]*13,self.owner),(cross_point(self.s,1,.025,B,C,fore)-fore[0]*10+fore[1]*9,'Fore'+side)))
   self.band('Medial',(.12,.76),(148,201),(.02,.93))
   self.band('TricepsLong',(.025,.95),(204,260),(.02,1.),((neck-self.axes[1]*23,'Clavicle'+side),(ulna,'Fore'+side)))
   self.band('TricepsLateral',(.185,.967),(263,315),(.01,1.),((self.center(.19)-self.axes[1]*14,self.owner),(ulna+self.axes[0]*5,'Fore'+side)))
  else:
   origin=self.center(.015)
   lat=origin+12*self.axes[0]
   med=origin-12*self.axes[0]
   self.band('Radial',(.032,.925),(33,88),(.01,1.),((lat+5*self.axes[1],'Arm'+side),(self.center(.925)+self.axes[1]*14,self.owner)))
   self.band('Flexors',(.045,.96),(113,218),(.04,1.),((med,'Arm'+side),None))
   self.band('Ulnar',(.08,.94),(222,274),(.04,.98))
   self.band('Extensors',(.042,.96),(278,390),(.04,1.),((lat,'Arm'+side),None))
 def finish(self):
  old=self.old
  v=read(old.data.vertices)
  keep=np.asarray(self.keep)
  reverse=np.full(len(v),-1);reverse[keep]=np.arange(len(keep))
  faces=[]
  for p in old.data.polygons:
   ids=reverse[list(p.vertices)]
   if ids.min()>=0:faces.append(tuple(ids))
   else:assert ids.max()<0
  added=np.asarray(self.coords)
  new=np.vstack([v[keep],added])
  mesh=bpy.data.meshes.new(self.layer+' Sections '+self.s)
  mesh.from_pydata(native(new).tolist(),[],faces+self.faces)
  bm=bmesh.new();bm.from_mesh(mesh)
  bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces)[len(faces):])
  bm.to_mesh(mesh);bm.free()
  mesh.update()
  for p in mesh.polygons:p.use_smooth=True
  name=old.name
  old.name=name+'.prior'
  ob=bpy.data.objects.new(name,mesh)
  old.users_collection[0].objects.link(ob)
  ob.matrix_world=old.matrix_world
  mesh.materials.append(old.data.materials[0])
  groups=[ob.vertex_groups.new(name=g.name) for g in old.vertex_groups]
  for j,i in enumerate(keep):
   for g in old.data.vertices[int(i)].groups:groups[g.group].add([j],g.weight,'REPLACE')
  for i,owners in enumerate(self.weights):
   for n,w in owners.items():
    g=ob.vertex_groups.get(n) or ob.vertex_groups.new(name=n)
    if w:g.add([self.origin+i],float(w),'REPLACE')
  ob.modifiers.new('Drive','ARMATURE').object=self.rig
  ob.hide_set(True);ob.hide_render=True
  if self.layer=='Support':
   ids=np.array([old.data.attributes['SkinVertex'].data[i].value for i in keep]+[-1]*len(added),dtype='i')
   mesh.attributes.new('SkinVertex','INT','POINT').data.foreach_set('value',ids)
   ob['FasciaStart']=int(reverse[old['FasciaStart']])
  changes={k.name:(read(k.data)-v)[keep] for k in list(old.data.shape_keys.key_blocks)[1:]}
  extra=self.blue.fields(added[:,[0,2,1]]*[1,-1,1])
  extra={k:offset[:,[0,2,1]]*[1,1,-1] for k,offset in extra.items()}
  for n in (*FIELDS,'Deltoid','Wrist','DepotArm'):
   if self.layer=='Structure':continue
   extra[n]=np.array([q.get(n,np.zeros(3)) for q in self.moves])
  for n in dict.fromkeys([*changes,*extra]):
   delta=np.vstack([changes.get(n,np.zeros((self.origin,3))),extra.get(n,np.zeros_like(added))])
   if np.max(abs(delta))>1e-4:key(ob,n,new,delta)
  ob['SectionPaths']=json.dumps(self.book[self.layer])
  print(name,len(new),'retained',len(keep),'added',len(added))
  bpy.data.objects.remove(old,do_unlink=True)
 def build(self):
  for layer in ('Structure','Muscle','Support'):
   self.new(layer)
   for side in ('L','R'):
    for kind in range(2):
     self.fit(kind,side)
     if layer=='Structure':self.skeleton()
     elif layer=='Muscle':self.muscle()
     else:self.mantle()
   self.finish()
  self.rig['arm_bindings']=json.dumps(self.bindings,separators=(',',':'))
  self.rig['arm_paths']=json.dumps(self.book,separators=(',',':'))
if __name__=='__main__':
 out=Path(sys.argv[-1]).resolve()
 assert not out.exists() and out.stem==Path(bpy.data.filepath).stem
 for s in 'MF':
  person=Arm(s)
  if out.stem=='Adults':person.build()
 bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
