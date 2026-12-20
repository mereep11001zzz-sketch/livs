"""Find posterior intersections on the two Win64 skin levels at rest.
Distances in millimetres. Coordinates use the editable master's axes.
"""
import sys, csv, json
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'thigh'))
from intersections import topo,load,surface

def inspect(root,dst):
 with dst.open('w',newline='') as f:
  out=csv.writer(f)
  out.writerow('sample rig x_mm z_mm front_y_mm back_y_mm crossings owner nearest_z_mm process_y_mm over_back_mm'.split())
  for row in map(json.loads,(root/'models.jsonl').read_bytes().splitlines()):
   if row['profile'] not in ('full-base','low-base'):continue
   tag=row['rig']
   s=tag[0]
   o=bpy.data.objects['Structure'+s]
   names=np.array([o.vertex_groups[max(v.groups,key=lambda g:g.weight).group].name for v in o.data.vertices])
   sk,bone=topo(root,tag)[:2]
   _,points=load(root,row['stem'])
   skin,structure=[v[:,[0,2,1]]*[1000,-1000,1000] for v in points[:2]]
   original=np.array([v.co[:] for v in o.data.vertices])*1000
   assert np.max(np.abs(structure-original))<.001
   mesh=surface(skin,sk)
   for x in [2,18,45,80]:
    for z in range(*((1050,1521,10) if s=='M' else (990,1391,10))):
     y=-260.
     data=[]
     for _ in range(32):
      co,*_=mesh.ray_cast(Vector((x,y,z)),Vector((0,1,0)))
      if co is None:break
      data.append(co.y)
      y=co.y+.02
     if len(data)!=2:continue
     # Select the most posterior axial vertex within a narrow local bin.
     # A diagnostic only. Intersection counts use the triangle pairs.
     ix=np.where((np.abs(structure[:,0]-x)<5)&(np.abs(structure[:,2]-z)<6)&np.isin(names,['Spine','Ribs','Neck']))[0]
     if not len(ix):continue
     j=ix[np.argmax(structure[ix,1])]
     out.writerow([row['stem'],tag,x,z,*[round(t,4) for t in data],len(data),names[j],*[round(t,4) for t in (structure[j,2],structure[j,1],structure[j,1]-data[1])]])
if __name__=='__main__':inspect(*map(Path,sys.argv[sys.argv.index('--')+1:]))
