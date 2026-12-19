"""Articular ends in each adult's local cubital frame, in mm."""
import numpy as np
def norm(p):return p/np.linalg.norm(p)
def basis(s,elbow,wrist):
 z=norm(wrist-elbow)
 x=norm(np.cross([0.,0.,1.],z))
 y=np.cross(z,x)
 # Mean direction of the flexion plane, not a fixed run-time hinge.
 a=norm(x+.46*y-.06*z)
 b=norm(np.cross(z,a))
 return np.stack([a,b,np.cross(a,b)])
def ends(s,elbow,wrist):
 m=s=='M'
 k=1. if m else .81
 t=np.arange(16)*np.pi/8.
 def arc(cx,cy,cz,rx,ry,curve=0.,tilt=0.):
  x=np.cos(t);y=np.sin(t)
  return np.stack((cx+rx*x,cy+ry*y,cz+tilt*x+curve*y),axis=1)
 def points(*rings):
  return np.vstack(rings)*k@basis(s,elbow,wrist)+elbow
 # A wider distal ridge and a rounded bearing facing the forearm.
 hum=points(arc(9 if m else 4,-2,-35,10,9),arc(6 if m else 3,-1,-15,14,10),arc(4,0,-3,16,10),arc(4,0,4,14,8.5),arc(4,0,8.6,7.8,4))
 # Posterior lip, base of trochlear notch, and diaphyseal transition.
 ulna=points(arc(-2,-15,-4,6,3.4),arc(-2,-14,6,7,4.2),arc(2,-11,16,6.2,5.3),arc(5 if m else 1,-12,30,6.,5.2))
 radial=points(arc(11,2,10.95,6.1,5.4),arc(11,2,14.6,6.4,5.7),arc(11,1,20,5.1,4.4),arc(13 if m else 8,0,31,4.8,4.3))
 return hum,ulna,radial

# Fitted centre offsets in rest space for each ring around the tendon.
CORRECTIONS={"M":{"BicepsLong":{"11":[0.3973,0.1204,0.5508],"12":[0.7166,-0.2565,1.4117],"13":[-0.1934,0.7051,-0.6339]},
 "BicepsShort":{"11":[-0.2853,-0.3308,0.55],"12":[-0.8583,-1.6762,1.9241],"13":[-0.6029,1.2972,1.2527]},
 "Brachialis":{"11":[0.1775,0.3496,-0.6265],"12":[-0.0851,1.3131,1.825],"13":[0.3722,-1.1229,2.9654],"14":[-3.8556,2.7659,1.3118]},
 "TricepsLong":{"12":[-0.8332,0.2439,-2.0218]},
 "TricepsLateral":{"14":[2.07,-4.729,-0.627]},
 "Flexors":{}},
 "F":{"BicepsLong":{"11":[0.5729,0.2843,0.8826],"12":[0.1483,-0.0426,1.4253]},
 "BicepsShort":{"11":[0,0,0],"12":[-.2,-1.05,1.22],"13":[-.32,-.61,2.48]},
 "Brachialis":{"11":[-0.5147,-0.1329,0.7468],"12":[-.45,.75,1.04],"13":[0.7589,-1.2282,3.7231]},
 "TricepsLong":{"11":[-0.4625,-0.2891,0.1255],"14":[-.24,-.29,-.9]},
 "TricepsLateral":{"14":[3.8149,1.5176,0.4425]},
 "Extensors":{"2":[0.877,0.2755,-0.6364]}}}
def tendon(s,n,pts,o,wrist):
 t=basis(s,o,wrist)
 m=s=='M'
 coords={
  'Flexors':([(-14,0,0),(-10,1,14),(-6,2,30)] if m else [(-11,2,1),(-9,3,12)]),
  'Brachialis':([(20,12,-25),(8,14,0),(1,4,15)] if m else [(6,11,-21),(2,12,0),(0,4,12)]),
  'TricepsLong':([(4,-11,-46),(1,-21,-17),(2,-21,-3)] if m else [(-5,-14,-14),(-4,-16,-2)]),
  'TricepsLateral':([(9,-22,-1)] if m else [(2,-17,1)])
 }
 if n not in coords and n not in CORRECTIONS[s]:return pts
 loc=coords.get(n,[])
 q=pts.copy().reshape(-1,16,3)
 for j,c in enumerate(loc):
  i=j if n=='Flexors' else len(q)-len(loc)+j
  q[i]=q[i]-q[i].mean(0)+np.array(c)@t+o
 for i,v in CORRECTIONS[s].get(n,{}).items():q[int(i)]+=np.array(v)
 if s=='F' and n=='BicepsShort':
  for i in (11,12,13):
   center=q[i].mean(0)
   q[i]=center+(q[i]-center)*(.85 if i==11 else .60)
 return q.reshape(-1,3)

if __name__=='__main__':
 import bpy,sys,json
 from pathlib import Path
 sys.path.insert(0,str(Path(__file__).resolve().parent))
 from thorax import read,native
 dest=Path(sys.argv[-1]).resolve()
 assert not dest.exists() and dest.name=='Adults.blend'
 for tag in 'MF':
  ob=bpy.data.objects['Structure'+tag]
  rig=bpy.data.objects['Drive.'+tag]
  groups=json.loads(rig['arm_paths'])['Structure']
  old=read(ob.data.vertices)
  new=old.copy()
  for side in 'LR':
   flip=np.array([1 if side=='L' else -1,1,1])
   def joint(n):
    x,y,z=rig.data.bones[n+side].head_local
    return np.array([x,z,-y])*flip*1000
   positions=ends(tag,joint('Fore'),joint('Hand'))
   for name,lr,part,u,w in groups:
    if side!=lr:continue
    model=positions[['Humerus','Ulna','Radius'].index(name)]*flip
    if name=='Humerus':new[w-len(model):w]=model
    else:new[u:u+len(model)]=model
  for key in ob.data.shape_keys.key_blocks:
   key.data.foreach_set('co',native(read(key.data)+new-old).astype('f').ravel())
  ob.data.vertices.foreach_set('co',native(new).astype('f').ravel())
  ob.data.update()
  print(tag,'reformed',int(sum(np.linalg.norm(old-new,axis=1)>.001)))
  muscle=bpy.data.objects['Muscle'+tag]
  v=read(muscle.data.vertices)
  target=v.copy()
  for n,side,k,start,end in json.loads(rig['arm_paths'])['Muscle']:
   flip=np.array([1 if side=='L' else -1,1,1])
   target[start:end]=tendon(tag,n,v[start:end]*flip,joint('Fore'),joint('Hand'))*flip
  from thorax import reset
  reset(muscle,target)
 bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
