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
def crown(x,y):
 # Project the tangent plane using angular distance from the top of the skull.
 return surface(math.atan2(x,-y),max(.001,min(2.48,math.hypot(x,y))))

def settle(pts,head,sex):
 # Sculpt the free lengths against separate shoulder and torso profiles.
 # These controls are relative to the neck/head pivot, in Blender metres.
 if pts[-1][2]>head-.035:return
 male=sex=='M'
 front=pts[-1][1]<0.
 tip=pts[-1]
 # Let neighbouring lengths separate on the collarbone and turn as a group.
 arc=min(1.,max(-1.,(abs(tip[0])-.122)/.021))
 side=1. if tip[0]>0. else -1.
 for q in pts[2:]:
  depth=head-q[2]
  w=ease((depth+.088)/.136)
  if not w:continue
  if front:
   chest=ease((depth-.052)/.207) if male else ease((depth-.073)/.174)
   border=(.073+.087*chest if male else .055+.099*chest)
   spread=(.06+.52*ease((depth+.024)/.153))*(-q[1]-.174)
   target=border+spread+.012+.005*arc*arc+.018*(1.-ease((depth-.006)/.132))
   target-=(.016 if male else .024)*ease((depth+.050)/.126)
   target-=(.008 if male else .019)*arc*ease((depth-.050)/.105)
   q[1]=mix(q[1],-target,w)
   q[0]*=1.-.085*w
   q[0]+=side*(.016*arc-.005)*ease((depth-.026)/.139)
   q[0]+=side*.012*ease((depth-.188)/.117)
   q[1]-=.006*ease((depth-.218)/.108)
  else:
   crest=ease((depth+.032)/.172)
   taper=ease((depth-.174)/.149)
   border=(.097+.040*crest-.014*taper if male else .069+.021*crest-.022*taper)
   spread=.61*(q[1]-(.172 if male else .132))
   border-=(.011 if male else .003)*ease((depth+.050)/.134)
   q[1]=mix(q[1],border+spread,w)
   q[0]*=1.-.19*w

