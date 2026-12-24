"""Sample projected upper-lid silhouette from F01 DV01-05 to DV01-07.
Run with Blender -P on a fresh copy in memory; never write the input.
Orthographic columns are in the original 544-px close-up frame. Perspective
positions are in the original registered 400-px comparison frame (not mm).
"""
from pathlib import Path
from hashlib import sha256
import argparse
import csv
import json
import sys
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np
home=Path(__file__).resolve().parent


def array_hash(a):
    return sha256(np.ascontiguousarray(a)).hexdigest()


def demand(test,reason):
    if not test:
        raise ValueError('Unexpected F01 '+reason)


ap=argparse.ArgumentParser()
ap.add_argument('output',type=Path)
ap.add_argument('--render',type=Path,help='Optional new directory for matched inspection frames')
ap.add_argument('--shared',type=Path,default=home.parent/'shared')
cfg=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
scene=bpy.context.scene
scene.frame_set(1)
dep=bpy.context.evaluated_depsgraph_get()
hashes={'DV01-05':'84e86f4c8999b2154d685f20ccc18d603d9c9da6a892ffe8c3b5eb49ce65d9b9',
        'DV01-06':'ec5d8d4bf6b49fc95a4603ed25fe4a3ecaadc1b8c2384bbe64fa9fc9b39f26a0',
        'DV01-07':'cdc9e87088cfb753dae210bd779769ebbf2569cf6014838555dcbc21a6718d93'}
demand(scene.get('person')=='F01' and scene.get('version') in hashes,'source')
views=json.loads((home/'lid-views.json').read_text())
mesh=scene.objects['Body'].evaluated_get(dep).data
p=np.empty((len(mesh.vertices),3),np.float32)
mesh.vertices.foreach_get('co',p.ravel())
demand(array_hash(p)==hashes[scene['version']],'pose')
t=np.empty(len(mesh.loops),np.int32)
mesh.loops.foreach_get('vertex_index',t)
t=t.reshape(-1,3)
demand(array_hash(t)=='ebccaf1cb927e91ae72dda80d6d91b5acf8b78a3bca3b9b31c4b668a32a6a603','topology')
# All skin in the orbit and the occluding facial surface up to the rear
# cranium. Rays stop at the first surface of the unaltered globe.
vid,remap=np.unique(t[(p[:,2]>1.46)[t].any(axis=1)],return_inverse=True)
faces=remap.reshape(-1,3).tolist()
eyes={i:BVHTree.FromObject(scene.objects['Eye.'+i],dep) for i in ['R','L']}

def sample(v,side,skin):
    view=views[v]
    c=Vector(view['center_mm'])
    u,w,n=map(Vector,view['uvw'])
    ge=eyes[side]
    if v=='art_head':
        ctr,sign=(135.65,-1.) if side=='R' else (213.35,1.)
        xs=ctr+sign*np.arange(-4.,26.,.125)
        ymin,ymax,dh=146.,172.,.75
        base=(c+n*view['d_mm'])*.001
        def ray(x,y):
            return base,((u*(x-174.5)-w*(y-161.))*(view['width_mm']/400.)-n*view['d_mm']).normalized()
        # The equivalent scale is in reference pixels in this view.
        unit=1.
        offsets=[8,16]
    else:
        ctr,sign=0.,1.
        lo,hi={'outer':(110,290),'outerq':(132,307),'outerside':(240,321)}[v]
        xs=np.arange(lo,hi+.5,.5)
        ymin,ymax,dh=192.,325.,5.
        base=c+n*245.
        unit=view['width_mm']/view['n']
        def ray(x,y):
            return (base+unit*(u*(x-272.)-w*(y-272.)))*.001,-n
        offsets=[14,28]
    def visible(x,y):
        a,b=ray(x,y)
        d=ge.ray_cast(a,b,2.5)[3]
        if d is None:return False
        block=skin.ray_cast(a,b,2.5)[3]
        return block is None or d<block
    def refine(x,a,b):
        # a blocked, b open. Subpixel bisection localizes the upper rim.
        for _ in range(15):
            m=.5*(a+b)
            if visible(x,m):b=m
            else:a=m
        return .5*(a+b)
    y=np.full(len(xs),np.nan)
    lower=np.full(len(xs),np.nan)
    for i,x in enumerate(xs):
        for q in np.arange(ymin,ymax,dh):
            if visible(x,q):
                y[i]=refine(x,q-dh,q)
                if v=='art_head':
                    for k in np.arange(ymax,q-dh*.5,-dh):
                        if visible(x,k):
                            lower[i]=refine(x,k+dh,k)
                            break
                break
    # Direction of measurement follows increasing screen x, including at R.
    rows=[xs,(xs-ctr)*sign,y,lower]
    label='px' if v=='art_head' else 'mm'
    for off in offsets:
        h=xs[off]-xs[0]
        slope=np.full_like(y,np.nan)
        curve=np.full_like(y,np.nan)
        slope[off:-off]=(y[2*off:]-y[:-2*off])/(2.*h)
        curve[off:-off]=(y[2*off:]+y[:-2*off]-2.*y[off:-off])/(h*h*unit)/(1+slope[off:-off]**2)**1.5
        rows.extend((np.arctan(slope)*180/np.pi,curve))
    return np.column_stack(rows),label

tree=BVHTree.FromPolygons(p[vid].tolist(),faces,all_triangles=True)
rows=[]
for v,s in [('art_head','R'),('art_head','L'),('outer','R'),('outerq','R'),('outerside','R')]:
    a,unit=sample(v,s,tree)
    for q in a:
        rows.append([v,s,unit]+[f'{n:.6f}' for n in q])
with cfg.output.open('x') as stream:
    w=csv.writer(stream,lineterminator='\n')
    w.writerow(['view','anatomical','curvature_scale','x_px','x_temporal_or_x_px','upper_v_px','lower_v_art_only_px',
                'theta_1_deg','curvature_1','theta_2_deg','curvature_2'])
    w.writerows(rows)
print('Measured',scene['version'],len(rows),flush=True)


if cfg.render:
    cfg.render.mkdir(parents=True,exist_ok=False)
    sys.dont_write_bytecode=True
    sys.path.insert(0,str(cfg.shared))
    import studio,lighting,uniform
    lighting.setup(scene)
    scene.cycles.samples=14
    scene.cycles.adaptive_min_samples=12
    scene.render.use_persistent_data=True
    mat=uniform.clay()
    for key,reverse in [('outerq',False),('outer',True),('outerside',True),('art_head',False)]:
        spec=views[key]
        bpy.context.view_layer.material_override=mat if reverse else None
        uniform.lighting(scene,reverse)
        camera=studio.cam_object(key,spec,scene.collection)
        studio.switchview(scene,camera,key,spec)
        bpy.context.view_layer.update()
        filename=('cm-' if reverse else 's-')+key+'.png'
        scene.render.filepath=str((cfg.render/filename).resolve())
        bpy.ops.render.render(write_still=True)
