"""Read game-space samples. Extract pose-local differences and intersect actual triangles."""
from pathlib import Path
import sys,csv,struct,collections
import numpy as np
from mathutils.bvhtree import BVHTree

def block(f,kind,size=1):
 n=struct.unpack('<I',f.read(4))[0]
 if kind=="<f":n*=3
 return np.frombuffer(f.read(n*4),kind).reshape(-1,size) if size>1 else np.frombuffer(f.read(n*4),kind)

def overlap(v,t):
 tree=BVHTree.FromPolygons(v.tolist(),t,all_triangles=True)
 return [(i,j) for i,j in tree.overlap(tree) if i<j and not set(t[i]).intersection(t[j])]

def inspect(folder,out,details):
 rows=list(csv.DictReader((folder/'samples.csv').open()))
 for file in sorted(folder.glob('*.samples')):
  tag=file.stem
  with file.open('rb') as f:
   ids=block(f,'<i')
   tri=block(f,'<i',3)
   cases=[r for r in rows if r['sex']+r['lod']==tag]
   for r in cases:
    stage=r['stage']
    pts=block(f,'<f',3).astype(float)*1000
    if r['case']=='neutral' and stage=='rest':
     ref=pts
     foot=ref[:,1]<170
     hand=~foot
     l=ref[:,0]>0
     face_groups=[tri[mask[tri].all(axis=1)].tolist() for mask in (foot,hand)]
     assert len(foot)==len(ids) and sum(len(g)for g in face_groups)==len(tri)
    counts=[]
    for k,g in enumerate(face_groups):
     bad=overlap(pts,g)
     counts.append(len(bad))
     if bad and details:
      i,j=bad[0]
      details.writerow([tag,r['case'],stage,['foot','hand'][k],len(bad),*ids[g[i]],*ids[g[j]],*np.round(pts[g[i]].mean(axis=0),2)])
    changes=['']*5
    if stage=='rest':
     # Compare each actor-local mesh with the same neutral LOD. Remove
     # the vertical placement term using the displacement of the wrist.
     shift=pts[hand,1].max()-ref[hand,1].max()
     delta=pts-ref-[0,shift,0]
     d=np.linalg.norm(delta,axis=1)
     changes=[round(float(d[mask].max()),5) for mask in (hand,foot,foot&(ref[:,2]<90),foot&(ref[:,2]>195),hand&(ref[:,1]>(876 if tag[0]=='M' else 866)))]
    out.writerow([tag,r['case'],stage,*counts,*changes])
   assert not f.read(1)
   print(tag,len(cases),'checked')

if __name__=='__main__':
 folder=Path(sys.argv[-1])
 with (folder/'intersections.csv').open('w',newline='') as f,(folder/'witness.csv').open('w',newline='') as g:
  out=csv.writer(f)
  out.writerow('actor,case,stage,foot_pairs,hand_pairs,hand_mm,foot_mm,heel_mm,toe_mm,proximal_mm'.split(','))
  details=csv.writer(g)
  details.writerow('actor,case,stage,region,pairs,a,b,c,d,e,f,x,y,z'.split(','))
  inspect(folder,out,details)
