"""Use the editable skin to anchor guide curves. Run on Adults.blend with Blender 4.4."""
import bpy, numpy as np, random, math
from math import sin,cos,pi,exp
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from pathlib import Path
base=Path(__file__).resolve().parents[1]
def surface(u,a):
 n=V((sin(u)*sin(a),-cos(u)*sin(a),cos(a)))
 q,normal,tri,dist=tree.ray_cast(center,n,.26)
 if q is None:raise ValueError((sex,u,a))
 return q,n,tri
def boundary(u):
 x=abs((u+pi)%(2*pi)-pi)
 # Keep the natural temple above the helix and let the occipital hair descend.
 return .975+.10*(1-cos(x))+.91/(1+exp(-9.3*(x-2.00)))+.027*cos(6*x)-.022*sin(3*u)
def mix(a,b,t):return a+(b-a)*t
def ease(x):
 x=max(0.,min(x,1.))
 return x*x*(3-2*x)
def trace(u,a,i,style):
 rng=random.uniform
 side=1 if u>0 else -1
 base_layer=i<112
 front=i>=112 and abs(u)<.91
 cascade=style!=1 and not base_layer and not front
 fringe=not base_layer and i%9==0
 back=abs(u)>1.42
 coil=style==3 and not base_layer
 length=rng(.322,.426) if style==2 else rng(.168,.27)
 if base_layer:a=.018
 elif cascade:
  a=rng(.045,.75)
  if i%3==1:a=rng(.045,.26)
 else:a=rng(.07,.72)
 if fringe:a=rng(.46,.82)
 # Choose an angular path from the part to the outer contour.
 target=u
 if front:target+=.92*(1-abs(u)/1.5) if style==1 else side*.50*(1.-abs(u)/1.25)
 if style==1 and not base_layer:target+=.34*math.cos(.85*u)
 if cascade:
  if back:target=side*mix(2.09,pi,(abs(u)-1.42)/(pi-1.42))
  else:target=side*mix(.86,1.19,(abs(u)-.91)/.51)
 end=boundary(target)
 if not base_layer:
  end+=rng(.01,.18) if not cascade else rng(.02,.16)
  if front:end+=.095*(1+sin(target*5+.25)) if style==1 else .06*cos(target*3.)
  if style==1:end+=.03*sin(3*target)
  if not cascade and 1.22<abs(target)<1.77:end=min(end,1.04+.04*math.sin(7*target))
  if front and style==2:end+=.115*abs(sin(3.5*target))
  if front and style==3:end+=.17*abs(sin(2.6*target))
 volume=rng(.013,.026) if style==1 else rng(.014,.032)
 if coil:volume+=.004
 if fringe:volume*=.46
 phase=rng(0,2*pi)
 pts=[]
 for k in range(17):
  t=k/16
  f=min(1.,k/8) if cascade else t
  # Stagger the two banks of the part and turn them around an off-centre whorl.
  if base_layer:
   x=u+1.14*(1-f)**3+.055*sin(2*pi*f)
   angle=mix(a,end,f)+(.008*sin(i*18.83+.137*i*i)+.012*sin(i*1.883))*f**6
  else:
   swirl=(.29 if style==1 else .17)*sin(pi*f)
   x=mix(u,target,f)+swirl
   angle=mix(a,end,f)
  direction=V((sin(x)*sin(angle),-cos(x)*sin(angle),cos(angle)))
  if not base_layer:
   direction.x+=(1-f)**2*(.10+side*.042+.050*direction.y)
   direction.normalize()
  q,n,tri=surface(math.atan2(direction.x,-direction.y),math.acos(max(-1.,min(1.,direction.z))))
  if k==0:
   root=faces_map[tri]
   pts.append(q)
   continue
  if base_layer:
   depth=.0045+.004*sin(pi*f)
  else:
   depth=.004+.008*f+volume*sin(pi*.85*f)**.75
   if coil:depth+=.009*(1.+sin(16*t+phase))*min(1.,t*5)
  wave=V((cos(x),sin(x),0))
  q+=n*depth
  if coil:q+=wave*(.009*cos(t*21+phase)*min(1.,t*5))
  if cascade and k<=8:
   # Lift from the crown, then swing away from the cheek or the back of the skull.
   arc=ease((f-.35)/.65)
   if back:
    q.y+=.020*arc
    q.x+=side*.006*arc
   else:
    q.x+=side*.013*arc
    q.y-=.005*arc
  if cascade and k>8:
   r=(k-8)/8
   q=pts[8].copy()
   q.z-=length*r
   sway=(.009*sin(7*r+phase)+.013*sin(pi*r))*ease(5*r)
   if back:
    q.x+=(.023*side*(pi-abs(u))+sin(6*u)*.008)*r+sway
    q.y+=.018*r
   else:
    q.x+=side*(.013*r+sin(pi*r)*.014)+sway
    q.y-=.011*r
   if coil:
    q.x+=.016*(sin(r*14+phase)-sin(phase))
    q.y+=.012*(cos(r*14+phase)-cos(phase))
   # Route the hanging locks on the anterior or posterior side of the shoulder.
   fall=ease((center.z-q.z+.049)/.206)
   if back:
    q.y=mix(q.y,(.164 if sex=='M' else .126)+.013*sin(5*u)+.013*cos(6*r+phase)+.013*r,fall)
   else:
    q.y=mix(q.y,-.181-.012*cos(8*u)-.013*sin(5*r+phase)-.012*r,fall)
  # The contact margin includes ribbon width and curvature, without moving roots.
  for attempt in range(9):
   on,normal,face,dist=tree.find_nearest(q)
   gap=normal.dot(q-on)
   margin=.004 if base_layer else min(.010,.004+k*.001)
   if gap>=margin-.00001:break
   q+=normal*(margin-gap+.0002)

  pts.append(q)
 # Smooth abrupt changes of curvature without changing the binding or end.
 if cascade:
  for iteration in range(4 if not coil else 2):
   pts=[pts[0]]+[p.lerp((pts[k-1]+pts[k+1])*.5,.52 if k in (7,8,9,10,11) else .18) for k,p in enumerate(pts[1:16],1)]+[pts[-1]]
  for k,q in enumerate(pts[1:]):
   on,normal,_,dist=tree.find_nearest(q)
   gap=normal.dot(q-on)
   if gap<.008:pts[k+1]=q+normal*(.008-gap)
 # Send the upper arc behind the ear before it descends to the nape.
 if 112<=i<184:
  # Short soft hairs lie along the temples instead of extending the polygon cap.
  side=1 if i>=148 else -1
  arc=((i-112)%36+.5)/36
  start=side*(arc*.93+.015)
  span=side*(.18+.13*sin(i*8.3))+.081
  pts=[]
  for k in range(17):
   t=k/16
   phi=start+span*t
   angle=boundary(phi)-.28+.285*t+.065*sin(pi*t)+.078*t*sin(4.1*i)+.053*t
   q,n,triangle=surface(phi,angle)
   if k==0:root=faces_map[triangle]
   else:q+=n*(.0032+.0039*sin(pi*t)+.002*t)
   pts.append(q)
 elif not base_layer and abs(target)>1.64:
  for q in pts[1:]:
   if q.z<center.z+.090:
    clearance=ease((center.z+.090-q.z)/.070)
    q.y+=max(0.,.083-q.y)*clearance
 return pts,root
