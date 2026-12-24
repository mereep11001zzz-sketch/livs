"""Additional ray and clearance checks in the configured Blender scene."""
import bpy,json,sys,runpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
s=bpy.context.scene
s.frame_set(1)
prefix=str(destination/'sections')
dep=bpy.context.evaluated_depsgraph_get()
tree=BVHTree.FromObject(s.objects['Body'],dep)
def front(x,z):
    h=tree.ray_cast(Vector((float(x),240.,float(z)))*.001,Vector((0.,-1.,0.)),.28)
    return np.nan if h[0] is None else h[0].y*1000.
out=[]
for x in (10.,14.,16.,19.,24.,27.,35.,42.):
    for z in np.arange(1550.,1599.,.5):
        out.append((x,z,front(x,z),front(-x,z+.21)))
np.savetxt(prefix+'-rim.csv',np.array(out),delimiter=',',fmt='%.6f',header='abs_x,z_for_right,front_Y_right,front_Y_left',comments='')
c=json.loads(cameras.read_text())['art_head']
u,v,w=map(Vector,c['uvw'])
center=Vector(c['center_mm']); origin=(center+w*c['d_mm'])*.001
def ray(x,y):
    return ((u*(x-174.5)-v*(y-161.))*(c['width_mm']/400)-w*c['d_mm']).normalized()
rows=[]
for name,ctr,sign in [('R',135.65,-1.),('L',213.35,1.)]:
    eye=s.objects['Eye.'+name]
    globe=BVHTree.FromObject(eye,dep)
    mesh=eye.evaluated_get(dep).data
    pos=np.empty((len(mesh.vertices),3),np.float32)
    mesh.vertices.foreach_get('co',pos.ravel())
    tri=np.empty(len(mesh.loops),np.int32)
    mesh.loops.foreach_get('vertex_index',tri)
    points=np.vstack((pos,pos[tri.reshape(-1,3)].mean(axis=1)))
    d=np.asarray([tree.find_nearest(Vector(p))[3] for p in points])*1000.
    print(name,'clearance',len(points),d.min(),'at',points[d.argmin()]*1000.,flush=True)
    mi=np.empty(len(mesh.polygons),np.int32)
    mesh.polygons.foreach_get('material_index',mi)
    sclera=next(i for i,m in enumerate(mesh.materials) if m.name=='Sclera')
    for off in np.arange(-16.,26.5,.5):
        x=ctr+sign*off
        lens=[]
        visible=[]
        for y in np.arange(147.,175.,.1):
            r=ray(x,y)
            ge=globe.ray_cast(origin,r,2.5)
            if ge[3] is None:continue
            hd=tree.ray_cast(origin,r,2.5)[3]
            if hd is not None and ge[3]<hd:
                visible.append(y)
            if mi[ge[2]]!=sclera:lens.append(y)
        if not visible:continue
        iris_upper=min(lens) if lens else np.nan
        iris_lower=max(lens) if lens else np.nan
        rows.append((name,off,x,min(visible),max(visible),iris_upper,iris_lower,min(visible)-iris_upper))
        if off in (-8.,-6.,-4.,-2.,0.,2.,4.,6.,8.):print(name,off,np.round(rows[-1][3:],2),flush=True)
with open(prefix+'-iris.csv','w') as f:
    f.write('side,offset_to_outer_px,x_px,skin_upper_px,skin_lower_px,iris_upper_px,iris_lower_px,top_occluded_px\n')
    for r in rows:f.write(r[0]+','+','.join('%.3f'%j for j in r[1:])+'\n')
