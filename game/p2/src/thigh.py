"""Author the paired thigh volumes on a fresh P2.45 Adults.blend. Blender mm."""
from pathlib import Path
import bmesh,math
import bpy,numpy as np,json,sys
from mathutils.bvhtree import BVHTree
from mathutils import Vector
def points(o,key='Basis'):
 m=o.data
 return np.array([v.co[:] for v in (m.shape_keys.key_blocks[key].data if m.shape_keys else m.vertices)])*1000
def tris(o):
 m=o.data;m.calc_loop_triangles()
 return np.array([t.vertices[:] for t in m.loop_triangles])
def tree(p,t):
 return BVHTree.FromPolygons(p.tolist(),t.tolist(),all_triangles=True)
def frame(arm,d):
 def j(b):return np.array(arm.data.bones[b+('L' if d==1 else 'R')].head_local)*1000
 h=j('Thigh');v=j('Shin')-h
 axis=v/np.linalg.norm(v);u=np.cross((0,1,0),axis);u*=-d/np.linalg.norm(u)
 w=d*np.cross(axis,u)
 return h,v,u,w
def ray(tree,a,e):
 q,_,_,r=tree.ray_cast(a.tolist(),e.tolist(),180.)
 return r if q is not None else np.nan


def ease(x,a,b):
 t=np.clip((x-a)/(b-a),0.,1.)
 return t*t*(3.-2.*t)

def direction(phi,u,w):
 r=np.deg2rad(phi)
 return np.sin(r)*u+np.cos(r)*w

def raw(a):
 return (np.asarray(a)*.001).astype(np.float32).ravel()

def store_key(o,name,v):
 k=o.data.shape_keys.key_blocks.get(name) or o.shape_key_add(name=name,from_mix=False)
 k.slider_min=-2
 k.slider_max=2
 k.data.foreach_set("co",raw(v))

def dose(rig,t,phi):
 # Four different bellies. A common scalar changes neither tendon nor strength.
 p=(phi+180)%360-180
 rf=ease(t,.12,.37)*ease(t,.79,.53)
 vi=ease(t,.19,.41)*ease(t,.81,.59)
 vm=ease(t,.24,.57)*ease(t,.88,.71)
 vl=ease(t,.12,.37)*ease(t,.86,.60)
 return (1. if rig=='M' else .91)*np.array([6*rf,6.5*vi,10*vm,13*vl])

