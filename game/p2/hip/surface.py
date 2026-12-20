"""Compare actual posed surfaces in fixed bind triangles, including the hip crease."""
import sys,csv,json,hashlib
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pelvis'))
from folds import sample,shape,patch,array
from mathutils.bvhtree import BVHTree

def surface(p,t):
 return BVHTree.FromPolygons(p.tolist(),t.tolist(),all_triangles=True)

def run(folder,out):
 ref={}
 with out.open('w',newline='') as f:
  log=csv.writer(f)
  log.writerow('sample,stage,rig,frame,faces,adjacent,min_area,max_area,p05_edge,p95_edge,max_angle,over90,new_over90,anterior_p95,anterior_max,skin_pairs,min_face_a,min_face_b,min_face_c,sha256'.split(','))
  for row in map(json.loads,(folder/'models.jsonl').read_bytes().splitlines()):
   tag=row['rig']
   stage=str(row['profile'])
   if stage.isdigit():
    stage=stage+('-base' if int(row['step'])==0 else '-edit')
   if not (stage.startswith('move-') or stage.startswith('skin-') or stage.endswith(('-base','-edit'))):continue
   path=folder/(row['stem']+'.sample')
   pivots,p=sample(path)
   if stage.endswith('-base'):
    zone=patch(folder,tag,pivots,p)
    rest=shape(p,zone)
    with (folder/(tag+tag[1]+'.topo')).open('rb') as stream:tri=array(stream,'<i4')
    front=p[zone[0]].mean(1)[zone[2]].mean(1)[:,2]>.059
    ref[tag]=zone,rest,tri,front
   zone,rest,tri,front=ref[tag]
   edges,areas,angle=shape(p,zone)
   a=areas/rest[1]
   b=edges/rest[0]
   ring=zone[0]
   hits=surface(p,ring).overlap(surface(p,tri))
   count=len({tuple(sorted([tuple(ring[i]),tuple(tri[j])])) for i,j in hits if not set(ring[i])&set(tri[j])})
   data=[a.min(),a.max(),*np.quantile(b,[.05,.95]),angle.max(),int((angle>90).sum()),int(((angle>90)&(rest[2]<=90)).sum()),*np.quantile(angle[front],[.95,1.])]
   log.writerow([row['stem'],stage,tag,row['step'],len(ring),len(angle),*[round(x,6) for x in data],count,*ring[np.argmin(a)],hashlib.sha256(path.read_bytes()).hexdigest()])
if __name__=='__main__':run(*map(Path,sys.argv[sys.argv.index('--')+1:]))
