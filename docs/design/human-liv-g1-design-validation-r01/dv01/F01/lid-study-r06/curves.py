"""Sample projected upper-lid silhouette using the archived DV01-05 blend.
Run with Blender -P on a fresh copy in memory; never write the input.
Orthographic columns are in the original 544-px close-up frame. Perspective
positions are in the original registered 400-px comparison frame (not mm).
"""
from pathlib import Path
import argparse
import csv
import json
import sys
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np
home=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(home))
from layer import digest, array_hash, demand, BASE, CAMERA

ap=argparse.ArgumentParser()
ap.add_argument('out',type=Path)
ap.add_argument('variants',nargs='+')
cfg=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
src=Path(bpy.data.filepath)
demand(digest(src)==BASE,'wrong source')
demand(digest(src.parent/'r04/cameras.json')==CAMERA,'wrong camera')
cfg.out.mkdir(parents=True,exist_ok=True)
scene=bpy.context.scene
scene.frame_set(1)
dep=bpy.context.evaluated_depsgraph_get()
views=json.loads((home/'views.json').read_text())
mesh=scene.objects['Body'].evaluated_get(dep).data
p=np.empty((len(mesh.vertices),3),np.float32)
mesh.vertices.foreach_get('co',p.ravel())
demand(array_hash(p)=='84e86f4c8999b2154d685f20ccc18d603d9c9da6a892ffe8c3b5eb49ce65d9b9','pose')
t=np.empty(len(mesh.loops),np.int32)
mesh.loops.foreach_get('vertex_index',t)
t=t.reshape(-1,3)
demand(array_hash(t)=='ebccaf1cb927e91ae72dda80d6d91b5acf8b78a3bca3b9b31c4b668a32a6a603','topology')
# All skin in the orbit and the occluding facial surface up to the rear
# cranium. Rays stop at the first surface of the unaltered globe.
vid,remap=np.unique(t[(p[:,2]>.146e1)[t].any(axis=1)],return_inverse=True)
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

for variant in cfg.variants:
    current=p.copy()
    if variant!='base':
        folder=home/variant
        record=json.loads((folder/'layer.json').read_text())
        demand(record['source_sha256']==BASE and record['delta_archive_sha256']==digest(folder/'delta.npz'),'wrong delta')
        data=np.load(folder/'delta.npz',allow_pickle=False)
        current[data['ids']]+=data['delta']*.001
    tree=BVHTree.FromPolygons(current[vid].tolist(),faces,all_triangles=True)
    rows=[]
    for v,s in [('art_head','R'),('art_head','L'),('outer','R'),('outerq','R'),('outerside','R')]:
        a,unit=sample(v,s,tree)
        for q in a:rows.append([v,s,unit]+[f'{n:.6f}' for n in q])
    with (cfg.out/(variant+'-curves.csv')).open('x') as stream:
        w=csv.writer(stream,lineterminator='\n')
        w.writerow(['view','anatomical','curvature_scale','x_px','x_temporal_or_x_px','upper_v_px','lower_v_art_only_px',
                     'theta_1_deg','curvature_1','theta_2_deg','curvature_2'])
        w.writerows(rows)
    print('Measured',variant,len(rows),flush=True)
demand(digest(src)==BASE,'source changed')
