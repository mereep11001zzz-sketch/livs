"""Blender 4.4. Adult review cages. Run with --factory-startup -Y -b --python."""
from math import pi,sin,cos,exp,sqrt
import bpy, sys, os, numpy as np
from pathlib import Path
from mathutils import Vector as V
base=Path(__file__).resolve().parents[1]
bundle=Path(sys.argv[sys.argv.index('--')+1]).resolve()
bpy.ops.wm.read_factory_settings(use_empty=True)
def mat(n,col):
 m=bpy.data.materials.new(n)
 m.diffuse_color=(*col,1)
 return m
mats=[mat('Porcelain',(.72,.54,.43)),mat('Cortex',(.95,.81,.59)),mat('Fascicles',(.61,.16,.10)),mat('Support',(.94,.57,.17)),mat('Tendon',(.82,.71,.57))]
def obj(n,d):
 o=bpy.data.objects.new(n,d);collection.objects.link(o);return o

# Separate neutral adult designs in mm. x = lateral, y = posterior, z = superior.
plans={
'M':dict(source='male',height=1815,hip=(88,8,906),knee=(85,-19,498),ankle=(97,3,89),waist=1012,thorax=(155,110,1212),shoulder=(196,7,1370),elbow=(317,33,1110),wrist=(400,0,924),palm=(419,-12,814),head=(0,-18,1626),eye=(40.6,-84.3,1630),pelvis=(129,82,951),neck=1435,source_h=1794,chin=1477),
'F':dict(source='female',height=1684,hip=(93,-10,828),knee=(76,-24,453),ankle=(69,0,73),waist=959,thorax=(117,84,1102),shoulder=(162,1,1218),elbow=(255,13,1019),wrist=(328,-15,865),palm=(340,-12,785),head=(0,-21,1457),eye=(47.3,-80.4,1463),pelvis=(144,85,881),neck=1288,source_h=1613,chin=1340)}
def blend(x,lo,hi):
 t=np.clip((x-lo)/(hi-lo),0,1);return t*t*(3-2*t)
def gauss(x,mid,r):
 return np.exp(-((x-mid)/r)**2)
def fit(v):
 # Map each cage into its own axial intervals. Preserve the head as a stylized solid.
 x,y,z=v.T; a=abs(x);f=sex=='F'
 b=blend(z,p['neck']-30,p['chin']+30)
 u=blend(z,0,p['neck'])*0+np.clip((z+3.76)/(p['neck']+3.76),0,1)
 h=(p['height']-p['source_h']*.87-p['neck']*.13)
 Z=z+3.76+u*(h-3.76)-.13*np.maximum(z-p['neck'],0)
 # continuous shoulder girdle, costal taper, waist, pelvis
 t=p['thorax'][2]; hip=p['hip'][2]
 trunk=(1-blend(a,145,245))*blend(z,hip-125,hip+40)*(1-b)
 breadth=1+trunk*((.084 if f else .047)*gauss(z,t,125)+(.096 if f else .04)*gauss(z,p['waist'],74)+(-.025 if f else .057)*gauss(z,hip,77))
 X=x*(breadth-b*(.165 if f else .135))
 Y=y*(1-b*.155+trunk*((.044 if f else .07)*gauss(z,t,155)+.055*gauss(z,hip,90)))
 X+=np.sign(x)*blend(a,3,62)*gauss(z,hip-228,160)*(4 if f else 2)
 Y+=trunk*(6*gauss(z,p['waist'],110)-6*gauss(z,t+58,95))
 return np.column_stack([X,Y,Z])*.001