def trace(u,i,style):
 rng=random.Random(5830+style*731+i)
 if i<112:
  # Inner cover. Consistent circumferential order, including at the nape.
  pts=[]
  for k in range(17):
   f=k/16.
   # Flow around the part instead of terminating the lining in a comb.
   bank=1 if u>(-.31 if style==1 else -.05) else -1
   margin=.116*bank*exp(-3.5*u*u) if style!=1 else .13*exp(-2.3*u*u)
   phi=u+.64*(1-f)**3+.034*sin(2*pi*f)+margin*ease((f-.51)/.49)
   hairline=boundary(u)-(.045+.026*sin(17*u))*exp(-1.55*u*u)
   q,n,tri=surface(phi,mix(.014,hairline+.017*sin(13*u)*f**4,f))
   if not k:root=faces_map[tri]
   else:q+=n*(.0045+.004*sin(pi*f))
   pts.append(q)
  return pts,root
 if i<184:
  side=-1 if i<148 else 1
  r=((i-112)%36+rng.uniform(.18,.82))/36.
  angle=side*(.015+1.28*r**1.34)
  curl=side*(.13+.20*(1.-r)) if style!=1 else .39*(1-r)+side*.09
  pts=[]
  # Stagger the transition from vellus-like wisps to the main part.
  end=.012+rng.uniform(-.069,.060)+.024*sin(angle*6.)+.024*sin(angle*19.)
  curl+=rng.uniform(-.095,.105)
  for k in range(17):
   t=k/16.
   phi=angle+curl*t+.040*sin(t*pi)+.021*sin(angle*28.+t*4.)*t*t
   q,n,tri=surface(phi,boundary(phi)-.19*(1-t)+end*t)
   if not k:root=faces_map[tri]
   else:q+=n*(.0035+.004*sin(t*pi)+.0015*t)
   pts.append(q)
  return pts,root
 # 67 locks with eight slightly different paths in each. Interior cards
 # establish volume, thinner cover strands separate at the tips.
 family,child=divmod(i-184,8)
 lock=random.Random(727+style*2063+family)
 x=(family+.5+lock.uniform(-.20,.20))/67.
 u=(x-.5)*2*pi
 sign=-1 if u<0 else 1
 forward=abs(u)<.90
 back=abs(u)>1.55
 hang=style!=1 and not forward
 coil=style==3
 short=style==1
 phi=lock.uniform(-pi,pi)
 # Keep nearby fibres in phase and keep the two sides of the part distinct.
 phase=phi+rng.uniform(-.13,.13)
 rank=(child-3.5)/3.5
 dev=rank*.097+rng.uniform(-.010,.010)
 bulk=lock.uniform(.016,.025) if short else lock.uniform(.018,.032)
 bulk+=rank*.005+rng.uniform(-.002,.002)
 if coil:bulk+=.009
 # Avoid lifted strips across the transition from the part to long locks.
 if hang:bulk-=.011*exp(-((u+1.42)/.54)**2)
 if short:bulk-=.009*exp(-((u-.83)/.33)**2)
 # The part runs from the forehead to a whorl behind the crown.
 # Interleave shallower roots to fill the swept scalp between major locks.
 line_x=-.31 if short else -.074 if style==2 else .12
 bank=1 if u>line_x else -1
 start_y=-.62+.86*ease(abs(u)/2.34)+lock.uniform(-.115,.115)
 start_y+=rng.uniform(-.074,.074)
 start_x=line_x*(.72-.44*start_y)+bank*(.027+abs(rank)*.047)+.065*sin(4.1*start_y)
 if abs(u)>1.7:
  start_x+=.08*sin(1.8*u)
  start_y+=.054*cos(3.*u)
 if child in (1,3,6) and abs(u)>1.:
  start_x,start_y=mix(start_x,sin(u)*.36,.82),mix(start_y,-cos(u)*.34,.82)
  bulk*=.78
 # Ends are measured along the frontal, temporal and occipital margins.
 end_phi=u+dev
 if short:
  end_phi+=.14*cos(.83*u)
  end=boundary(end_phi)+.062+lock.uniform(-.028,.078)
  if forward:end+=.13+.094*cos(end_phi*4.+.3)
  if abs(u)>1.26 and abs(u)<1.70:end=min(1.08,end)
 elif forward:
  end_phi=bank*(.36+.86*abs(u))+.55*dev
  end=boundary(end_phi)+.05+.092*abs(u)+lock.uniform(-.028,.045)
 elif back:
  end_phi=sign*mix(1.89,pi+.028,(abs(u)-1.55)/(pi-1.55))+dev
  end=boundary(end_phi)+.062
 else:
  end_phi=sign*mix(.95,1.32,(abs(u)-.90)/.65)+dev
  end=1.19
 end+=rng.uniform(-.067,.078)
 if hang and back and child in (1,3,6):end+=.05
 if coil and forward:end+=.02+.069*sin(3.1*u)**2
 length=(lock.uniform(.336,.43) if style==2 else lock.uniform(.221,.305))+rng.uniform(-.022,.022)
 # A shared arc between two surface sites, with an offset for root lift.
 ex,ey=sin(end_phi)*end,-cos(end_phi)*end
 sway=(.42 if forward else .19) if short else (.17 if forward else .13)
 pts=[]
 for k in range(17):
  t=k/16.
  f=min(1.,k/(8 if hang else 16))
  s=sin(pi*f)
  x=mix(start_x,ex,f)
  y=mix(start_y,ey,f)
  if short and forward:
   # Short side sweep, with the leading strand just above the brows.
   x-=s*(.28 if bank>0 else .08)
   y-=s*.10
  else:
   x+=s*sign*sway
   y-=s*.096
  if back:
   x+=.12*sin(pi*f)*cos(2.5*f)
   y+=.12*sin(pi*f)*sin(2.5*f)
  if coil:
   x+=.053*sin(8*f+phase)*s
   y+=.034*cos(8*f+phase)*s
  q,n,tri=crown(x,y)
  if not k:
   root=faces_map[tri]
   pts.append(q)
   continue
  lift=.004+.006*f+bulk*max(.0,sin(pi*.93*f))**.78
  if short and forward:lift+=.009*s
  if coil:lift+=.0035*sin(9.*f+phase)*s
  q+=n*lift
  if hang:
   a=ease((f-.27)/.73)
   if back:
    q.y+=.017*a
    q.x+=sign*.006*a*min(1.,(pi-abs(u))*3.)
   else:
    q.x+=sign*.012*a
    q.y-=.002*a
   if k>8:
    r=(k-8)/8.
    q=pts[8].copy()
    q.z-=length*r
    drop=center.z-q.z
    fall=ease((drop+.037)/.185) if back or not coil else ease((drop+.019)/.222)
    if back:
     q.x+=sign*.015*(pi-abs(u))*r
     q.x+=.008*sin(4.*r+phase)
     q.y=mix(q.y,(.160 if sex=='M' else .124)+.014*cos(4.*u)+.012*r+.009*cos(7*r+phase),fall)
    else:
     q.x+=sign*(.012*r+.011*sin(pi*r))
     # Shape the contour over the clavicle before it falls across the chest.
     level=(.168 if sex=='M' else .174) if coil else .177
     q.y=mix(q.y,-level-.009*cos(8*u)-.007*r,fall)
    if coil:
     # Helical locks with a shared phase.
     wave=(.022+.004*cos(u*11))*ease(5.7*r)
     theta=(11.6+.7*sin(4*u))*r+phase
     q.x+=wave*sin(theta)
     q.y+=wave*cos(theta)
     # Give the last half turn a compact, individually tapered end.
     q.x+=.006*sin(4*r+phase)*r
     q.z+=.007*cos(theta)*r
    else:
     q.x+=.010*(sin(5.3*r+phase)-sin(phase))+.005*sin(pi*r*2)
     q.y+=.008*sin(5*r+phase)*ease(4*r)
    if not back:
     q.y=min(q.y,-(.148 if sex=='F' else .138)*ease((drop+.015)/.216))
    if back and sex=='M':
     # Avoid the medial upper back during extension of the chest cage.
     q.y=max(q.y,.165*ease((drop+.026)/.182))
  if hang and back:
   # Broaden the rear fall symmetrically across the nape, including the
   # centre seam. The back clearance is controlled separately in depth.
   seam=ease((abs(u)-2.40)/.66)*ease((center.z-q.z+.044)/.104)
   q.x-=sign*.008*seam
  if hang:
   # Sweep over the ear first. Spread the temple families in depth
   # before the unsupported lengths separate toward the shoulders.
   level=center.z-q.z
   lateral=ease((abs(u)-1.04)/.45)*ease((2.26-abs(u))/.65)
   band=ease((level+.082)/.085)*(1.-ease((level-.03)/.132))
   if lateral>0:
    reach=(.137 if sex=='M' else .129)+.009*rank+.007*cos(phase+level*16)
    if coil:reach+=.005
    q.x=mix(q.x,sign*reach,band*lateral)
    sweep=mix(-.066,.089,ease((abs(u)-1.13)/.7))+.018*rank
    q.y=mix(q.y,sweep,band*lateral)
   if back:
    q.y-=.009*ease((level-.042)/.068)*(1.-ease((level-.107)/.083))
   elif sex=='M':
    q.y-=.005*ease((level-.169)/.074)
  if (back or (short and abs(end_phi)>1.54)) and abs(end_phi)>1.54 and q.z<center.z+.090:
   q.y+=max(0.,.063-q.y)*ease((center.z+.090-q.z)/.070)*(1.-ease((abs(q.x)-.108)/.022))
  elif not back and q.z<center.z+.082 and q.z>center.z-.12:
   q.y-=max(0.,q.y+.034)*ease((center.z+.082-q.z)/.072)*(1.-ease((abs(q.x)-.108)/.022))
  pts.append(q)
 # Round the arc at the top of the ear, leaving the root exactly on the mesh.
 for z in range(2 if coil else 3):
  pts=[pts[0]]+[p.lerp((pts[j-1]+pts[j+1])*.5,.45 if hang and j in (7,8,9) else (.049 if coil else .12))for j,p in enumerate(pts[1:-1],1)]+[pts[-1]]
 # Keep each member near its family while removing isolated high corners.
 for _ in range(2):
  pts=[pts[0]]+[p.lerp((pts[j-1]+pts[j+1])*.5,.28 if (not hang or j<8) else .05) for j,p in enumerate(pts[1:-1],1)]+[pts[-1]]
 for k,q in enumerate(pts[1:],1):
  for attempt in range(6):
   on,normal,_,_=tree.find_nearest(q)
   gap=normal.dot(q-on)
   margin=min(.0105,.0045+k*.0014)
   if gap>=margin-.00001:break
   q+=normal*(margin-gap+.0003)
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
  data=bpy.data.curves.new(sex+str(style),'CURVE');data.dimensions='3D'
  faces=[]
  head=arm.data.bones["Head"].head_local.z
  for i in range(720):
   # Comb around a slightly off-centre part, with a small crown whorl.
   pts,tri=trace(-pi+2*pi*i/112,i,style)
   if style==2:settle(pts,head,sex)
   faces.append(tri)
   sp=data.splines.new('POLY');sp.points.add(len(pts)-1)
   for k,(pt,v) in enumerate(zip(sp.points,pts)):
    pt.co=(*v,1);pt.radius=(1-k/16)**.57
  data['root_face']=faces;data['surface']=o.name;data['uv']=m.uv_layers.active.name
  cache[data.name]=(data.name,arm['eye'][2])
  data['family_size']=8
  data['part_line']=(-.31,-.074,.12)[style-1]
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
assert not destination.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(destination),compress=True)
