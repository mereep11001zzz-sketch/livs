"""Independent Blender BVH audit of rest buffers emitted from the Windows game."""
import sys,numpy as np,csv
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from surface import samples,restore,ev
from layers import sites,tree,depth
from sweep import bands
def inspect(file):
 writer=csv.writer(file)
 writer.writerow('stage model lod chest_x chest_y depth_pec depth_support depth_skin ribwidth musclepeak supportwidth supportheight supportx supporty supportz front_bias belly waist bone_fan fan_pad fan_skin pad_skin pad_self'.split())
 total=0
 unique=set()
 with np.load(ev/'layers.npz',allow_pickle=False) as data:
  for name,event in samples().items():
   for m in event['models']:
    unique.add(tuple(m['parts']))
    (v,t),(bone,bt),(mu,mt),(pad,pt)=restore(data,m)
    mask=np.isin(mt[:,0]//70,bands)
    fan=mt[mask]
    section=pt[pt[:,0]>=len(pad)-964]
    queries=[tree(x,y) for x,y in [(v,t),(bone,bt),(mu,fan),(pad,section)]]
    errors=[len(queries[i].overlap(queries[j])) for i,j in [(1,2),(2,3),(2,0),(3,0)]]
    faces=section.tolist()
    errors.append(sum(1 for a,b in queries[3].overlap(queries[3]) if a<b and set(faces[a]).isdisjoint(faces[b])))
    total+=sum(errors)
    cy,cx=sites(m['sex'])
    right=pad[-482:]
    widths=np.ptp(right,axis=0)
    center=(right.max(axis=0)+right.min(axis=0))*.5
    metrics=[depth(queries[i],cx,cy) for i in [2,3,0]]
    ribs=bone[(abs(bone[:,1]-cy)<40)&(abs(bone[:,0])<158)&(bone[:,2]>35)]
    belt=1070 if m['sex']=='M' else 1015
    p=queries[0]
    bias=depth(p,cx,cy-23)-depth(p,cx,cy+23)
    belly=depth(p,0,belt)
    waist=np.ptp(v[(np.abs(v[:,1]-belt)<22)&(np.abs(v[:,0])<185),0])
    writer.writerow([name,m['sex'],m['lod'],cx,cy,*metrics,*[round(float(w),4) for w in [np.ptp(ribs[:,0]),mu[fan,2].max(),*widths[:2],*center,bias,belly,waist]],*errors])
 print(len(unique),'body and LOD combinations, triangle pairs',total)
with open(sys.argv[-1],'w',newline='') as file:inspect(file)
