"""Measure roots and centerline intrusion on the original resting head in Blender."""
from mathutils.bvhtree import BVHTree
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
base=Path(__file__).resolve().parents[1]
with bpy.data.libraries.load(str(base/'master/Hair.blend')) as (src,dst):
 dst.curves=[s for s in src.curves if len(s)==2]
for d in dst.curves:
 m=bpy.data.objects[d['surface']].data
 tree=BVHTree.FromPolygons([v.co for v in m.vertices],[list(f.vertices) for f in m.polygons])
 roots=[];inside=[];tips=[]
 for s in d.splines:
  for i,p in enumerate(s.points):
   pt=Vector(p.co[:3])
   q,n,j,dist=tree.find_nearest(pt)
   sign=1 if n.dot(pt-q)>0 else -1
   if i==0:roots.append(dist*1000)
   elif i>=2:
    inside.append(dist*sign*1000)
    if i==16:tips.append(inside[-1])
 print(d.name,len(roots),'root_max_mm',round(max(roots),5),'samples',len(inside),'inside_1mm',sum(x < -1 for x in inside),'min_mm',round(min(inside),3),'tips_in',sum(x < -1 for x in tips))
