"""Measure contacts in the posed triangle buffers. Units are mm and degrees."""
from pathlib import Path
import sys,json,csv,base64,numpy as np
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'thorax'))
from layers import parts
def group(meta,faces):
 paths=meta['arm_paths']['Structure'][:3]
 assert [r[0] for r in paths]==['Humerus','Ulna','Radius']
 return [(s-paths[0][3],e-paths[0][3],faces[(s<=faces[:,0])&(faces[:,0]<e)]-s) for name,side,kind,s,e in paths]
def joint(v,groups):
 arrays=[v[s:e] for s,e,f in groups]
 trees=[BVHTree.FromPolygons(a.tolist(),f.tolist(),all_triangles=True) for a,(_,_,f) in zip(arrays,groups)]
 row=[]
 for i,j in [(0,2),(0,1),(1,2)]:
  pairs=trees[i].overlap(trees[j])
  # Vertices near the adjoining ends only. A nonzero minimum is not proof of clearance.
  values=[]
  for a,b in [(i,j),(j,i)]:
   for point in (arrays[a][-64:] if a==0 else arrays[a][:64]):
    hit,normal,index,dist=trees[b].find_nearest(point.tolist())
    values.append(dist if (point-np.array(hit))@normal<0 else -dist)
  row.extend([len(pairs),round(min(values),4),round(min(map(abs,values)),4)])
 return row
def records(path):
 for tag,shape,i,q,miss,axis,x,y,z,buf in map(json.loads,path.read_bytes().splitlines()):
  yield tag,shape,i,q,miss,axis,np.array([x,y,z]).T,np.frombuffer(base64.b64decode(buf),'<f').reshape(-1,3).astype(float)*1000
if __name__=='__main__':
 stage,src,dst=map(Path,sys.argv[-3:])
 bodies={t:parts(stage/(t+'.bin')) for t in 'MF'}
 parts_by_tag={s:group(meta,layers[2][1]) for s,(meta,layers) in bodies.items()}
 with dst.open('w',newline='') as f:
  out=csv.writer(f)
  out.writerow(['sex','shape','step','angle_deg','unreachable']+[p+k for p in ['HR','HU','UR'] for k in ['_pairs','_signed','_nearest']])
  for tag,shape,i,q,miss,axis,t,v in records(src):
   out.writerow([tag,shape,i,round(q,4),int(miss),*joint(v,parts_by_tag[tag])])
