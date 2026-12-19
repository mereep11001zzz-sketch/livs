"""Blender. Inspect final Godot mesh buffers for both arms and both LOD."""
import sys,json,csv,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from inspect_mesh import test,index,mesh,parts,frame,lines,spokes,region
def check(tag,meta,layers,info,vs,lod,joints,extended=False):
 skin=mesh(vs[lod],layers[lod][1])
 counts=test(vs,info,layers,lod)
 out=[sum(counts[i,0].values()) for i in (2,3,4)]
 # Body-wide, distinct triangle pairs with no common vertex.
 faces=layers[lod][1]
 pairs=sum(i<j and not set(faces[i]).intersection(faces[j]) for i,j in skin.overlap(skin))
 data=[*out,pairs,*[sum(counts[key].values()) for key in [(2,2),(3,3),(4,4),(3,2),(4,2),(4,3)]]]
 for side in "LR":
  s,e,w=[np.asarray(joints[n+side])*1000 for n in ('Arm','Fore','Hand')]
  for part,start,end in [('arm',s,e),('fore',e,w)]:
   axes=frame(start,end)
   point=start+(end-start)*.50
   sel=region(meta,layers,part,side)
   sample=[]
   for k in (lod,2,3,4):
    tri=faces if k==lod else sel[k-2][1]
    hits=spokes(lines(vs[k],tri,point,axes))
    if k==lod:
     radius=hits.min(0,initial=np.inf)
     sample.append(radius)
    else:
     sample.append(np.where(hits<125,hits,0).max(0,initial=0.))
   radius,bone,muscle,support=sample
   assert np.all(np.isfinite(radius))
   data.extend([int(sum(bone>0)),int(sum(muscle>0)),int(sum(support>0)),*map(float,np.round(radius[::12],4)),round(float(np.min(radius-support)),4)])
 return data
def header():
 return ['bone','muscle','support','self','bb','mm','ss','mb','sb','sm']+[p+k+q for p in ['L','R'] for k in ['arm','fore']for q in ['B','M','S','lat','front','med','back','gap']]
if __name__=='__main__':
 stage,src=map(Path,sys.argv[-2:])
 records=list(map(json.loads,(src/'run.jsonl').read_bytes().splitlines()))
 with (src/'report.csv').open('w',newline='') as dst:
  out=csv.writer(dst)
  out.writerow(['tag','name','lod']+header())
  for tag in 'MF':
   meta,layers=parts(stage/(tag+'.bin'))
   info=index(meta,layers)
   with (src/(tag+'.raw')).open('rb') as f:
    for row in records:
     if row['tag']!=tag:continue
     vs=[np.frombuffer(f.read(len(x[0])*12),'<f').reshape(-1,3).astype(float)*1000 for x in layers]
     for lod in range(2):
      out.writerow([tag,row['name'],lod,*check(tag,meta,layers,info,vs,lod,row['joints'])])
     dst.flush()
    assert not f.read(1)
   print(tag,'done')
