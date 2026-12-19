"""Inspect local shape and internal layers, Godot coordinates in mm."""
import sys,struct,json,csv
from pathlib import Path
import numpy as np
def parts(path):
 with open(path,'rb') as f:
  def part():return f.read(struct.unpack('<I',f.read(4))[0])
  meta=json.loads(part())
  a=[]
  for _ in range(2 if path.stem.endswith('X') else 5):
   v=np.frombuffer(part(),'<f').reshape(-1,3).astype(float)*1000
   part()
   ids=np.frombuffer(part(),'<i').reshape(-1,4)
   w=np.frombuffer(part(),'<f').reshape(-1,4).astype(float)
   t=np.frombuffer(part(),'<i').reshape(-1,3)
   sh={}
   for k in json.loads(part()):
    i=np.frombuffer(part(),'<i')
    d=np.frombuffer(part(),'<f').reshape(-1,3).astype(float)*1000
    sh[k]=(i,d)
   a.append((v,t,sh,ids,w))
  return meta,a
def tree(v,t):
 from mathutils.bvhtree import BVHTree
 return BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
def depth(ob,x,y):
 loc=ob.ray_cast((x,y,500.),(0.,0.,-1.))[0]
 return round(loc[2],3) if loc else -999.
def sites(s):
 return (1294,62) if s[0]=='M' else (1235,54)
if __name__=='__main__':
 for tag in 'MF':
  m,l=parts(Path(sys.argv[-1])/(tag+'.bin'))
  cy,cx=sites(tag)
  print(tag,'x y skeleton muscle support skin')
  trees=[tree(l[i][0],l[i][1]) for i in [2,3,4,0]]
  for dx in [-18,0,18]:
   for dy in [-32,-16,0,16,32]:
    print(tag,cx+dx,cy+dy,*[depth(t,cx+dx,cy+dy) for t in trees])
  v=l[0][0]
  for name in ['RibDepth','Pectoral','Chest','ChestHeight','Abdominal']:
   j,d=l[0][2][name]
   print(tag,name,'affected',len(j),'min',v[j].min(0).round().tolist(),'max',v[j].max(0).round().tolist())
  for i,j in [(2,3),(3,4),(4,0)]:
   tv=l[i][0][l[i][1]].mean(1)
   bad=[a for a,b in trees[[2,3,4,0].index(i)].overlap(trees[[2,3,4,0].index(j)]) if abs(tv[a,1]-cy)<70 and abs(tv[a,0])<110 and tv[a,2]>35]
   print(tag,i,j,'anterior pairs',len(bad))
