"""Compare actual Game-space ribbon triangles (before alpha) and lining with skinned skin."""
from pathlib import Path
import csv,sys,numpy as np
from mathutils.bvhtree import BVHTree
def read(f,t='f',n=3):
 size=int.from_bytes(f.read(4),'little')
 return np.frombuffer(f.read(size),'<'+t).reshape(-1,n)
def mesh(f):
 tri=read(f,'i')
 return read(f),tri.tolist()
def groom(path):
 with path.open('rb') as f:
  v,tri=mesh(f)
  deltas=[read(f)-v for _ in range(int.from_bytes(f.read(4),'little'))]
  p,cap=mesh(f)
  assert not f.read(1)
 return v,tri,deltas,p,cap
def bvh(p,tri):
 return BVHTree.FromPolygons(p.tolist(),tri,all_triangles=True)
def measure(out,folder,tag):
 lod=int(tag[1])
 styles=[groom(folder/(tag+str(i)+'.hair')) for i in range(1,4)]
 counts=[len(item[2]) for item in styles]
 assert counts in ([5,5,5],[5,7,5])
 for option in [-1,0,1]:
  with (folder/(tag+'_'+str(option)+'.skin')).open('rb') as f:
   skin=read(f,'i').tolist()
   for _ in range(72 if '--replay' in sys.argv else 12):
    meta=read(f,n=1).ravel()
    frame,turn,blink,jaw,swing=meta[:5]
    basis=meta[5:14].reshape(3,3)
    origin=meta[14:17]
    body=read(f)
    tree=bvh(body,skin)
    for style,(v,tri,deltas,p,cap) in enumerate(styles,1):
     old=len(v)==2*(314 if lod else 720)*(([8,8,12] if lod else [16,16,24])[style-1]+1)
     count=(314 if old else 416) if lod else 720
     segments=len(v)//(count*2)-1
     assert len(tri)==2*segments*count and segments==(([8,8,12] if lod else [16,16,24]) if old else ([12,16,28] if lod else [16,24,36]))[style-1]
     points=v.copy()
     assert len(meta)==17+max(counts)
     for value,d in zip(meta[17:17+len(deltas)],deltas):
      if value:points+=value*d
     world=points@basis+origin
     pairs=tree.overlap(bvh(world,tri))
     root_hits=sum(1 for _,i in pairs if i%(2*segments)<2)
     rest=[i for _,i in pairs if i%(2*segments)>=2]
     cap_hits=tree.overlap(bvh(p@basis+origin,cap))
     anchors=world.reshape(-1,segments+1,2,3)[:,0].mean(1)
     gaps=np.array([tree.find_nearest(q)[3]*1000 for q in anchors.tolist()])
     # Evaluate both edges of struck triangles, including the wider ends.
     suspect=set(k for i in rest for k in tri[i])
     deepest=0.
     for k in suspect:
      pt=world[k]
      near,n,face,dist=tree.find_nearest(pt.tolist())
      if np.dot(pt-np.array(near),np.array(n))>0:deepest=max(deepest,dist*1000)
     out.writerow([tag,style,option,int(frame),round(turn,5),round(swing,5),round(blink,4),round(jaw,4),len(anchors),round(gaps.max(),5),sum(gaps>1),root_hits,len(rest),len(cap_hits),round(deepest,4)])
   assert not f.read(1)
if __name__=='__main__':
 folder=Path(sys.argv[-2])
 with Path(sys.argv[-1]).open('w',newline='') as f:
  out=csv.writer(f)
  out.writerow('rig_lod,style,profile,frame,yaw,lag,blink,jaw,roots,max_root_mm,roots_gt_1mm,binding_pairs,shaft_pairs,lining_pairs,edge_depth_mm'.split(','))
  for tag in ['M0','M1','F0','F1']:
   measure(out,folder,tag)
   f.flush()
   print(tag,'OK')
