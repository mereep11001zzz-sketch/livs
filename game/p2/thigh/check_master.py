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


for s in 'MF':
 arm=bpy.data.objects['Drive.'+s]
 paths=json.loads(arm['thigh'])
 for m,fat in [(0,0),(1,0),(-1,0),(0,-.46),(1,-.46),(-1,-.46),(1,.7)]:
  b={}
  data={}
  for layer in ['Skin','Support','Muscle','Structure']:
   o=bpy.data.objects[layer+s]
   p=points(o)
   keys=o.data.shape_keys.key_blocks
   for k,q in [('Quadriceps',m),('DepotThigh',fat)]:
    if k in keys and q:p+=q*(points(o,k)-points(o))
   t=tris(o)
   if layer in paths:t=t[t[:,0]>=paths[layer][0][2]]
   b[layer]=tree(p,t)
   data[layer]=(p,t)
  print(s,m,fat,end=' ')
  for i,j in [('Muscle','Skin'),('Muscle','Structure'),('Muscle','Muscle'),('Support','Skin'),('Support','Muscle'),('Support','Support')]:
   pairs=b[i].overlap(b[j])
   if i==j:
    t=data[i][1];pairs=[(a,c) for a,c in pairs if a<c and not set(t[a])&set(t[c])]
   if pairs:
    p,t=data[i]
    a=p[t[[k for k,l in pairs]]].mean(1)
    print(i[0]+j[:2],len(pairs),int(min(a[:,2])),int(max(a[:,2])),end=' | ')
  print()
