"""H08. Sculpt editable local targets on a copy of the accepted adult masters.
All design calculations use millimetres in the game basis, Y up, Z forward.
"""
import bpy, sys, json
import numpy as np
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pinch import opposition

def game(p):
 return np.asarray(p,dtype=float)[...,[0,2,1]]*[1000,1000,-1000]

def blender(p):
 return np.asarray(p,dtype=float)[...,[0,2,1]]*[.001,-.001,.001]

def smooth(t,a,b):
 x=np.clip((t-a)/(b-a),0.,1.)
 return x*x*(3.-2.*x)

def points(obj):return game([v.co[:] for v in obj.data.vertices])

def foot_fields(p,sex,height,axis,skin=True):
  m=sex=='M'
  sign=np.sign(p[:,0])
  pos=p.copy()
  pos[:,0]*=sign
  out={}
  def add(name,weight,dx=0.,dy=0.,dz=0.):
   out[name]=np.stack([sign*weight*dx,weight*dy,weight*dz],axis=1)
  # Tilt the transverse axis with the observed outward splay of each pair of feet.
  x,y,z=pos.T
  foot=smooth(y,height-15,height-47)
  center=axis+(z*.31 if m else (z*.28-6))
  add('FootWidth',foot,dx=(x-center)*.148)
  add('Instep',foot*smooth(z,-24,52)*smooth(z,145,90)*smooth(y,4,53),dy=10 if m else 8)
  ahead=np.maximum(z-(117 if m else 110),0)
  add('Toes',foot,dx=.045*ahead,dz=.204*ahead)
  add('ToePad',foot*smooth(z,114,150)*smooth(y,3,26),dy=5 if m else 4)
  pad=foot*smooth(z,28,(-39 if m else -18))
  add('Heel',pad,dx=.066*(x-center),dz=-12 if m else -9)
  if skin:
   add('HeelSeat',smooth(y,25,5)*smooth(z,43,1),dy=-1.52)
  return out

class Extremities:
 def __init__(self,sex):
  self.sex=sex
  self.arm=bpy.data.objects['Drive.'+sex]
  self.skin=bpy.data.objects['Skin'+sex]
  arm=self.arm
  skin=self.skin.data
  skin.calc_loop_triangles()
  bones=[[b.name,b.parent.name if b.parent else '',(game(b.head_local)*.001).tolist()] for b in arm.data.bones]
  self.weights,_=opposition(sex,points(self.skin)*.001,np.array([list(t.vertices)[::-1] for t in skin.loop_triangles]),bones)
  self.bones=bones
  if sex=='M':
   # First pair in each quad is its preferred diagonal during left pinch.
   self.skin["thenar_diagonals"]=json.dumps([[5148,5246,5245,4986],[5346,5245,5148,5349],[5349,5139,5245,5344],[5245,5073,5139,5246]])
  self.joints={n:np.asarray(v)*1000 for n,_,v in bones}
  self.w=self.joints['HandL']
  self.ankle=self.joints['FootL']
  self.bilateral='HandR' in self.joints
  self.male=sex=='M'
  # Use the same four proximal/distal opposition pivots in the editor and in play.
  bpy.context.view_layer.objects.active=arm
  arm.hide_set(False)
  bpy.ops.object.mode_set(mode='EDIT')
  for side in ('LR' if self.bilateral else 'L'):
   for i in ['0','1']:
    a=arm.data.edit_bones['Digit'+i+side]
    b=arm.data.edit_bones['Tip'+i+side]
    a.head=Vector(blender(self.joints[a.name]))
    a.tail=b.head=Vector(blender(self.joints[b.name]))
  bpy.ops.object.mode_set(mode='OBJECT')

 def fields(self,p,normals=None):
  m=self.male
  sign=np.sign(p[:,0])
  pos=p.copy()
  pos[:,0]*=sign
  x,y,z=(pos-self.w).T
  down=-y
  side=smooth(x,-155,-105)*smooth(x,125,80)*smooth(down,0,38 if m else 29)*smooth(down,290,245)
  if not self.bilateral:side*=sign>0
  out={}
  zero=0*x
  def add(name,weight,dx=zero,dy=zero,dz=zero):
   out[name]=np.stack([sign*weight*dx,weight*dy,weight*dz],axis=1)
  # The thenar mass lies on the medial side of the thumb metacarpal.
  # Vary its location separately from active opposition.
  base=side*smooth(z,1 if m else -1,32 if m else 23)*smooth(x,20 if m else 22,-8 if m else 0)
  thumb=base*smooth(down,131 if m else 109,79 if m else 62)
  cushion=np.exp(-((down-(50 if m else 35))/(34 if m else 27))**2-((z-(41 if m else 29))/(26 if m else 22))**2)
  add('Thenar',thumb,dx=-(3.2 if m else 2.8)-3.8*cushion,dy=-1.2,dz=3.3)
  width=side*smooth(down,0,65 if m else 52)
  add('Hand',width,dz=(z-(9 if m else 0))*.125)
  depth=side*smooth(down,135 if m else 100,96 if m else 70)
  add('PalmDepth',depth,dx=(x-(6 if m else 10))*.15)
  # Keep the wrist, palm and knuckle crease fixed. Extension is distal.
  start=110 if m else 84
  stretch=np.maximum(0.,down-start)**1.08*.101
  add('Digits',side,dy=-stretch)
  if normals is not None:
   # Increase finger pulp normal to the palm. Avoid widening the interdigital webs.
   digit=np.zeros(len(p))
   for j,groups in self.weights.items():
    digit[j]=sum(w for w,i in groups if self.bones[i][0].startswith(('Digit','Tip')))
   pulp=side*digit*smooth(down,52 if m else 39,84 if m else 67)
   add('FingerPad',pulp,dx=normals[:,0]*sign*(1.85 if m else 1.5),dy=normals[:,1]*.24)
  out.update(foot_fields(p,self.sex,self.ankle[1],self.ankle[0],normals is not None))
  return out

 def author(self):
  arm=self.arm
  offsets=json.loads(arm['segment_offsets'])
  names=list(self.joints)
  for k,field in self.fields(np.array(list(self.joints.values()))).items():
   displacements={n:(delta*.001).tolist() for n,delta in zip(names,field) if n.startswith(('Digit','Tip')) and np.linalg.norm(delta)>.001}
   if displacements:offsets[k]=displacements
  arm['segment_offsets']=json.dumps(offsets,separators=(',',':'))
  for layer in ['Skin','Structure','Muscle','Support']:
   obj=bpy.data.objects.get(layer+self.sex)
   if obj is None:continue
   v=points(obj)
   normals=game([q.normal[:] for q in obj.data.vertices])*.001 if layer=='Skin' else None
   fields=self.fields(v,normals)
   print(obj.name,'peak mm',{k:round(np.max(np.linalg.norm(q,axis=1)),3) for k,q in fields.items()})
   if not obj.data.shape_keys:obj.shape_key_add(name='Basis')
   for name,q in fields.items():
    if not np.any(abs(q)>.001):continue
    assert name not in obj.data.shape_keys.key_blocks,name
    key=obj.shape_key_add(name=name,from_mix=False)
    key.slider_min=-1.
    key.data.foreach_set('co',blender(v+q).astype('<f').ravel())
if __name__=='__main__':
 destination=Path(sys.argv[-1]).resolve()
 assert not destination.exists() and destination.stem in ('Adults','Forearm')
 for sex in 'MF':Extremities(sex).author()
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(destination),compress=True)