cache={}
for sex in 'MF':
 o=bpy.data.objects['Skin'+sex];m=o.data
 m.calc_loop_triangles()
 faces_map=[t.polygon_index for t in m.loop_triangles]
 tree=BVHTree.FromPolygons([v.co for v in m.vertices],[list(t.vertices) for t in m.loop_triangles],all_triangles=True)
 arm=bpy.data.objects['Drive.'+sex]
 center=V((0,-.014,arm['eye'][2]+.017))
 for style in range(1,4):
  random.seed(1700+style)
  data=bpy.data.curves.new(sex+str(style),'CURVE');data.dimensions='3D'
  faces=[]
  for i in range(720):
   # Comb around a slightly off-centre part, with a small crown whorl.
   u=random.uniform(-pi,pi)
   a=random.uniform(.012,boundary(u)*.96)
   if i<112:u=-pi+2*pi*i/112;a=.006
   pts,tri=trace(u,a,i,style)
   faces.append(tri)
   sp=data.splines.new('POLY');sp.points.add(len(pts)-1)
   for k,(pt,v) in enumerate(zip(sp.points,pts)):
    pt.co=(*v,1);pt.radius=(1-k/16)**.57
  data['root_face']=faces;data['surface']=o.name;data['uv']=m.uv_layers.active.name
  cache[data.name]=(data.name,arm['eye'][2])
  data.use_fake_user=True
for o in list(bpy.data.objects):bpy.data.objects.remove(o,do_unlink=True)
for i,(name,eye) in enumerate(cache.values()):
 data=bpy.data.curves[name]
 data.bevel_depth=.0013;data.bevel_resolution=0
 o=bpy.data.objects.new(name,data);bpy.context.scene.collection.objects.link(o)
 o.location=(.52*(i%3-1),0,-eye+.84*(1-i//3))
bpy.context.preferences.filepaths.save_version=0
import sys
destination=Path(sys.argv[sys.argv.index('--')+1]).resolve()
bpy.ops.wm.save_as_mainfile(filepath=str(destination),compress=True)
