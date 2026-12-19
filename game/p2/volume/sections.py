"""Rebuild Win64 regional screenshots' skin coordinates, compare cross sections and check intersections."""
from pathlib import Path
import hashlib,json,numpy as np
from mathutils.bvhtree import BVHTree
ev=Path(__file__).resolve().parents[1]/'evidence/body16'
rows=[json.loads(line) for line in (ev/'volume-run.jsonl').read_bytes().splitlines()]
shots=json.loads((ev/'body-stills.json').read_text())
samples=[r for r in rows if r['event']=='frame']
def width(v,t,height,region):
 # Intersections with edges in horizontal sections. Use a single side for arm and thigh.
 tri=v[t]
 cross=tri[(tri[:,:,1].max(axis=1)>height)&(tri[:,:,1].min(axis=1)<=height)]
 a=cross.reshape(-1,3);b=np.roll(cross,1,axis=1).reshape(-1,3)
 valid=(a[:,1]<=height)&(b[:,1]>height)
 a,b=a[valid],b[valid]
 p=a+(b-a)*((height-a[:,1])/(b[:,1]-a[:,1]))[:,None]
 if region=='belly':p=p[np.abs(p[:,0])<184]
 elif region=='arm':p=p[p[:,0]>180]
 else:p=p[(p[:,0]>0)&(p[:,0]<210)]
 assert len(p)>3
 return round(float(np.ptp(p[:,2])),3)
seen=set()
with np.load(ev/'surface.npz',allow_pickle=False) as data:
 for stage,n in shots.items():
  row=samples[n]
  for m in row['models']:
   k=m['sex']+str(m['lod'])
   sha=m['surface_sha']
   t=data[k+'tri']
   v=data[k].copy()
   v[data[sha+'-ids']]=data[sha]
   assert hashlib.sha256(v.tobytes()).hexdigest()==sha
   v=v.astype(float)*1000
   if sha not in seen:
    faces=t.tolist()
    tree=BVHTree.FromPolygons(v.tolist(),faces,all_triangles=True)
    bad=[(a,b) for a,b in tree.overlap(tree) if a<b and set(faces[a]).isdisjoint(faces[b])]
    if bad:raise ValueError((stage,k,len(bad),bad[:3]))
    seen.add(sha)
   if stage in ('rest','Biceps-4','Quadriceps-4','Fat-4','Distribution-4','ArmShare-4','mix','individual'):
    print(k,stage,'front-to-back mm at upper arm / abdomen / thigh',
        *[[width(v,t,y+h,s) for h in [-15,0,15]] for s,y in zip(['arm','belly','thigh'],[1298,1075,733] if k[0]=='M' else [1216,1020,695])])
print('PASS',len(seen),'distinct rest cages captured in Windows. No nonadjacent triangle intersection.')