def point(q):return V(fit(np.asarray([q],float))[0])
def make_rig():
 data=bpy.data.armatures.new('Drive.'+sex)
 arm=obj('Drive.'+sex,data);arm.show_in_front=True
 bpy.context.view_layer.objects.active=arm;arm.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
 def bone(name,q,r,parent=''):
  b=data.edit_bones.new(name);b.head=point(q);b.tail=point(r)
  if parent:b.parent=data.edit_bones[parent]
  joints[name]=tuple(q);tips[name]=tuple(r)
 hip=p['hip'][2]; neck=p['neck']; t=p['thorax'][2];e=p['eye'][2]
 bone('Root',(0,0,hip),(0,0,p['waist']))
 bone('Spine',(0,0,p['waist']),(0,12,t),'Root')
 bone('Ribs',(0,12,t),(0,0,neck),'Spine')
 bone('Neck',(0,0,neck),(0,0,p['chin']+40),'Ribs')
 bone('Head',(0,0,p['chin']+40),(0,0,p['source_h']-20),'Neck')
 for side,d in [('L',1),('R',-1)]:
  def at(k):
   x,y,z=p[k];return (d*x,y,z)
  for n,a,b,par in [('Thigh','hip','knee','Root'),('Shin','knee','ankle','Thigh'),('Arm','shoulder','elbow','Clavicle'),('Fore','elbow','wrist','Arm'),('Hand','wrist','palm','Fore')]:
   if n=='Arm':bone('Clavicle'+side,(d*28,-41,p['shoulder'][2]-10),at('shoulder'),'Ribs')
   bone(n+side,at(a),at(b),par if par=='Root' else par+side)
  bone('Foot'+side,at('ankle'),(d*p['ankle'][0],-153,26),'Shin'+side)
  f=sex=='F'
  for i in range(5):
   x,y,z=at('palm')
   if i==0:
    q=(x-d*(17 if f else 23),-49,z+57);mid=(x-d*27,-68,z+32);end=(x-d*(32 if f else 61),-82,z+(1 if f else 8))
   else:
    y=([-44,-21,1,22] if f else [-52,-25,3,32])[i-1]
    q=(x,y,z);mid=(x-d*2,y,z-(32 if f else 44));end=(x-d*(10 if f else 22),y,z-(75 if f else 103)+(i==4)*26)
   bone('Digit'+str(i)+side,q,mid,'Hand'+side)
   bone('Tip'+str(i)+side,mid,end,'Digit'+str(i)+side)
 bpy.ops.object.mode_set(mode='OBJECT');arm.select_set(False);return arm

def weights(v):
 x,y,z=v.T;a=abs(x);t=p['thorax'][2];s=p['shoulder'][2];w=p['wrist'][2];el=p['elbow'][2];hip=p['hip'][2]
 if sex=='F':
  lo=np.interp(z,[w,el,1100,1130,s],[180,122,99,100,109]);hi=np.interp(z,[w,el,1100,1130,s],[266,193,151,140,184])
 else:
  lo=np.interp(z,[w,el,1220,1260,s],[182,155,165,156,135]);hi=np.interp(z,[w,el,1220,1260,s],[261,254,204,201,215])
 arm=blend(a,lo,hi)*(1-blend(z,s+24,s+106))
 leg=(1-arm)*(1-blend(z,hip-87,hip+78))
 trunk=1-arm-leg
 def chain(amount,names,ranges):
  for n,(value,lo,hi) in zip(names,ranges):
   rem=amount*blend(value,lo,hi);yield n,amount-rem;amount=rem
  yield names[-1],amount
 out=dict(chain(trunk,['Root','Spine','Ribs','Neck','Head'],[(z,p['waist']-85,p['waist']+98),(z,t-80,t+75),(z,p['neck']-60,p['neck']+37),(z,p['chin']-45,p['chin']+48)]))
 for side,d in [('L',1),('R',-1)]:
  mask=(x*d>=0) if d==1 else (x*d>0)
  for n,g in chain(leg*mask,['Foot','Shin','Thigh'],[(z,p['ankle'][2]-33,p['ankle'][2]+32),(z,p['knee'][2]-64,p['knee'][2]+60)]):out[n+side]=g
  for n,g in chain(arm*mask,['Hand','Fore','Arm','Clavicle'],[(z,w-23,w+24),(z,el-51,el+50),(z,s-35,s+53)]):out[n+side]=g
  finger=out['Hand'+side].copy()
  centers=[joints['Digit'+str(i)+side][1] for i in range(1,5)]
  digit=np.argmin(abs(y[:,None]-np.array(centers)),axis=1)+1
  digit[(y<-64)&(z>p['palm'][2]-6)&(a<p['palm'][0]-9)]=0
  for i in range(5):
   n=str(i)+side;h=joints['Digit'+n][2];b=joints['Tip'+n][2]
   amount=finger*(digit==i)*(1-blend(z,h-18,h+14))
   out['Hand'+side]-=amount
   out['Digit'+n]=amount*blend(z,b-12,b+12);out['Tip'+n]=amount-out['Digit'+n]
 return out

