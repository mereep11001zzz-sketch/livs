"""Triangle checks on the captured layer coordinates. Run with Blender's Python."""
from pathlib import Path
import sys,json,csv,hashlib
from mathutils.bvhtree import BVHTree
import numpy as np
def surface(p,t):
 return BVHTree.FromPolygons(p.tolist(),t.tolist(),all_triangles=True)
def read(f,kind='f'):
 n=int.from_bytes(f.read(4),'little')
 return np.frombuffer(f.read(n),dtype='<'+kind).reshape(-1,3)
def topo(root,tag):
 all=[]
 for k in [int(tag[1]),2,3,4]:
  with (root/(tag+str(k)+'.topo')).open('rb') as stream:
   t=read(stream,'i')
   start=int.from_bytes(stream.read(4),'little')
   assert not stream.read(1)
  mask=np.all(t>=start,axis=1)
  assert np.array_equal(mask,t[:,0]>=start)
  all.append(t[mask]-start)
 return all
def load(root,stem):
 with (root/(stem+'.sample')).open('rb') as f:
  ref=read(f)
  points=[read(f) for k in range(4)]
  assert not f.read(1)
 return ref,points

import bpy
def examine(folder,file):
 table={};out=csv.writer(open(file,'w',newline=''))
 out.writerow("sample,rig,profile,step,pelvis_skin,outside_probes,min_clearance_mm,RF_L,RF_R,Add_L,Add_R,strip_min_mm,strip_max_mm,span_RF_L,span_RF_R,span_Add_L,span_Add_R".split(','))
 for row in map(json.loads,(folder/'models.jsonl').read_bytes().splitlines()):
  tag=row['rig'];s=tag[0]
  if tag not in table:
   bone=bpy.data.objects['Structure'+s]
   group=bone.vertex_groups['Root'].index
   owns=np.array([v.groups[0].group==group for v in bone.data.vertices])
   paths=json.loads(bpy.data.objects['Drive.'+s]['thigh'])
   ts=topo(folder,tag)
   t=ts[1][np.all(owns[ts[1]],axis=1)]
   table[tag]=(ts,t,paths,owns)
  ts,t,paths,owns=table[tag]
  name=row['stem']
  ref,p=load(folder,name)
  b=surface(p[0],ts[0])
  c=surface(p[1],t)
  pairs=c.overlap(b)
  # A closest face's normal is not a sign test around a concave fold.
  # Use distance for spacing and parity for containment on each component.
  def inside(q):
   direction=np.array([.23671,.19276,.952271])
   for i in range(64):
    pos,n,j,d=b.ray_cast(q,direction)
    if pos is None:return i%2
    q=np.asarray(pos)+direction*1.e-6
   raise RuntimeError('unstable ray')
  vertices=p[1][owns]
  clear=min(b.find_nearest(q)[3] for q in vertices)*1000.
  outside=sum(1-inside(q) for q in vertices[::35])
  errors={};lengths=[];spans={}
  for patch in paths.get('anchors',[]):
   idx=patch['first']-paths['Muscle'][0][2]
   m=patch['count']
   positions=p[2][idx:idx+m*4].reshape(4,m,3)
   expected=np.array(patch['weights'])@p[1][patch['face']]
   errors[patch['name']+patch['side']]=np.max(np.linalg.norm(expected-positions[0],axis=1))*1000.
   spans[patch['name']+patch['side']]=np.linalg.norm(positions[0].mean(0)-positions[-1].mean(0))*1000.
   lengths.extend(np.linalg.norm(np.diff(positions.mean(1),axis=0),axis=1)*1000)
  out.writerow([name,tag,row['profile'],row['step'],len(pairs),outside,round(clear,4)]+[round(errors.get(k,0),5) for k in ('RFL','RFR','AddL','AddR')]+[round(min(lengths,default=0),4),round(max(lengths,default=0),4)]+[round(spans.get(k,0),4) for k in ('RFL','RFR','AddL','AddR')])
if __name__=='__main__':
 folder,dest=sys.argv[sys.argv.index('--')+1:]
 examine(Path(folder),dest)
