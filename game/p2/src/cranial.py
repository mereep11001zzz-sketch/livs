"""Adult cranial and upper cervical authoring, Blender millimetres."""
from pathlib import Path
import sys,json
import numpy as np
import bpy
sys.path.insert(0,str(Path(__file__).parent))
import axial_form
from thigh import points,store_key,tris,ease
from segments import Blueprint
import expressions

def oral(s):
 o=bpy.data.objects['Skin'+s]
 p,nb,ring,_=expressions.original(s)
 ids=expressions.flood(807,ring(776,239),nb)
 assert len(ids)==651
 v=points(o)
 x,y,z=v[ids].T
 # Limit the pharyngeal extension behind the tongue. Preserve vermilion
 # and dental margins. Compress only from the posterior end.
 d=np.maximum(0.,(y+53.)/53.)
 delta=np.column_stack((-.08*x*d,-d*(33 if s=='M' else 34),ease(y,-100,-19)*ease(z,1572 if s=='M' else 1464,1540 if s=='M' else 1415)*(18 if s=='M' else 30)))
 delta[:,2]+=ease(y,-109,-82)*ease(z,1467,1448)*(0 if s=='M' else 4)
 delta[:,2]-=ease(z,1602 if s=='M' else 1492,1636 if s=='M' else 1515)*ease(y,-117,-92)*10
 for k in o.data.shape_keys.key_blocks:
  pos=points(o,k.name)
  if k.name in ('SculptReach','SculptCarry'):
   # Frozen posed sculpts reference a separate attribute. Keep all
   # unaffected samples exactly equal in that frame.
   ref=o.data.attributes[k.name+'Reference'].data
   for i in ids:
    assert np.linalg.norm(np.array(ref[int(i)].vector)*1000-pos[i])<.001
  pos[ids]+=delta
  if k.name in ('SculptReach','SculptCarry'):
   for i in ids:ref[int(i)].vector=(pos[i]*.001).tolist()
  store_key(o,k.name,pos)
 v[ids]+=delta
 o.data.vertices.foreach_set('co',(v*.001).astype('f').ravel())
 o.data.update()
 # Suppress mandibular influence along the anterior neck. The former
 # hinge falloff also grabbed the throat, especially after decimation.
 oral=set(ids.tolist())
 jaw=o.vertex_groups['Mandible']
 neck=o.vertex_groups['Neck']
 for vertex in o.data.vertices:
  if vertex.index in oral:continue
  x,y,z=v[vertex.index]
  mask=ease(z,1495 if s=='M' else 1384,1568 if s=='M' else 1457)
  mask=1.-(1.-mask)*ease(y,-84,-54)
  for g in list(vertex.groups):
   if g.group==jaw.index and mask<1:
    w=g.weight
    jaw.add([vertex.index],float(w*mask),'REPLACE')
    neck.add([vertex.index],float(w*(1-mask)),'ADD')
 print('oral',s,len(ids),len(np.flatnonzero(d>0)),v[ids].min(0),v[ids].max(0))
 o['oral_cavity']=ids.tolist()

