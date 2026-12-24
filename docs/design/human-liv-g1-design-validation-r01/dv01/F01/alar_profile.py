"""Read the fixed F01 DV01-06/07 sources in a separate Blender process.

Measure the alar return along registered perspective rows. Also intersect
the actual surface with horizontal planes and project the same two points
onto the near side of the front and two oblique cameras. Widths are geometric
diagnostics, not painted edge coordinates. Never write the source.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np


def demand(ok,reason):
    if not ok:
        raise ValueError('F01 alar section: '+reason)


def digest(a):
    return hashlib.sha256(np.ascontiguousarray(a)).hexdigest()


home=Path(__file__).resolve().parent
ap=argparse.ArgumentParser()
ap.add_argument('output',type=Path)
ap.add_argument('--render',type=Path,help='Optional new directory for matched local views')
ap.add_argument('--shared',type=Path,default=home.parent/'shared')
cfg=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
scene=bpy.context.scene
scene.frame_set(1)
dep=bpy.context.evaluated_depsgraph_get()
hashes={'DV01-06':'ec5d8d4bf6b49fc95a4603ed25fe4a3ecaadc1b8c2384bbe64fa9fc9b39f26a0',
        'DV01-07':'cdc9e87088cfb753dae210bd779769ebbf2569cf6014838555dcbc21a6718d93'}
demand(scene.get('person')=='F01' and scene.get('version') in hashes,'source')
f=home/'alar-views.json'
demand(hashlib.sha256(f.read_bytes()).hexdigest()=='83243528d9ffe037bd22ee0ee5a85b55424e69852ca8b02cb909bb39a4b585b2','camera file')
views=json.loads(f.read_text())
mesh=scene.objects['Body'].evaluated_get(dep).data
p=np.empty((len(mesh.vertices),3),np.float32)
mesh.vertices.foreach_get('co',p.ravel())
demand(digest(p)==hashes[scene['version']],'pose')
t=np.empty(len(mesh.loops),np.int32)
mesh.loops.foreach_get('vertex_index',t)
t=t.reshape(-1,3)
demand(digest(t)=='ebccaf1cb927e91ae72dda80d6d91b5acf8b78a3bca3b9b31c4b668a32a6a603','topology')
# Include all head triangles in front of each measurement ray.
ids,t1=np.unique(t[(p[:,2]>1.46)[t].any(axis=1)],return_inverse=True)
tree=BVHTree.FromPolygons(p[ids].tolist(),t1.reshape(-1,3).tolist(),all_triangles=True)


def ray(start,direction):
    a=tree.ray_cast(Vector(start)*.001,Vector(direction).normalized(),2.5)[0]
    demand(a is not None,'ray missed head')
    return np.array(a)*1000.


def plane_row(sign,z):
    a=np.linspace(9.,35.,521)
    row=np.array([ray((sign*x,205.,z),(0.,-1.,0.)) for x in a])
    return a,row,.54


def art_row(sign,v):
    u,w,n=np.asarray(views['art_head']['uvw'])
    cam=views['art_head']
    a=np.linspace(8.,38.,301)
    origin=np.asarray(cam['center_mm'])+cam['d_mm']*n
    unit=cam['width_mm']/400.
    row=np.array([ray(origin,(-sign*x*u-(v-161.)*w)*unit-n*cam['d_mm']) for x in a])
    return a,row,.6


def smooth(a,sigma):
    r=int(round(4.*sigma))
    k=np.exp(-.5*(np.arange(-r,r+1)/sigma)**2)
    return np.convolve(np.pad(a,r,mode='reflect'),k/k.sum(),mode='valid')


def analyse(q,xyz,sigma):
    y=smooth(xyz[:,1],sigma/(q[1]-q[0]))
    dx=np.gradient(np.abs(xyz[:,0]),q)
    demand(dx.min()>.1,'visible row folded')
    angle=np.arctan(-np.gradient(y,q)/dx)
    k=-np.gradient(angle,q)*np.cos(angle)/dx
    angle=np.degrees(angle)
    # Search the lateral wall. Keep nostril and nasal tip out of the window.
    candidates=np.flatnonzero((q>=14.)&(q<=27.))
    start=candidates[np.argmax(angle[candidates])]
    outer=np.flatnonzero((q>q[start])&(q<=32.))
    trough=outer[np.argmin(angle[outer])]
    root=outer[np.argmax(k[outer])]
    end=outer[angle[outer]<=30.][0]
    w=(angle[end-1]-30.)/(angle[end-1]-angle[end])
    p30=xyz[end-1]+w*(xyz[end]-xyz[end-1])
    return [xyz[start],xyz[root],p30,xyz[trough]],angle[start],k[root],angle[trough]


def point2d(key,point):
    cam=views[key]
    u,w,n=np.asarray(cam['uvw'])
    d=cam['d_mm']
    a=point-np.asarray(cam['center_mm'])
    if key=='art_head':
        scale=d*400./cam['width_mm']/(d-a@n)
        pix=np.array([174.5,161.]) + np.array([a@u,-a@w])*scale
        return pix,0.
    demand(cam['projection']=='ORTHO','projection')
    pix=.5*cam['n']+np.array([a@u,-a@w])*(cam['n']/cam['width_mm'])
    # Verify that the labelled end is visible from the oblique side.
    hit=ray(point+130.*n,-n)
    err=np.linalg.norm(hit-point)
    demand(err<.025,'occluded point')
    return pix,err


rows=[]
def measure(sign,key,h,q,xyz,sigma):
    points,theta,k,beta=analyse(q,xyz,sigma)
    pixels,errors=zip(*(point2d(key,s) for s in points))
    a,b,c,e=pixels
    units='registered_px' if key=='art_head' else 'image_px'
    kind='art_V_px' if key=='art_head' else 'Z_mm'
    values=[h,*a,*b,*c,*e,abs(c[0]-a[0]),np.linalg.norm(c-a),theta,k,beta,
            *points[0],*points[2],max(errors)]
    rows.append([scene['version'],key,'R' if sign>0 else 'L',units,kind]+[f'{x:.6f}' for x in values])


for sign in (1,-1):
    for v in np.arange(205.,213.01,.5):
        measure(sign,'art_head',v,*art_row(sign,v))
    for z in (1534.5,1536.5,1538.5):
        result=plane_row(sign,z)
        measure(sign,'front',z,*result)
        measure(sign,'high' if sign>0 else 'oblique',z,*result)
with cfg.output.open('x') as f:
    writer=csv.writer(f,lineterminator='\n')
    writer.writerow(['revision','view','anatomical','projected_unit','row_type','row',
                     'steep_u','steep_v','return_bend_u','return_bend_v','fall30_u','fall30_v',
                     'cheek_u','cheek_v','fall30_horizontal_px','fall30_chord_px',
                     'angle_peak_deg','return_curvature_per_mm','angle_cheek_deg',
                     'steep_X_mm','steep_Y_mm','steep_Z_mm','fall30_X_mm','fall30_Y_mm','fall30_Z_mm',
                     'orthographic_visibility_max_error_mm'])
    writer.writerows(rows)
print('Measured',scene['version'],len(rows),'alar profiles',flush=True)


if cfg.render:
    cfg.render.mkdir(parents=True,exist_ok=False)
    sys.dont_write_bytecode=True
    sys.path.insert(0,str(cfg.shared))
    import studio,lighting,uniform
    lighting.setup(scene)
    scene.render.use_persistent_data=True
    mat=uniform.clay()
    cameras={k:studio.cam_object(k,s,scene.collection) for k,s in views.items()}
    for key,reverse,spp in [('alar',False,14),('oblique',True,14),('front',True,14),
                            ('high',False,14),('alar',True,18),('side',False,18)]:
        spec=views[key]
        scene.cycles.samples=spp
        scene.cycles.adaptive_min_samples=12
        bpy.context.view_layer.material_override=mat if reverse else None
        uniform.lighting(scene,reverse)
        studio.switchview(scene,cameras[key],key,spec)
        bpy.context.view_layer.update()
        filename=('cm-' if reverse else 's-')+key+'.png'
        scene.render.filepath=str((cfg.render/filename).resolve())
        bpy.ops.render.render(write_still=True)
