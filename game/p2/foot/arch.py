"""Compare arch sites and relative plantar pad heights in the rest mesh."""
import sys,csv
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).parent))
from inspect_foot import parts,tree,sculpt,elements,frame

def section(stage,out):
 with out.open('w',newline='') as f:
  rows=csv.writer(f)
  rows.writerow(['sex','side','lod','column','u','forward','sole','bone_floor','bone','pad_height'])
  for s in 'MF':
   meta,layers=parts(stage/(s+'.bin'))
   origin,Q=frame(s)
   for side in 'LR':
    def local(v):return (v*[1 if side=='L' else -1,1,1]-origin)@Q
    items={name:local(v)for name,v,_ in elements(meta,layers,{},side)}
    for lod in [0,1]:
     skin=tree(local(sculpt(layers[lod],{})),layers[lod][1])
     for col,name in [('inner','Medial'),('outer','Cuboid')]+[(n,n) for n in ('Heel','Ball1','Ball2','Ball3','Ball4','Ball5')]:
      x,y,z=items[name].mean(0)
      pad=col==name
      bone=('Calcaneus' if name=='Heel' else 'Metatarsal'+name[-1]) if pad else name
      if not pad:
       z=35 if s=='M' else 39
       x=(-25 if s=='M' else -21) if col=='inner' else (28 if s=='M' else 21)
      sole=skin.ray_cast((x,-12,z),(0,1,0),100)[0][1]
      rows.writerow([s,side,lod,col,*np.round([x,z,sole,items[bone][:,1].min()],3),bone,round(np.ptp(items[name][:,1]),3) if pad else ''])
if __name__=='__main__':section(*map(Path,sys.argv[-2:]))