def head(s):
 m=s=='M'
 o=bpy.data.objects['Structure'+s]
 arm=bpy.data.objects['Drive.'+s]
 axial=json.loads(o['axial'])
 xyz=[];faces=[];owner=[];zones={}
 def ringmesh(name,rows,group='Head',base=True,closed=False):
  start=len(xyz)
  n=len(rows[0])
  for j,row in enumerate(rows):
   assert len(row)==n
   xyz.extend(row)
   owner.extend([group]*n)
   if j:
    a=start+n*(j-1)
    for i in range(n):
     k=a+i;l=a+(i+1)%n
     faces.append([k,l,l+n,k+n])
  if closed:
   for i in range(n):
    k=start+i;l=start+(i+1)%n
    faces.append([k+n*(len(rows)-1),l+n*(len(rows)-1),l,k])
  else:
   if base:faces.append(list(range(start,start+n))[::-1])
   faces.append(list(range(len(xyz)-n,len(xyz))))
  zones[name]=[start,len(xyz)]
 def circle(x,y,z,a,b,n=24):
  theta=np.arange(n)*np.pi*2/n
  return np.stack((x+a*np.cos(theta),y+b*np.sin(theta),np.full(n,z)),axis=1)
 def oval(name,rows,n=24,group='Head',base=True):
  ringmesh(name,[circle(*row,n) for row in rows],group,base)
 def sweep(name,path,r,h,group='Head',n=10,closed=False):
  q=np.asarray(path,dtype=float)
  w=np.array([0.,0.,1.])
  angles=np.arange(n)*np.pi*2/n
  rows=[]
  for j,c in enumerate(q):
   t=q[min(j+1,len(q)-1)]-q[max(j-1,0)]
   t/=np.linalg.norm(t)
   if abs(t@w)>.96:w=np.array([1.,0.,0.])
   w=w-(t@w)*t
   w/=np.linalg.norm(w)
   v=np.cross(t,w)
   width=np.broadcast_to(r,(len(q),))[j]
   depth=np.broadcast_to(h,(len(q),))[j]
   rows.append(c+np.cos(angles)[:,None]*w*width+np.sin(angles)[:,None]*v*depth)
  ringmesh(name,rows,group,closed=closed)
 # C1 centred on the axis of yaw. Its two lateral masses carry the
 # condyles. Preserve an open canal at the bottom of the neurocranium.
 zc=1610 if m else 1494
 sx=15.5 if m else 12.5
 cy=6 if m else 0
 vault=([(1618,6,10,11),(1621,6,21,20),(1630,11,37,37),(1648,16,46,47),(1684,18,67,53),(1708,-1,80,76),(1723,-13,82,92),(1750,-11,78,88),(1775,-6,61,74),(1792,-2,40,47),(1801,-1,17,19)] if m else
        [(1502,0,8,9),(1506,0,18,16),(1518,1,29,27),(1536,6,38,35),(1568,10,58,42),(1589,-4,74,65),(1600,-16,73,82),(1626,-16,69,79),(1644,-14,57,66),(1657,-7,38,46),(1667,-5,17,19)])
 oval('Vault',[(0,y,z,a,b) for z,y,a,b in vault],40,base=False)
 # Nasal bridge and maxillary arch. The oral chamber remains hollow.
 oval('Nasal',[(0,y,z,a,b) for z,y,a,b in ([(1637,-95,5,6),(1643,-108,8,9),(1655,-108,7,9),(1664,-103,5,7),(1681,-91,4,6),(1699,-82,6,5),(1718,-74,10,10)] if m else [(1517,-96,4,5),(1526,-106,7,8),(1535,-101,6,7),(1553,-92,4,6),(1572,-83,6,7),(1594,-71,11,11)])],16)
 for sign,side in [(1,'L'),(-1,'R')]:
  def path(seq):return [(sign*x,y,z) for x,y,z in seq]
  def row(name,seq,n=14,group='Head'):
   oval(name+side,[(sign*x,y,z,a,b) for x,y,z,a,b in seq],n,group)
  row('Condyle',[(sx,cy,zc+5.85,2,3),(sx,cy,zc+6.3,4,5),(sx,cy,zc+8,5.4,8),(sx,cy,zc+12,6,10),(sx,cy,zc+17,7,10)])
  row('Facet',[(sx,cy,zc-4,3.8,6),(sx,cy,zc,6.2,8),(sx,cy,zc+4.6,5.4,7),(sx,cy,zc+5,4,5)])
  # Temporal to zygomatic arch, plus the articular end of the mandible.
  jointX=61 if m else 54
  axis=np.array(arm['hinge'])*1000
  j=axis[2]
  y=axis[1]
  row('Temporal',[(jointX,y,j+6,6,7),(jointX-3,y,j+11,9,9),(jointX-9,y,j+19,12,15)])
  sweep('Arch'+side,path([(jointX,y,j+13),(jointX+3,-15,j+10),(jointX+4,-38,j+4),(jointX+3,-49,j-13),(56 if m else 54,-59,j-20),(49,-71,j-23)]),[4,4,4,3,4,3],[6,4,4,4,4,4])
  # Orbital rims curve around the protected eyelid and eyeball.
  center=np.array(arm['socket'])*1000
  # A folded annular shell follows the posterior globe. The front
  # opening stays visible and the rear aperture meets the cranium.
  rows=[]
  for r,depth in [(34.,0.),(34.,10.),(29.,21.),(20.,31.),(9.,37.),(8.,33.),(18.,28.),(26.,19.),(31.8,10.),(32.7,0.)]:
   ring=[]
   for a in np.linspace(0,np.pi*2,32,endpoint=False):
    x=center[0]+r*np.cos(a)
    y0=center[1]+depth+5+6*np.cos(a)*(1-depth/40)
    z=center[2]+r*np.sin(a)
    ring.append((sign*x,y0,z))
   rows.append(ring if sign>0 else ring[::-1])
  ringmesh('Orbit'+side,rows,closed=True)
  sweep('Maxilla'+side,path(([(0,-97,1636),(16,-94,1634),(29,-87,1631),(39,-77,1631),(47,-65,1631),(50,-47,1620)] if m else [(0,-92,1516),(15,-89,1514),(28,-83,1512),(38,-73,1512),(46,-62,1512),(49,-48,1508)])),[4,4,4,4,4,4],[4,4,4,4,4,4])
  # U-shaped mandibular body, ascending ramus, condylar process.
  jaw=([(0,-101,1552),(16,-98,1554),(28,-84,1562),(39,-65,1571),(46,-44,1581),(48,-26,1594),(50,-15,1615),(55,-7,1637),(jointX,9,j-3)] if m else
       [(0,-89,1449),(13,-85,1451),(26,-75,1456),(34,-64,1465),(40,-46,1482),(42,-33,1497),(45,-23,1513),(48,-8,1524),(jointX,6,j-3)])
  sweep('Mandible'+side,path(jaw),[6,5,5,5,5,6,6,5,4],[6,5,5,5,5,6,5,4,4],'Mandible',14)
  row('Hinge',[(jointX,y,j-6,4,4),(jointX,y,j-2,7,5),(jointX,y,j+3,6,4),(jointX,y,j+5,3,2)],14,'Mandible')
 # Keep all the legacy limb, pelvis and axial indices valid.
 return assemble(o,arm,s,axial,zc,sx,cy,np.array(xyz),owner,faces,zones)

