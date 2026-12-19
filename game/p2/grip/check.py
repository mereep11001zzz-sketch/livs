"""Run in Blender on the four raw output files from mesh.gd."""
import sys
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
for tag in ['M0','M1','F0','F1']:
 path=Path(sys.argv[-1])/(tag+'.raw')
 with path.open('rb') as f:
  def count():return int.from_bytes(f.read(4),'little')
  faces=np.frombuffer(f.read(4*count()),'<i').reshape(-1,3)
  n=count()
  print(path.stem,n)
  total=0
  for k in range(41):
   step=count()
   v=np.frombuffer(f.read(12*n),'<f').reshape(-1,3)
   b=BVHTree.FromPolygons(v.tolist(),faces.tolist(),all_triangles=True)
   hits=[(i,j) for i,j in b.overlap(b) if i<j and not set(faces[i])&set(faces[j])]
   if hits:print("FAIL",step,len(hits),hits[:3])
   total+=len(hits)
  assert not f.read(1)
  print("41 poses",total,"intersections, excluding triangles with shared vertices")
  assert total==0
