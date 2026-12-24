"""Local CP8 check in Blender. Mesh vertices and triangle centroids give
distance samples, not a continuous minimum or a motion/contact simulation.
The shared external inspection is authoritative for complete intersection tests.
"""
import json
from pathlib import Path
import sys
import numpy as np
import bpy
from mathutils.bvhtree import BVHTree
from mathutils import Vector


def coords(me):
    p=np.empty((len(me.vertices),3),'f4')
    me.vertices.foreach_get('co',p.ravel())
    t=np.empty((len(me.polygons),3),'i4')
    me.loops.foreach_get('vertex_index',t.ravel())
    return p,t


def tree(p,t):
    ids,inv=np.unique(t.ravel(),return_inverse=True)
    return BVHTree.FromPolygons(p[ids].tolist(),inv.reshape(t.shape).tolist(),all_triangles=True)


def local_pair(body,item,name):
    p,t=body
    q,s=item
    # A generous box around each complete accessory. A triangle crossing
    # that box is included even when all three vertices are beyond it.
    low=q.min(0)-.026
    high=q.max(0)+.026
    keep=np.ones(len(t),bool)
    for axis in range(3):
        u=p[:,axis][t]
        keep&=(u.min(1)<=high[axis])&(u.max(1)>=low[axis])
    body_tree=tree(p,t[keep])
    item_tree=tree(q,s)
    inter=body_tree.overlap(item_tree)
    samples=np.vstack((q,q[s].mean(1)))
    nearest=np.fromiter((body_tree.find_nearest(Vector(i))[3]*1000. for i in samples),
                        dtype=float,count=len(samples))
    j=int(nearest.argmin())
    sectors={}
    if name.startswith('Eye.'):
        # Only the anterior corneal side. The global closest site can be
        # deep in the orbit, so report six further fixed sampling windows.
        x,y,z=samples.T.astype(float)*1000.
        z=z-(.21 if name.endswith('.L') else 0.)
        x=np.abs(x)-(.36 if name.endswith('.L') else 0.)
        for where,x0 in [('inner',23.),('central',35.),('outer',48.)]:
            for edge,z0,z1 in [('upper',1586.,1592.),('lower',1567.,1571.)]:
                k=(np.abs(x-x0)<2.)&(z>=z0)&(z<z1)&(y>113.)
                if not k.any():
                    raise ValueError('Missing eye sample')
                sectors[where+'_'+edge]=dict(x_mid=x0,z_range=[z0,z1],n=int(k.sum()),
                    min_median_mm=np.quantile(nearest[k],[0.,.5]).round(7).tolist())
    return dict(vertices=len(q),centroids=len(s),anterior=sectors,sample_quantile_mm=np.quantile(
                nearest,[0.,.01,.5,.99,1.]).round(7).tolist(),
                at_mm=(samples[j].astype(float)*1000.).round(6).tolist(),
                overlap_candidates=len(inter),self_candidates=len(item_tree.overlap(item_tree)))


def run(path):
    scene=bpy.context.scene
    data={'version':scene['version'],'frames':{},
          'samples':'Accessory vertices and triangle centroids vs nearby body triangles, mm.',
          'quantile':[0,.01,.5,.99,1],
          'scope':'Neutral open eye and two static poses. No dynamic contact inference.'}
    for frame in (1,2):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        graph=bpy.context.evaluated_depsgraph_get()
        def parts(name):
            obj=scene.objects[name]
            if obj.hide_render or any(v!=1. for v in obj.scale):
                raise ValueError(name)
            return coords(obj.evaluated_get(graph).data)
        body=parts('Body')
        result={}
        for name in ('Eye.R','Eye.L','Bra','Briefs'):
            result[name]=local_pair(body,parts(name),name)
            print(frame,name,result[name]['sample_quantile_mm'],flush=True)
        data['frames'][str(frame)]=result
    path.write_text(json.dumps(data,indent=2)+'\n')
    if any(v['overlap_candidates'] or v['self_candidates'] for row in data['frames'].values()
           for v in row.values()):
        raise RuntimeError('BVH candidates need independent geometric resolution')


if __name__=='__main__':
    run(Path(sys.argv[sys.argv.index('--')+1]))
