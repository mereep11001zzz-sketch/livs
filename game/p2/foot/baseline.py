"""Measure real shell sections and audit P2.35 foot groups, millimetres."""
from pathlib import Path
import numpy as np,sys,csv
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'thorax'))
from layers import parts
def frame(s):
 theta=.30 if s=='M' else .275
 c,t=np.cos(theta),np.sin(theta)
 return np.array([97 if s=='M' else 63,0,0]),np.array([[c,0,t],[0,1,0],[-t,0,c]])
def tree(v,t):
 return BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
def baseline(stage,out):
 with (out/'before.csv').open('w',newline='') as base,(out/'stations.csv').open('w',newline='') as f:
  report=csv.writer(base);grid=csv.writer(f)
  report.writerow(['sex','lod','layer','vertices','triangles','skin_pairs','interior_pairs','min_y'])
  grid.writerow(['sex','lod','lateral','forward','sole','upper'])
  for s in 'MF':
   origin,Q=frame(s)
   meta,layers=parts(stage/(s+'.bin'))
   index=[n for n,_,_ in meta['bones']].index('FootL')
   for lod in (0,1):
    v,t,keys,_,_=layers[lod]
    if 'HeelSeat' in keys:
     ids,d=keys['HeelSeat'];v[ids]+=d
    pos=(v-origin)@Q
    skin=tree(pos,t)
    for kind,(co,tri,sh,ix,w) in zip(['bones','muscle','support'],layers[2:]):
     mask=ix[:,0]==index
     tf=tri[mask[tri].all(1)]
     if not len(tf):
      report.writerow([s,lod,kind,0,0,'','',''])
      continue
     ob=tree((co-origin)@Q,tf)
     collisions=[(i,j)for i,j in ob.overlap(ob) if i<j and not set(tf[i])&set(tf[j])]
     report.writerow([s,lod,kind,int(mask.sum()),len(tf),len(ob.overlap(skin)),len(collisions),round(co[mask,1].min(),3)])
    for w in range(-65,196,2):
     for u in range(-60,61,2):
      a=skin.ray_cast((u,-12,w),(0,1,0),165)[0]
      if a is None:continue
      b=skin.ray_cast((u,a[1]+.01,w),(0,1,0),140)[0]
      grid.writerow([s,lod,u,w,round(a[1],2),round(b[1],2) if b else ''])
if __name__=='__main__':baseline(*map(Path,sys.argv[-2:]))