def skin(o,groups):
 for n,w in groups.items():
  g=o.vertex_groups.new(name=n)
  for i in np.flatnonzero(w>1e-6):g.add([int(i)],float(w[i]),'REPLACE')
 o.modifiers.new('Motion','ARMATURE').object=arm
def morphology(o,v):
 x,y,z=v.T;a=abs(x);side=np.sign(x);f=sex=='F'; h=p['hip'][2];s=p['shoulder'][2];t=p['thorax'][2];e=p['eye'][2];w=p['waist']
 basis=fit(v);off=np.zeros_like(x)
 o.shape_key_add(name='Basis')
 def key(name,dx=off,dy=off,dz=off):
  k=o.shape_key_add(name=name,from_mix=False)
  k.data.foreach_set('co',np.array(basis+.001*np.column_stack([dx,dy,dz]),np.float32).ravel())
  k.slider_min=-1
 front=blend(-y,5,85);back=blend(y,0,72);torso=1-blend(a,149,204);fx=gauss(z,t-6,76)*front*torso
 arm=blend(a,182,261)*gauss(z,(p['elbow'][2]+s)*.5,117)
 armx=np.interp(z,[p['elbow'][2],s],[p['elbow'][0],p['shoulder'][0]])
 key('Biceps',side*(a-armx)*arm*.36,(y-20)*arm*.36)
 key('Deltoid',side*gauss(a,p['shoulder'][0]+35,47)*gauss(z,s-32,92)*21,y*gauss(z,s-36,85)*blend(a,122,184)*.22)
 key('Pectoral',side*fx*6,-fx*24*blend(a,0,45))
 key('Lat',side*back*torso*gauss(z,t-36,155)*13,back*torso*gauss(z,t-12,130)*16)
 key('Abdominal',off,-front*gauss(z,w+36,104)*gauss(a,0,81)*13)
 key('Glute',off,back*torso*gauss(z,h-22,92)*23)
 q=gauss(z,h-223,147)*torso
 key('Quadriceps',side*(a-74)*q*.18,(y-8)*q*.25)
 key('NeckWidth',x*gauss(z,p['neck'],64)*gauss(a,0,92)*.2)
 key('RibDepth',off,y*gauss(z,t,103)*torso*.16)
 key('Chest',side*fx*gauss(a,85,47)*9,-fx*gauss(a,69,49)*34,-fx*gauss(a,69,51)*9)
 key('ChestHeight',off,off,fx*gauss(a,76,70)*20)
 belly=gauss(z,w-11,115)*torso
 key('Fat',side*(belly*blend(a,0,85)*22+q*blend(a,58,122)*14+arm*(a-armx)*.2),belly*y*.32+q*y*.15+arm*(y-17)*.17)
 key('Distribution',side*(belly*blend(a,0,80)*13-q*blend(a,62,125)*11),-front*belly*25-q*y*.13)
 key('Cheek',side*gauss(z,e-45,35)*gauss(a,74,30)*front*13)
 key('Jaw',side*gauss(z,e-91,46)*gauss(a,55,32)*front*13)
 key('Ear',side*blend(a,94,130)*gauss(z,e-18,58)*19)
 key('Nose',off,-gauss(a,0,19)*gauss(z,e-39,26)*front*15)
 key('Lip',x*.25*gauss(a,0,36)*gauss(z,e-84,23)*front)
 key('Brow',off,off,gauss(z,e+33,12)*gauss(a,45,29)*front*9)
 key('Age',off,-gauss(z,e-63,39)*front*6,-gauss(z,e-55,61)*front*9)
 eye=gauss(a,p['eye'][0],27)*gauss(z,e-2,23)*front
 key('Lid',off,off,(z-e)*eye*.45)
 key('Blink',off,-eye*2,(e-3-z)*np.minimum(1,eye*2.6))
 key('Open',off,gauss(z,e-113,35)*front*3,-blend(e-z,83 if f else 88,87 if f else 92)*gauss(z,e-105,61)*gauss(a,0,40)*front*17)
