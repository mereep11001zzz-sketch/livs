"""Repair the neutral measurement mannequin, without changing its proportions."""
import bpy,sys,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from correct import untangle
from mathutils.bvhtree import BVHTree

def clean_surface(mesh):
 # An edited non-planar quad can change its diagonal as it relaxes.
 for iteration in range(8):
  mesh.calc_loop_triangles()
  v=np.array([p.co[:] for p in mesh.vertices])
  t=np.array([q.vertices[:] for q in mesh.loop_triangles])
  tree=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
  pairs=[(i,j) for i,j in tree.overlap(tree) if i<j and not set(t[i]).intersection(t[j])]
  if not pairs:return
  fixed=untangle(v,t)
  mesh.vertices.foreach_set("co",fixed.astype('<f').ravel())
  mesh.update()
 raise ValueError('Nonadjacent triangles still intersect after the growth mesh repair')

def remove_cross_weights(obj):
 count=0
 for p in obj.data.vertices:
  if p.co.z>.35:continue
  bad=[g.group for g in p.groups if obj.vertex_groups[g.group].name.startswith(('Tip','Digit','Hand'))]
  if not bad:continue
  count+=1
  for group in bad:obj.vertex_groups[group].remove([p.index])
  weights=[(g.group,g.weight) for g in p.groups]
  total=sum(w for i,w in weights)
  for group,w in weights:obj.vertex_groups[group].add([p.index],w/total,'REPLACE')
 print('Growth, lower limb vertices with hand weights removed',count)

if __name__=='__main__':
 dest=Path(sys.argv[-1]).resolve()
 assert not dest.exists() and dest.name=='Growth.blend'
 obj=bpy.data.objects['SkinM']
 assert 'stations' in bpy.data.objects['Drive.M']
 remove_cross_weights(obj)
 clean_surface(obj.data)
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
