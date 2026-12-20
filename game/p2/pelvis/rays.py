import bpy,numpy as np,json,sys
from mathutils.bvhtree import BVHTree
from mathutils import Vector
def points(o,key='Basis'):
 m=o.data
 return np.array([v.co[:] for v in (m.shape_keys.key_blocks[key].data if m.shape_keys else m.vertices)])*1000
def tris(o):
 m=o.data;m.calc_loop_triangles()
 return np.array([t.vertices[:] for t in m.loop_triangles])
def tree(p,t):
 return BVHTree.FromPolygons(p.tolist(),t.tolist(),all_triangles=True)
def frame(arm,d):
 def j(b):return np.array(arm.data.bones[b+('L' if d==1 else 'R')].head_local)*1000
 h=j('Thigh');v=j('Shin')-h
 axis=v/np.linalg.norm(v);u=np.cross((0,1,0),axis);u*=-d/np.linalg.norm(u)
 w=d*np.cross(axis,u)
 return h,v,u,w
def ray(tree,a,e):
 q,_,_,r=tree.ray_cast(a.tolist(),e.tolist(),180.)
 return r if q is not None else np.nan

import csv
def sample(s,writer):
 arm=bpy.data.objects['Drive.'+s]
 skin,mus,bone,sup=[bpy.data.objects[k+s] for k in ['Skin','Muscle','Structure','Support']]
 for side,d in zip('LR',[1,-1]):
  h,v,u,w=frame(arm,d)
  ids=[]
  for obj in [skin,bone,mus,sup]:
   p=points(obj);t=tris(obj)
   selection=[]
   for j in obj.data.vertices:
    owner=max(j.groups,key=lambda g:g.weight)
    if obj.vertex_groups[owner.group].name=='Thigh'+side:selection.append(j.index)
   sub=t if obj==skin else t[np.isin(t,selection).all(axis=1)]
   ids.append(tree(p,sub))
  for f in [.32,.4,.5,.6,.7]:
   a=h+v*f
   for k in range(720):
    th=k*np.pi/360
    e=w*np.cos(th)+u*np.sin(th)
    surface=ray(ids[0],a,e)
    assert np.isfinite(surface)
    line=[surface]+[150-ray(t,a+e*150,-e) for t in ids[1:]]
    writer.writerow([s,side,f,k*.5]+[round(x,4) if np.isfinite(x) and x>0 else '' for x in line])
with open(sys.argv[-1],'w',newline='') as f:
 w=csv.writer(f)
 w.writerow('rig,leg,position,deg,skin,bone,muscle,support'.split(','))
 for s in 'MF':sample(s,w)