def anatomy():
 # Sculpted section primitives with tapered ends. Joint names also bind the display layers.
 t=p['thorax'][2];h=p['hip'][2];s=p['shoulder'][2];f=sex=='F';e=p['eye'][2]
 for layer in range(1,4):
  verts=[];indices=[];owners=[];labels=[]
  def tube(name,a,b,r,width=None,segments=10,taper=.25):
   offset=len(verts);a=V(a);b=V(b);axis=(b-a).normalized()
   u=axis.cross(V((0,1,0)) if abs(axis.y)<.96 else V((1,0,0))).normalized();v=axis.cross(u)
   for j in range(7):
    ang=pi*j/6;mid=a.lerp(b,(1-cos(ang))*.5)
    for i in range(segments):
     th=2*pi*i/segments
     verts.append(mid+(r*cos(th)*u+(width or r)*sin(th)*v)*(taper+(1-taper)*sin(ang)))
     owners.append(name)
     if j:
      k=offset+segments*(j-1)+i;l=offset+segments*(j-1)+(i+1)%segments
      indices.append((k,l,l+segments,k+segments))
   indices.extend([tuple(range(offset+segments-1,offset-1,-1)),tuple(range(offset+6*segments,offset+7*segments))])
  if layer==1:
   tube('Head',(0,-12,e-73),(0,-13,e+140),86 if f else 89,96 if f else 107,24,.17)
   tube('Head',(0,-92,e-117),(0,-85,e-38),56 if f else 66,36,16,.54)
   tube('Head',(0,-123,e-50),(0,-111,e+10),10,12)
   for d in (-1,1):
    for k in range(12):
     def eye_socket(k):
      angle=k*pi/6
      return d*(41+32*cos(angle)),-108+9*cos(angle),e+25*sin(angle)
     tube('Head',eye_socket(k),eye_socket(k+1),6,7,7,.94)
    tube('Head',(d*63,-50,e-40),(d*33,-117,e-109),10,11)
    tube('Head',(d*50,-108,e-32),(d*81,-36,e-30),9,11)
    tube('Head',(d*47,-55,e-22),(d*41,-119,e-54),20,11)
   tube('Neck',(0,4,s-28),(0,-2,e-61),19)
   for k in range(24):
    neck_z=p['neck'];t0=h+(neck_z-h)*k/24
    t1=h+(neck_z-h)*(k+1)/24
    r=20-k*.37
    y=44-22*sin(k*pi/10)+7*sin(k*pi/4)
    owner='Root' if k<4 else 'Spine' if k<12 else 'Ribs' if k<20 else 'Neck'
    tube(owner,(0,y,t0),(0,y,t1-2),r,r*.84,10,.86)
    tube(owner,(0,y,t0+6),(0,y+28,t0-1),7,7,7)
    tube(owner,(-r*1.63,y+6,t0+6),(r*1.63,y+6,t0+6),7,7,8,.71)
   tube('Root',(0,28,h-48),(0,49,h+96),31,19)
   tube('Ribs',(0,-81,t-72),(0,-67,s-21),19,9)
   for j in range(11):
    k=j/10;z=t-103+195*k
    r=p['thorax'][0]*(.55+.30*sin(pi*(k+.13)));b=p['thorax'][1]*.82
    for i in range(18):
     def arc(i):
      th=2*pi*i/18
      return (r*sin(th),b*cos(th),z+21*cos(th))
     tube('Ribs',arc(i),arc(i+1),4.5,6,6,.97)
  for D,d in [('L',1),('R',-1)]:
   j=lambda n:joints[n+D]
   end=lambda n:tips[n+D]
   def path(bone,a,b,r,y=None):tube(bone+D,a,b,r,y)
   if layer==1:
    pelvic=p['pelvis'][0]
    tube('Root',(d*68,16,h-12),(d*(pelvic-36),20,h+118),29,57,16,.49)
    tube('Root',(d*19,43,h+34),(d*(pelvic-31),31,h+109),29,33)
    tube('Root',(d*21,-64,h-57),(d*67,24,h-64),14,14)
    tube('Root',(d*67,24,h-64),j('Thigh'),18,23)
    tube('Ribs',(d*59,54,s-138),(d*121,61,s-19),42,10,12,.22)
    tube('Ribs',(d*82,68,s-52),(d*(p['shoulder'][0]-16),12,s+8),12,11)
    for bn,r in [('Arm',24),('Fore',17),('Thigh',24),('Shin',23),('Foot',15)]:
     a=V(j(bn))
     tube(bn+D,a-V((0,0,r)),a+V((0,0,r)),r,r,12,.04)
    path('Fore',V(j('Fore'))+V((0,-16,0)),V(j('Hand'))+V((0,-18,0)),8)
    path('Shin',V(j('Shin'))+V((d*20,9,0)),V(j('Foot'))+V((d*23,0,0)),7)
    path('Shin',V(j('Shin'))+V((0,-41,-23)),V(j('Shin'))+V((0,-42,19)),15,10)
    for i in range(5):
     a=V(j('Foot'));a.x+=(i-2)*17;a.y-=35
     path('Foot',a,a+V(((i-2)*4,-105+abs(i-1)*6,-39)),5)
     path('Hand',j('Hand'),j('Digit'+str(i)),5)
    tube('Root',(d*21,-64,h-57),j('Thigh'),18,17)
    for n,r in zip(['Clavicle','Arm','Fore','Hand','Thigh','Shin','Foot'],[9,15,8,9,18,14,15]):
     tube(n+D,j(n),end(n),r,taper=.85)
    for i in range(5):
     for n in ['Digit','Tip']:
      name=n+str(i);path(name,j(name),end(name),5)
   if layer==2:
    path('Arm',(d*141,0,s+14),(d*(p['shoulder'][0]+54),9,s-142),39,44)
    for a in [-15,34]:
     path('Arm',(d*p['shoulder'][0],a,s-34),(j('Fore')[0],a,j('Fore')[2]-5),31)
    path('Fore',j('Fore'),j('Hand'),36,32)
    tube('Ribs',(d*7,-p['thorax'][1]*.78,t+10),(d*p['shoulder'][0],-20,s-62),42,21)
    tube('Spine',(d*33,42,h+25),(d*134,52,t+45),52,21)
    tube('Spine',(d*30,-59,h+20),(d*31,-85,t-39),31,13)
    tube('Root',(d*68,40,h+112),(d*97,39,h-119),66,42)
    for y in [-34,25]:
     path('Thigh',(d*84,y,h+8),(d*78,y,j('Shin')[2]-6),53,36)
    path('Shin',j('Shin'),(d*p['ankle'][0],22,p['ankle'][2]+52),43,38)
    path('Shin',(d*90,35,j('Shin')[2]-180),j('Foot'),11)
   if layer==3:
    tube('Root',(d*110,-14,h-88),(d*90,-17,h+127),42 if f else 34,58)
    tube('Root',(d*71,61,h-128),(d*64,63,h+71),64,31)
    tube('Spine',(d*38,-58,h+23),(d*40,-71,t-60),54,24)
    tube('Ribs',(d*69,-p['thorax'][1]*.85,t-84),(d*68,-p['thorax'][1]*.84,t+48),51,35 if f else 20)
    path('Thigh',(d*121,-2,h-40),(d*118,-4,h-290),30,51)
  if layer==2:
   for D,d in [('L',1),('R',-1)]:
    fore=V(joints['Fore'+D]);wrist=V(joints['Hand'+D])
    thigh=V(joints['Thigh'+D]);knee=V(joints['Shin'+D]);foot=V(joints['Foot'+D])
    tube('Neck',(d*46,-14,e-78),(d*17,-49,s-7),12,10)
    tube('Ribs',(d*19,41,s+52),(d*159,26,s-42),19,16)
    tube('Ribs',(d*42,67,t-128),(d*129,47,s-74),25,21)
    for k in range(3):
     tube('Ribs',(d*12,-82,t-32+31*k),(d*158,-32,s-65),14,9)
     tube('Spine',(d*37,-69,h+113+k*49),(d*39,-74,h+157+k*49),28,12)
    tube('Root',(d*98,42,h+83),thigh+V((d*32,20,-32)),32,23)
    tube('Thigh'+D,(d*48,-31,h+14),knee+V((-d*6,-18,14)),19,17)
    for step in [-1,1]:
     tube('Thigh'+D,thigh+V((step*34,-18,-71)),knee+V((step*24,-19,8)),24,33)
     tube('Shin'+D,knee+V((step*15,27,-17)),foot+V((0,25,51)),23,24)
     tube('Fore'+D,fore+V((step*13,0,-7)),wrist+V((step*9,9,20)),15,21)
    for k in range(1,5):
     tube('Hand'+D,wrist+V((-d*9,(k-2.5)*8,6)),joints['Digit'+str(k)+D],4,5)
    tube('Foot'+D,foot,(d*p['ankle'][0],-88,21),23,18)
  mesh=bpy.data.meshes.new('Section');mesh.from_pydata(fit(np.asarray(verts,float)),[],indices)
  o=obj(['','Structure','Muscle','Support'][layer]+sex,mesh);mesh.materials.append(mats[layer])
  for k in set(owners):
   o.vertex_groups.new(name=k).add([i for i,n in enumerate(owners) if n==k],1,'REPLACE')
  o.modifiers.new('Drive','ARMATURE').object=arm
  o.hide_set(True);o.hide_render=True
  print('layer',o.name,len(verts))
