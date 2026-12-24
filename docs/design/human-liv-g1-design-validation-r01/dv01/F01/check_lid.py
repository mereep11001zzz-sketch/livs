"""Compare DV01-06 with DV01-05 in a read-only Blender 4.3.2 process.

Load DV01-06 on the Blender command line. Supply the published DV01-05
source.blend, the DV01-06 lid-layer.npz and a new JSON output after --.
"""
import hashlib
from itertools import combinations
import json
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def raw(data):
    return hashlib.sha256(np.ascontiguousarray(data)).hexdigest()


def demand(ok,key):
    if not ok:
        raise ValueError('F01 lid check failed: '+key)


def array(values,prop,size=1,dtype=np.int32):
    a=np.empty(len(values)*size,dtype=dtype)
    values.foreach_get(prop,a)
    return a


prior,layer,out=map(Path,sys.argv[sys.argv.index('--')+1:])
current=Path(bpy.data.filepath)
current_hash=sha(current)
prior_hash=sha(prior)
demand(prior_hash=='aa6bf3b298eee6bb15338a3697643ee256fc9a269082730b499a3f59bab2bd74','wrong prior')
record=np.load(layer,allow_pickle=False)
ids,rest,delta=(record[x] for x in ('ids','base','delta'))
demand(raw(delta)=='027994efbc4eeff044a0f44d7f20b14c125c936ace68447bc0f2ec0b02dc1b48','wrong layer')
demand(np.all(np.diff(ids)>0) and np.max(np.abs(delta[:,0]))==0,'offset order')


def collect(revision):
    scene=bpy.context.scene
    demand((scene['person'],scene['version'])==('F01',revision),'wrong version')
    demand(not bpy.data.libraries,'external library')
    check={}
    geometry={}
    for frame in (1,2):
        scene.frame_set(frame)
        deps=bpy.context.evaluated_depsgraph_get()
        samples={}
        for ob in scene.objects:
            if ob.type!='MESH':
                continue
            me=ob.evaluated_get(deps).data
            demand(np.array_equal(np.asarray(ob.matrix_world),np.eye(4)),'object transform')
            p=array(me.vertices,'co',3,np.float32).reshape(-1,3)
            t=array(me.loops,'vertex_index').reshape(-1,3)
            if ob.name=='Body':
                fixed=np.ones(len(p),bool)
                fixed[ids]=False
                fi=np.flatnonzero(~fixed[t].all(axis=1))
                ring=np.unique(t[fi])
                demand(np.array_equal(fi,record['face_ids']),'face map')
                demand(np.array_equal(ring[fixed[ring]],record['ring_fixed']),'fixed boundary')
                geometry[frame]=(p[ids].copy(),p[t[fi]].astype(float)*1000.)
                p=p[fixed]
            match={'xyz_outside_selection':raw(p),'faces':raw(t),
                   'assignment':raw(array(me.polygons,'material_index')),
                   'slots':[m.name for m in me.materials]}
            if 'NeutralTone' in me.attributes:
                match['tone']=raw(array(me.attributes['NeutralTone'].data,'value',1,np.float32))
            samples[ob.name]=match
        demand(set(samples)=={'Body','Eye.R','Eye.L','Bra','Briefs'},'mesh set')
        check[frame]=samples
    return check,geometry


def normals(tris):
    a,b,c=tris.transpose(1,0,2)
    n=np.cross(b-a,c-a)
    size=np.linalg.norm(n,axis=1)
    demand((size>0).all(),'degenerate triangle')
    return n/size[:,None],size*.5


def intersections(frame):
    scene=bpy.context.scene
    scene.frame_set(frame)
    deps=bpy.context.evaluated_depsgraph_get()
    hit={}
    tree={}
    for ob in scene.objects:
        if ob.type!='MESH':
            continue
        t=array(ob.evaluated_get(deps).data.loops,'vertex_index').reshape(-1,3)
        b=BVHTree.FromObject(ob,deps)
        tree[ob.name]=b
        pairs=np.asarray(b.overlap(b),np.int32).reshape(-1,2)
        if len(pairs):
            a,c=t[pairs[:,0]],t[pairs[:,1]]
            pairs=pairs[~np.any(a[:,:,None]==c[:,None,:],axis=(1,2))]
        hit[ob.name]=len(pairs)
    for a,b in combinations(sorted(tree),2):
        hit[a+' / '+b]=len(tree[a].overlap(tree[b]))
    demand(not any(hit.values()),'intersection')
    return hit


hashes,after=collect('DV01-06')
hits={f:intersections(f) for f in (1,2)}
bpy.ops.wm.open_mainfile(filepath=str(prior.resolve()),load_ui=False,use_scripts=False)
old_hashes,before=collect('DV01-05')
demand(hashes==old_hashes,'outside positions, topology, material slots or tone')
report={}
for frame in (1,2):
    p,a=before[frame]
    q,b=after[frame]
    expected=((rest+delta)*.001).astype(np.float32)
    demand(np.array_equal(p,(rest*.001).astype(np.float32)),'reference shape')
    demand(np.array_equal(q,expected),'edit differs from D support')
    n0,s0=normals(a)
    n1,s1=normals(b)
    cs=np.sum(n0*n1,axis=1)
    demand((cs>0).all(),'turned face')
    report[frame]=dict(selected=len(ids),moved_after_float32=int(np.count_nonzero((p!=q).any(axis=1))),
                       fixed_geometry_topology_materials_equal=True,
                       fixed_hashes=hashes[frame],changed_region_as_designed=True,
                       unchanged_lateral_coordinate=bool(np.array_equal(p[:,0],q[:,0])),
                       vertices_unchanged_on_selected_face_boundary=len(record['ring_fixed']),
                       max_offset_rounding_mm=float(np.abs((q.astype(float)-p)*1000.-delta).max()),
                       triangles=len(a),minimum_normal_dot=float(cs.min()),
                       triangle_area_ratio=[float((s1/s0).min()),float((s1/s0).max())],
                       intersections_excluding_shared_vertices=hits[frame])
demand(sha(prior)==prior_hash and sha(current)==current_hash,'source changed')
result=dict(person='F01',revision='DV01-06',source_sha256=current_hash,
            prior_sha256=prior_hash,layer_sha256=sha(layer),frames=report)
with out.open('x') as f:
    f.write(json.dumps(result,indent=2)+'\n')
print('Verified two poses. Offset rounding in mm:',[report[f]['max_offset_rounding_mm'] for f in (1,2)])