class Thigh:
 def __init__(self,s,side,arm,outer,inner):
  self.s=s
  self.side=side
  self.d=1 if side=='L' else -1
  self.h,self.v,self.u,self.w=frame(arm,self.d)
  self.outer=outer
  self.inner=inner
  self.drivers=[]
  self.cache={}
 def at(self,t,phi):
  key=(round(float(t),6),round(float(phi)%360,6))
  if key in self.cache:return self.cache[key]
  a=self.h+t*self.v
  vec=direction(phi,self.u,self.w)
  # Each side is fitted independently. Never cast through the other leg.
  surface=ray(self.outer,a,vec)
  limit=np.interp(t,[.06,.22,.42,.73,.9],[88,92,106,82,60])
  if np.isnan(surface):surface=limit
  if vec[0]*self.d<-.4:surface=min(surface,(abs(a[0])-2.)/abs(vec[0]))
  surface=min(limit,surface)
  inside=150-ray(self.inner,a+vec*150,-vec)
  if not np.isfinite(inside) or inside<0:inside=18.
  inside=max(inside,15.)+3.6
  # Space for the superficial compartment. These are model controls, not population means.
  fat=(17. if self.s=='M' else 19.)+2.*np.sin(np.deg2rad(phi+35))
  fat*=.78+.22*ease(t,.21,.36)*ease(t,.85,.67)
  # Keep a posterior reserve where the thigh depot loses the most depth.
  fat+=5.6*ease(np.cos(np.deg2rad(phi)),-.32,-.91)
  outside=max(inside+4.5,surface-fat)
  self.cache[key]=a,vec,inside,outside,surface
  return self.cache[key]
 def section(self,name,t,phi):
  a,v,b,m,surf=self.at(t,phi)
  rf,vi,vm,vl=dose(self.s,t,phi)
  split=.62 if self.s=='M' else .59
  r0,r1=b,m
  move0=move1=0.
  if name=='RF':
   r0=b+(m-b)*split+1.
   move0=vi
   move1=vi+rf
  elif name=='VI':
   r1=b+(m-b)*split-1.
   move1=vi
  elif name=='VL':move1=vl
  elif name=='VM':move1=vm
  # Preserve a non-zero deep layer even at the low end of the control.
  if name in ('VL','VM','RF','VI'):
   roll=ease(phase:=(phi+180.)%360.-180.,-82.,-54.)*ease(phase,118.,80.)
   belt=ease(t,.155,.31)*ease(t,.89,.705)
   if name in ('VL','VM'):
    move1=min(move1*roll*belt,.62*(r1-r0))
   else:
    move0*=belt
    move1*=belt
  return a,v,r0,r1,move0,move1
 def band(self,layer,name,stations,lo,hi,n,end):
  # Station rings run along the outer contour, then return on the deep surface.
  sections=[]
  for k,t in enumerate(stations):
   f=k/(len(stations)-1)
   start=layer.tail()
   if name=='RF' and k==len(stations)-1:
    # Join the existing superior margin of the quadriceps tendon.
    ids=np.arange(end,end+10)
    p=layer.base[ids]
    prev=layer.added[-10:]
    ordering=min([np.roll(order,i) for order in (np.arange(10),np.arange(9,-1,-1)) for i in range(10)],
      key=lambda o:np.linalg.norm(p[o]-prev))
    for j in ids[ordering]:layer.add(layer.base[j],self.side,np.zeros(3),old=j)
   else:
    mid=(lo+hi)*.5
    if name=='VM':mid+=12*(f-.5)
    if name=='VL':mid-=9*(f-.5)
    if name=='RF' or name=='VI':mid+=5*(1-f)
    span=(hi-lo)*.5
    taper=.21+.79*ease(f,0,.21)*ease(f,1.,.76)
    if name=='RF':taper*=1.-.54*ease(f,.72,1.)
    span*=.48+.52*taper
    # Shared seam angles turn very little around the shaft.
    mid=np.clip(mid,lo+span,hi-span)
    for outside in (True,False):
     for j in (range(n) if outside else reversed(range(n))):
      q=2*j/(n-1)-1
      ang=mid+q*span
      a,v,b,m,db,dm=self.section(name,t,ang)
      g=(.5 if outside else -.5)*taper*(1.-.19*abs(q)**4)+.5
      radius=(1.-g)*b+g*m
      shift=(1.-g)*db+g*dm
      point=a+v*radius
      layer.add(point,self.side,v*shift)
      if outside and name in ('RF','VM','VL'):
       self.drivers.append((t,ang,layer.tail()-1))
   sections.append(np.arange(start,layer.tail()))
  layer.join(sections)
  layer.paths.append([name,self.side,int(sections[0][0]),layer.tail()])
 def muscles(self,layer,belly):
  # Anterior angles are measured toward the lateral surface.
  self.band(layer,'RF',np.linspace(.098,.78,16),-24.,24.,5,belly+60)
  self.band(layer,'VI',np.linspace(.155,.765,15),-24.,24.,7,None)
  self.band(layer,'VL',np.linspace(.145,.87,17),26.,117.,10,None)
  self.band(layer,'VM',np.linspace(.215,.882,17),-79.,-26.,7,None)
  self.band(layer,'Add',np.linspace(.20 if self.s=='M' else .241,.818,16),-143.,-81.,8,None)
  self.band(layer,'MedHam',np.linspace(.173 if self.s=='M' else .233,.835,16),-190.,-145.,6,None)
  self.band(layer,'LatHam',np.linspace(.156,.83,16),119.,168.,6,None)
 def bind(self,o):
  # Transfer measured superficial fibre travel to this skin only.
  self.nodes=np.array(self.drivers)
  ref=points(o)
  change=points(o,'Quadriceps')-ref
  ids=self.nodes[:,2].astype(int)
  self.travel=np.linalg.norm(change[ids],axis=1)
 def field(self,p):
  q=p-self.h
  t=(q@self.v)/(self.v@self.v)
  u=q@self.u
  w=q@self.w
  a=np.rad2deg(np.arctan2(u,w))
  normal=u[:,None]*self.u+w[:,None]*self.w
  r=np.linalg.norm(normal,axis=1)
  out=np.zeros_like(p)
  sel=np.flatnonzero((p[:,0]*self.d>3.)&(t>.165)&(t<.873)&(a>-103.)&(a<136.)&(r<126.))
  t0,angle,_=self.nodes.T
  for ids in np.array_split(sel,1+len(sel)//350):
   if not len(ids):continue
   f=t[ids]
   an=a[ids]
   weight=np.exp(-((f[:,None]-t0)/.059)**2-((an[:,None]-angle)/13.)**2)
   amount=(weight@self.travel)/np.maximum(1.e-9,weight.sum(1))
   amount*=ease(f,.165,.27)*ease(f,.873,.747)*ease(an,-82,-68)*ease(an,119,108)
   amount*=ease(abs(p[ids,0]),4.,41.)*ease(r[ids],126.,103.)
   out[ids]=normal[ids]*(amount/np.maximum(r[ids],.1))[:,None]
  return out
 def cover(self,layer,skin):
  # Closed volume, with distinct inner and outer faces and both rims.
  start=layer.tail()
  count=48
  sections=[]
  offsets=[]
  for t in np.linspace(.277,.778,14):
   row=[]
   for j in range(count):
    a,v,b,m,s=self.at(t,360*j/count)
    row.append((a,v,m,s))
   sections.append(row)
  depot=points(skin,'DepotThigh')-points(skin)
  original=points(skin)
  shell=[]
  for outer in (False,True):
   for row in sections:
    ids=[]
    for a,v,m,s in row:
     # Protect against the coarser lateral chord in the distant silhouette.
     margin=2.35*ease(v[0]*self.d,.15,.46)*ease(v@self.w,.06,.46)*ease((a-self.h)@self.v/(self.v@self.v),.55,.43)
     r=s-5.8-margin if outer else m+3.15
     p=a+r*v
     ids.append(layer.tail())
     target=a+s*v
     closest=np.argpartition(np.linalg.norm(original-target,axis=1),3)[:3]
     inv=1./np.maximum(.01,np.linalg.norm(original[closest]-target,axis=1))
     move=(depot[closest]*inv[:,None]).sum(0)/inv.sum() if outer else np.zeros(3)
     if outer:
      # Leave at least 2 mm at depot coefficient -0.8 before skeletal edits.
      move*=np.clip((r-m-3.15-2.)/(.8*.93*max(np.linalg.norm(move),.01)),0.,1.)
     layer.add(p,self.side,np.zeros(3),fat=move)
    shell.append(ids)
  ids=np.array(shell).reshape(2,-1,count)
  layer.join(list(ids[0])+list(ids[1,::-1]),loop=True)
  layer.paths.append(['Subcutis',self.side,start,layer.tail()])

class Builder:
 def __init__(self,rig,key,legs):
  self.rig=rig;self.key=key
  self.old=o=bpy.data.objects[key+rig.name[-1]]
  self.base=points(o)
  self.legs=legs
  mask=np.ones(len(self.base),bool)
  if key=='Muscle':
   for i,v in enumerate(o.data.vertices):
    if i>=3780:break
    if o.vertex_groups[v.groups[0].group].name.startswith('Thigh'):mask[i]=False
   assert (~mask).sum()==700
  else:
   diff=points(o,'DepotThigh')-self.base
   mask=np.linalg.norm(diff,axis=1)<.001
   assert not mask[o['FasciaStart']-1] and mask[o['FasciaStart']:].all()
  self.ids=np.flatnonzero(mask)
  self.ix=np.full(len(self.base),-1)
  self.ix[self.ids]=np.arange(len(self.ids))
  self.faces=[]
  for poly in o.data.polygons:
   ix=self.ix[list(poly.vertices)]
   if ix.min()>=0:self.faces.append(tuple(ix))
   else:assert ix.max()<0
  self.offset=len(self.faces)
  self.paths=[];self.added=[];self.sides=[];self.delta=[];self.fat=[];self.saved=[]
 def tail(self):return len(self.ids)+len(self.added)
 def add(self,pos,side,shift,old=None,fat=None):
  if old is not None:self.saved.append((self.tail(),old))
  self.added.append(pos);self.sides.append(side);self.delta.append(shift)
  self.fat.append(fat if fat is not None else np.zeros(3))
 def join(self,rows,loop=False):
  if not loop:
   # A fan across a curved section can fold through the belly. Cap each
   # angular interval separately, sharing its edges with the longitudinal strips.
   for ring in (rows[0],rows[-1]):
    for k in range(len(ring)//2-1):
     self.faces.append([ring[k],ring[k+1],ring[-2-k],ring[-1-k]])
  for a,b in zip(rows,rows[1:]+([rows[0]] if loop else [])):
   for j in range(len(a)):self.faces.append([a[j-1],a[j],b[j],b[j-1]])
 def finish(self):
  old=self.old
  added=np.array(self.added)
  full=np.vstack((self.base[self.ids],added))
  mesh=bpy.data.meshes.new(old.name+' thigh')
  mesh.from_pydata((full*.001).tolist(),[],self.faces)
  bm=bmesh.new();bm.from_mesh(mesh)
  bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces)[self.offset:])
  bm.to_mesh(mesh);bm.free();mesh.update()
  for p in mesh.polygons:p.use_smooth=True
  name=old.name
  old.name='Earlier.'+name
  o=bpy.data.objects.new(name,mesh)
  old.users_collection[0].objects.link(o)
  o.matrix_world=old.matrix_world
  for mat in old.data.materials:mesh.materials.append(mat)
  groups=[o.vertex_groups.new(name=g.name) for g in old.vertex_groups]
  for j,i in enumerate(self.ids):
   for g in old.data.vertices[int(i)].groups:groups[g.group].add([j],g.weight,'REPLACE')
  for side in 'LR':
   ids=[int(len(self.ids)+j) for j,s in enumerate(self.sides) if s==side]
   g=o.vertex_groups.get('Thigh'+side) or o.vertex_groups.new(name='Thigh'+side)
   g.add(ids,1.,'REPLACE')
  o.modifiers.new('Drive','ARMATURE').object=self.rig
  o.hide_set(True);o.hide_render=True
  if self.key=='Support':
   ids=[old.data.attributes['SkinVertex'].data[i].value for i in self.ids]
   mesh.attributes.new('SkinVertex','INT','POINT').data.foreach_set('value',np.r_[ids,np.full(len(added),-1)].astype('i'))
   o['FasciaStart']=int(self.ix[old['FasciaStart']])
  for n,k in [('arm_paths','SectionPaths'),('foot_paths','PlantarPaths'),('knee','KneePaths')]:
   paths=json.loads(self.rig[n])
   if self.key not in paths:continue
   for row in paths[self.key]:
    assert row[-2]>=len(self.base)-len(self.ids)
    row[-2:]=[int(self.ix[row[-2]]),int(self.ix[row[-1]-1]+1)]
   if n=='knee':
    paths['bellies']={s:hi-70 for part,s,lo,hi in self.paths if part=='RF'}
   o[k]=json.dumps(paths[self.key])
   self.rig[n]=json.dumps(paths,separators=(',',':'))
  o['ThighPaths']=json.dumps(self.paths)
  # Compartment labels make the volume groups selectable without changing weights.
  attr=mesh.attributes.new('Compartment','INT','POINT')
  labels=np.zeros(len(full),dtype='i')
  for i,(_,_,lo,hi) in enumerate(self.paths,1):labels[lo:hi]=i
  attr.data.foreach_set('value',labels)
  from segments import Blueprint
  fields=Blueprint(self.rig.name[-1]).fields(added)
  changes={}
  for k in list(old.data.shape_keys.key_blocks)[1:]:
   before=points(old,k.name)
   changes[k.name]=np.vstack((before[self.ids],added+fields.get(k.name,0.)))
   for to,src in self.saved:changes[k.name][to]=before[src]
  if self.key=='Muscle':shift=np.array(self.delta)
  else:
   shift=sum(leg.field(added) for leg in self.legs)
   changes['DepotThigh'][len(self.ids):]=added+np.array(self.fat)*.93
  if 'Quadriceps' not in changes:changes['Quadriceps']=full.copy()
  changes['Quadriceps'][len(self.ids):]=added+shift
  o.shape_key_add(name='Basis',from_mix=False)
  for key,data in changes.items():store_key(o,key,data)
  print(o.name,len(full),'verts',len(mesh.polygons),'faces')
  bpy.data.objects.remove(old,do_unlink=True)
  return o