def assemble(o,arm,s,axial,zc,sx,cy,xyz,owner,faces,zones):
 m=s=='M'
 original=o.data
 assert len(xyz)>1946
 offset=len(original.vertices)-1946
 def remap(i):return i if i<1946 else i+offset
 ids=np.array([remap(i) for i in range(len(xyz))])
 out=[tuple(remap(i) for i in f) for f in faces]
 out.extend([tuple(f.vertices) for f in original.polygons if min(f.vertices)>=1946])
 base=points(o)
 val=np.concatenate([base,xyz[1946:]])
 val[ids]=xyz
 names=[g.name for g in o.vertex_groups]
 groups={}
 for v in original.vertices[1946:]:
  for g in v.groups:groups.setdefault((names[g.group],g.weight),[]).append(v.index)
 for name,i in zip(owner,ids):groups.setdefault((name,1.),[]).append(int(i))
 # Re-space the upper column and align the atlas with the skull.
 def curve(z):
  chart=[(1430,28),(1480,14),(1530,6),(1560,7),(1590,6),(1610,6)] if m else [(1319,2),(1370,-2),(1410,-5),(1445,-6),(1470,-4),(1494,0)]
  return np.interp(z,*np.array(chart).T)
 lower=1430 if m else 1319
 old=1556 if m else 1415
 spacing=(zc-lower)/6.5
 def bind(lo,hi,name):
  for key in list(groups):
   if key[0]==name:continue
   groups[key]=[i for i in groups[key] if not lo<=i<hi]
  groups.setdefault((name,1.),[]).extend(range(lo,hi))
 for k in range(7,1,-1):
  a,b=axial['C'+str(k)]
  z=lower+spacing*(7.5-k)
  seg=val[a:b]
  mid=seg[:70].mean(0)
  seg[:,2]=z+(seg[:,2]-mid[2])*spacing/((old-lower)/7)*1.04
  seg[:,1]=curve(seg[:,2])+(seg[:,1]-mid[1])*(.83 if m else .65)
  if not m:seg[:,0]*=.83
  bind(a,b,'Neck')
 a,b=axial['C1']
 for n,i,idx in [(10,a,0),(7,a+70,1),(8,a+119,2)]:
  for j in range(7):
   angle=(idx+j/6)*np.pi*2/3
   v=val[i+j*n:i+j*n+n]
   center=np.array([sx*np.sin(angle),cy+(12 if m else 10)*np.cos(angle),zc])
   v[:]=center+v-v.mean(0)
 bind(a,b,'Head')
 a,b=axial['Dens']
 block=val[a:b].reshape(7,10,3)
 for j,ring in enumerate(block):
  z=zc-spacing*.69+(spacing*.69+2)*j/6
  ring[:]=[0,curve(z),z]+ring-ring.mean(0)
 bind(a,b,'Neck')
 # A separate upper cervical driver tracks part of the turn. The atlas
 # and both articular facets follow the skull, the dens follows C2.
 arm.hide_set(False)
 bpy.context.view_layer.objects.active=arm
 arm.select_set(True)
 bpy.ops.object.mode_set(mode='EDIT')
 driver=arm.data.edit_bones.new('Cervical')
 driver.parent=arm.data.edit_bones['Neck']
 driver.head=(0,0,(zc-spacing)*.001)
 driver.tail=(0,0,zc*.001)
 bpy.ops.object.mode_set(mode='OBJECT')
 offsets=json.loads(arm['segment_offsets'])
 for change in offsets.values():
  if 'Head' in change:change['Cervical']=change['Head']
 arm['segment_offsets']=json.dumps(offsets,separators=(',',':'))
 for name,w in [('C2',1.),('Dens',1.),('C3',.72),('C4',.42),('C5',.18)]:
  lo,hi=axial[name]
  bind(lo,hi,'Cervical')
  if w<1:
   groups[('Cervical',1.)]=[i for i in groups[('Cervical',1.)] if not lo<=i<hi]
   groups['Cervical',w]=list(range(lo,hi))
   groups['Neck',1-w]=list(range(lo,hi))
 # Rebuild face loops only on the head. Copy every authored shape
 # and every other weight by its original index.
 keys={}
 cervical=np.r_[1946:2016,4991:6216]
 atlas=np.r_[axial['C1'][0]:axial['C1'][1]]
 fields=Blueprint(s).fields(val[cervical])
 for key in original.shape_keys.key_blocks:
  q=val.copy()
  q[1946:len(base)]=points(o,key.name)[1946:]
  q[cervical]=val[cervical]+fields.get(key.name,0.)
  delta=-14 if key.name=='HeadHeight' else 0
  q[ids]=xyz+[0,0,delta]
  q[atlas]=val[atlas]+[0,0,delta]
  keys[key.name]=q
 # Shape changes propagate to the mandibular body and taper to zero
 # near its articulation. Same envelope as expressions.identity.
 ref=val.copy()
 for label in ('MandibleL','MandibleR'):
  lo,hi=zones[label]
  which=ids[lo:hi]
  x,y,z=val[which].T
  h=z-float(arm['eye'][2])*1000
  w=ease(-h,54,106)*ease(h,-161,-108)*ease(-y,32,83)
  ref[which,0]+=8*np.tanh(x/27)*w
  ref[which,1]-=4.5*w
 keys['Jaw']=ref
 mesh=bpy.data.meshes.new('Cranial.'+s)
 mesh.from_pydata((val/1000).tolist(),[],out)
 mesh.update()
 for mat in original.materials:mesh.materials.append(mat)
 o.data=mesh
 for f in mesh.polygons:f.use_smooth=True
 for (name,w),indices in groups.items():
  if not indices:continue
  g=o.vertex_groups.get(name) or o.vertex_groups.new(name=name)
  g.add(indices,w,'REPLACE')
 o.shape_key_add(name="Basis",from_mix=False)
 for name,q in keys.items():store_key(o,name,q)
 mesh.update()
 o['skull']=json.dumps({'parts':zones,'count':len(xyz),'offset':offset},separators=(',',':'))
 print(s,len(xyz),len(mesh.vertices),len(mesh.polygons),len(o.vertex_groups))
 return o

def create(s):
 o=bpy.data.objects['Structure'+s]
 if 'axial' not in o:axial_form.remap(o,s)
 assert 'skull' not in o
 oral(s)
 return head(s)
if __name__=='__main__':
 dst=Path(sys.argv[-1]).resolve()
 assert dst.name=='Adults.blend' and not dst.exists()
 for s in 'MF':create(s)
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True)
