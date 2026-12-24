"""Verify two poses, geometry and untouched regions of the saved DV01-07.

Start Blender with the new F01 source. Arguments after -- are the original
DV01-06 source file, alar-layer.npz and an unused output JSON filename.
"""
import hashlib
import json
from itertools import combinations
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree


def demand(condition,what):
    if not condition:
        raise ValueError('F01 alar verification failed: '+what)


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def raw(a):
    return hashlib.sha256(np.ascontiguousarray(a)).hexdigest()


def read(items,key,width=1,dtype=np.int32):
    a=np.empty(len(items)*width,dtype)
    items.foreach_get(key,a)
    return a if width==1 else a.reshape(-1,width)


def geometry(q,t):
    a,b,c=q[t].astype(float).transpose(1,0,2)
    n=np.cross(b-a,c-a)
    s=np.linalg.norm(n,axis=1)
    demand(np.all(s>0),'degenerate triangle')
    return n/s[:,None],s*5.e5


def collect(rev):
    scene=bpy.context.scene
    demand(scene['person']=='F01' and scene['version']==rev,'source identity')
    demand(not bpy.data.libraries,'external library')
    after=rev=='DV01-07'
    result={}
    for frame in (1,2):
        scene.frame_set(frame)
        dep=bpy.context.evaluated_depsgraph_get()
        inventory,tree,hits={},{},{}
        for ob in scene.objects:
            if ob.type!='MESH':continue
            demand(np.array_equal(np.asarray(ob.matrix_world),np.eye(4)),'object transform')
            me=ob.evaluated_get(dep).data
            q=read(me.vertices,'co',3,np.float32)
            t=read(me.loops,'vertex_index').reshape(-1,3)
            if after:
                b=BVHTree.FromObject(ob,dep)
                tree[ob.name]=b
                pairs=np.asarray(b.overlap(b),np.int32).reshape(-1,2)
                if len(pairs):
                    a,c=t[pairs[:,0]],t[pairs[:,1]]
                    pairs=pairs[~np.any(a[:,:,None]==c[:,None,:],axis=(1,2))]
                hits[ob.name]=len(pairs)
            if ob.name=='Body':
                fix=np.ones(len(q),bool)
                fix[ids]=False
                fi=np.flatnonzero(~fix[t].all(axis=1))
                ring=np.unique(t[fi])
                demand(np.array_equal(record['face_ids'],fi),'surface map')
                demand(np.array_equal(record['ring_fixed'],ring[fix[ring]]),'selection boundary')
                selected=q[ids]
                full_sha=raw(q)
                demand(np.array_equal(selected,expected if after else initial),'selected positions')
                n,s=geometry(q,t[fi])
                q=q[fix]
            item=dict(xyz=raw(q),triangles=raw(t),slots=[m.name for m in me.materials],
                      material_ids=raw(read(me.polygons,'material_index')),
                      smooth=raw(read(me.polygons,'use_smooth',1,np.bool_)))
            if 'NeutralTone' in me.attributes:
                item['tone']=raw(read(me.attributes['NeutralTone'].data,'value',1,np.float32))
            inventory[ob.name]=item
        demand(set(inventory)=={'Body','Eye.L','Eye.R','Bra','Briefs'},'object set')
        for u,v in combinations(sorted(tree),2):
            hits[u+' / '+v]=len(tree[u].overlap(tree[v]))
        demand(not any(hits.values()),'intersection')
        result[frame]=(inventory,full_sha,n,s,hits)
        tree.clear()
    return result


prev,layer,out=map(Path,sys.argv[sys.argv.index('--')+1:])
current=Path(bpy.data.filepath)
start=sha(current)
prior=sha(prev)
demand(prior=='83c72c654f61763f8d2af10742f1bf9755082bfa041f73c5362e54c47fd001ad','prior file')
record=np.load(layer,allow_pickle=False)
ids,base,delta=(record[k] for k in ('ids','base','delta'))
demand(raw(delta)=='87ea8162b6c70dbb62512fc537304c7be12d3311233a89ef66cff5b07cffb45f','offsets')
demand(np.all(np.diff(ids)>0) and np.all(delta[:,2]==0),'order or height')
initial=(base*.001).astype(np.float32)
expected=((base+delta)*.001).astype(np.float32)
now=collect('DV01-07')
bpy.ops.wm.open_mainfile(filepath=str(prev.resolve()),load_ui=False,use_scripts=False)
before=collect('DV01-06')
frames={}
for key in (1,2):
    f0,body0,n0,a0,_=before[key]
    f1,body1,n1,a1,hits=now[key]
    demand(f0==f1,'outside region, faces, materials or tones')
    cosine=np.sum(n0*n1,axis=1)
    demand(cosine.min()>0,'reversed triangle')
    frames[key]=dict(before_body_sha256=body0,after_body_sha256=body1,
                     moved=int(np.any(initial!=expected,axis=1).sum()),
                     unchanged_Z=bool(np.array_equal(initial[:,2],expected[:,2])),
                     max_rounding_mm=float(np.abs((expected.astype(float)-initial)*1000.-delta).max()),
                     minimum_normal_dot=float(cosine.min()),area_ratio=[float((a1/a0).min()),float((a1/a0).max())],
                     intersections_excluding_shared_vertices=hits,fixed_region_sha256=f1)
demand(start==sha(current) and prior==sha(prev),'source modification')
result=dict(person='F01',revision='DV01-07',source_sha256=start,prior_sha256=prior,
            layer_sha256=sha(layer),selected=len(ids),triangles=len(record['face_ids']),
            fixed_boundary=len(record['ring_fixed']),both_poses_match_saved_layer=True,
            unchanged_other_surfaces_and_material_assignments=True,frames=frames)
with out.open('x') as f:
    f.write(json.dumps(result,indent=2)+'\n')
print('F01 DV01-07 checked',len(ids),'selected vertices in both poses',flush=True)