def build(s):
 arm=bpy.data.objects['Drive.'+s]
 assert 'thigh' not in arm,'use prior adult master'
 skin=bpy.data.objects['Skin'+s]
 bone=bpy.data.objects['Structure'+s]
 knee=json.loads(arm['knee'])
 outer=tree(points(skin),tris(skin))
 legs=[]
 for side in 'LR':
  _,_,lo,hi=next(k for k in knee['Structure'] if k[:2]==['Femur',side])
  t=tris(bone)
  inner=tree(points(bone),t[(t[:,0]>=lo)&(t[:,0]<hi)])
  legs.append(Thigh(s,side,arm,outer,inner))
 fibres=Builder(arm,'Muscle',legs)
 for leg in legs:leg.muscles(fibres,knee['bellies'][leg.side])
 muscle=fibres.finish()
 for leg in legs:leg.bind(muscle)
 cover=Builder(arm,'Support',legs)
 for leg in legs:leg.cover(cover,skin)
 cover.finish()
 basis=points(skin)
 delta=sum(leg.field(basis) for leg in legs)
 store_key(skin,'Quadriceps',basis+delta)
 print(s,'action mm',np.linalg.norm(delta,axis=1).max(),'count',np.count_nonzero(np.linalg.norm(delta,axis=1)>.001))
 arm['thigh']=json.dumps(dict(Muscle=fibres.paths,Support=cover.paths),separators=(',',':'))
 for leg in legs:
  muscle['ThighDrivers'+leg.side]=json.dumps(leg.drivers,separators=(',',':'))

def transfer(s,p):
 arm=bpy.data.objects['Drive.'+s]
 o=bpy.data.objects['Muscle'+s]
 total=np.zeros_like(p)
 for side in 'LR':
  leg=Thigh(s,side,arm,None,None)
  leg.drivers=json.loads(o['ThighDrivers'+side])
  leg.bind(o)
  total+=leg.field(p)
 return total

if __name__=='__main__':
 dest=Path(sys.argv[-1]).resolve()
 assert dest.stem=='Adults' and not dest.exists()
 sys.path.insert(0,str(Path(__file__).parent))
 for s in 'MF':build(s)
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