for sex,p in plans.items():
 collection=bpy.data.collections.new('Adult '+sex);bpy.context.scene.collection.children.link(collection)
 joints={};tips={};arm=make_rig();anatomy()
 with bpy.data.libraries.load(str(bundle)) as (src,dst):
  dst.objects=['GEO-body_'+p['source']+'_stylized']
 data=dst.objects[0].data.copy()
 data.materials.clear();data.materials.append(mats[0])
 data.name='Dermis.'+sex
 o=obj('Skin'+sex,data);v=np.array([a.co[:] for a in data.vertices])*1000
 data.vertices.foreach_set('co',fit(v).astype('f').ravel())
 for face in data.polygons:face.material_index=0;face.use_smooth=True
 skin(o,weights(v));morphology(o,v)
 arm['eye']=point(p['eye'])[:];arm['crown']=point((0,0,p['source_h']))[:]
 arm['source']='Julien Kaspar, Blender Studio | Human Base Meshes 1.3.0 CC0 | Body '+p['source']+' Stylized, adapted'
 for child in collection.objects:
  child.location.x=.54 if sex=='F' else -.54
 print('cage',sex,len(v),arm['eye'][:],min(fit(v)[:,2]),max(fit(v)[:,2]))
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(base/'master'/'Adults.blend'),compress=True)
