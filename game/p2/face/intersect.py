"""Inspect skin triangles after LBS in the head's local frame. Run with Blender 4.4."""
import numpy as np, sys, json, csv
from pathlib import Path
from mathutils.bvhtree import BVHTree
root=Path(sys.argv[-2])
game=Path(sys.argv[-1])
def part(f):
 size=int.from_bytes(f.read(4),'little')
 data=f.read(size)
 assert len(data)==size and size>0
 return data
def arr(f,t='f',n=3):return np.frombuffer(part(f),'<'+t).reshape(-1,n)
def sphere(tag):
 with (game/(tag+'.bin')).open('rb') as f:
  meta=json.loads(part(f))
  head=next(b[2] for b in meta['bones'] if b[0]=='Head')
  return (np.array(meta['face']['center'])-head)*1000,meta['face']['radius']*1000
with (root/'measure.jsonl').open() as log,(root/'surface.csv').open('w',newline='') as csvfile:
 out=csv.writer(csvfile)
 out.writerow('sex,lod,profile,phase,step,eyeL_mm,eyeR_mm,upperL_mm,lowerL_mm,gape_mm,hinge_deg,chin_y_mm,min_globe_mm,pairs,first_pair,upper_skin,lower_skin,tongue_skin,upper_lower,lower_tongue,tongue_upper'.split(','))
 for sex in ['M','F','MX','FX']:
  eye,r=sphere(sex)
  for lod in range(2):
   with (root/(sex+str(lod)+'.raw')).open('rb') as f:
    t=arr(f,'i');faces=t.tolist()
    ids=arr(f,'i',1).ravel()
    oral=[arr(f,'i').tolist() for _ in range(3)]
    mouth_pairs=0
    worst=99.;total=0;maxhit=0
    for _ in range(132):
     row=json.loads(log.readline())
     assert (row['sex'],row['lod'])==(sex,lod)
     v=arr(f)
     tree=BVHTree.FromPolygons(v.tolist(),faces,all_triangles=True)
     gap=min(tree.find_nearest((eye*[d,1,1]).tolist())[3] for d in [1,-1])-r
     hits=[(i,j) for i,j in tree.overlap(tree) if i<j and not set(faces[i]).intersection(faces[j])]
     pair='-'
     if hits:
      a,b=hits[0]
      pair=' '.join(str(x) for x in ids[t[[a,b]]].ravel())
     eyes=row['eyes']
     parts=[BVHTree.FromPolygons((arr(f)*1000).tolist(),faces,all_triangles=True) for faces in oral]
     interactions=[len(a.overlap(b)) for a,b in ([(tree,x) for x in parts]+[(parts[i],parts[(i+1)%3]) for i in range(3)])]
     mouth_pairs+=sum(interactions)
     out.writerow([sex,lod,row['profile'],row['phase'],row['step'],*[round(x,6) for x in [eyes[0][2],eyes[1][2],eyes[0][0],eyes[0][1],row['gape'],row['angle'],row['lips'][2][1],gap]],len(hits),pair,*interactions])
     worst=min(worst,gap);total+=len(hits);maxhit=max(maxhit,len(hits))
    assert not f.read(1)
    csvfile.flush()
    print(sex,lod,len(ids),'worst sphere clearance',round(worst,5),'crossings',total,'peak',maxhit,'oral pairs',mouth_pairs)
 assert not log.read().strip()
