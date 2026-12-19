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
 return .99+.26*(1-cos(x))+.67/(1+exp(-10*(x-1.94)))+.046*cos(5*x)+.011*cos(11*x)
def trace(u,a,i,style):
 side=1 if u>0 else -1
 under=i<112
 b=random.uniform(.01,.036)
 if style==1:b*=.74
 root=surface(u,a)
 target=u+sin(1.1*u)*(.45+.21*cos(a))*(1-abs(u)/pi)+.09
 end=boundary(target)+random.uniform(.025,.176)
 if style==1:end-=.03
 if under:
  target=u+.04;end=boundary(target)+.017*sin(u*17)
 if style==3 and not under:end+=.09
 length=0
 if style==2:length=random.uniform(.255,.395)*min(1,max(0,(abs(target)-.6)*1.5))
 elif style==3:length=random.uniform(.085,.185)*min(1,max(0,(abs(target)-.5)*1.7))
 points=[];phase=random.uniform(0,2*pi)
 for k in range(17):
  t=k/16;f=min(1,t/(.62 if length else 1))
  x=u+(target-u)*f+.08*sin(pi*f)+(.17*(1-f)*sin(pi*f) if style==2 else 0)
  angle=a+(end-a)*f
  q,n,tri=surface(x,min(angle,2.12))
  if k==0:q=root[0]
  if k>0 and abs(q.x)>.096 and q.z<center.z+.042:q.x=.096*(1 if q.x>0 else -1)
  wave=V((cos(x),sin(x),0))
  depth=(.005 if under else b)*sin(pi*.8*f)**.65+.006*f
  q=q+n*depth
  r=max(0,(t-.62)/.38)
  if r and length:
   q.z-=length*r
   q.x+=side*.035*r
   q+=V((sin(x),-cos(x),0))*(.014*r+.038*r*r+.008*sin(5*r))
   q.y+=.072*r*r
   q+=wave*(.009*sin(r*7+phase)*r)
  if style==3 and not under:
   q+=min(1,t*3)*.009*(n*sin(22*t+phase)+wave*cos(22*t+phase))
  # Do not project towards the neck through the shoulder. Move the lower
  # part of each lock around the back or past the side of the shoulder.
  if length>0 and k>0:
   fall=max(0,min(1,(center.z-q.z-.115)/.14))
   route=.5-.5*cos(pi*fall)
   if abs(x)>1.43:
    q.y+=route*(max(q.y-.058*r,(.134 if sex=='M' else .112)+.014*sin(u*5))-q.y)
   else:
    q.y+=route*(min(q.y,-.139)-q.y)
  if k>0:
   direction=V((sin(x),-cos(x),max(.0,n.z)*.67)).normalized()
   for attempt in range(18):
    on,nn,ii,gap=tree.find_nearest(q)
    dot=nn.dot(q-on)
    threshold=min(.006,t*.026)
    if dot>threshold:break
    if q.z<center.z-.12:direction=V((0,1 if abs(x)>1.43 else -1,0))
    q+=direction*min(.018,max(.002,threshold-dot))
  points.append(q)
 return points,root[2]
cache={}
for sex in 'MF':
 o=bpy.data.objects['Skin'+sex];m=o.data
 tree=BVHTree.FromPolygons([v.co for v in m.vertices],[list(f.vertices) for f in m.polygons])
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
bpy.ops.wm.save_as_mainfile(filepath=str(base/'master'/'Hair.blend'),compress=True)
