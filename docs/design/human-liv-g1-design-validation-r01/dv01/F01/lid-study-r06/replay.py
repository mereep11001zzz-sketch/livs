"""Apply an F01 lid layer in memory only. No blend is written."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import sys

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np

sys.dont_write_bytecode = True
home = Path(__file__).resolve().parent
sys.path.insert(0, str(home))
from layer import BASE, CAMERA, array_hash, demand, digest

parser = argparse.ArgumentParser()
parser.add_argument('variant', choices=['base','B','C','D'])
parser.add_argument('destination', type=Path)
parser.add_argument('--render', nargs='+', choices=['s-art_head','cm-outer','s-outerq','cm-outerside'])
cfg = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
out = cfg.destination.resolve()
out.mkdir(parents=True,exist_ok=False)
source = Path(bpy.data.filepath)
f01 = source.parent
cameras = f01/'r04/cameras.json'
demand(digest(source)==BASE,'wrong source')
demand(digest(cameras)==CAMERA,'wrong camera')
scene = bpy.context.scene
demand(scene['person']=='F01' and scene['version']=='DV01-05','wrong revision')
scene.frame_set(1)
body = scene.objects['Body']


def xyz(vertices):
    a = np.empty((len(vertices),3),np.float32)
    vertices.foreach_get('co',a.ravel())
    return a


def faces(mesh):
    t = np.empty(len(mesh.loops),np.int32)
    mesh.loops.foreach_get('vertex_index',t)
    return t.reshape(-1,3)


def region():
    m = body.data
    t = faces(m)
    demand(array_hash(t)=='ebccaf1cb927e91ae72dda80d6d91b5acf8b78a3bca3b9b31c4b668a32a6a603','topology')
    expected = ['84e86f4c8999b2154d685f20ccc18d603d9c9da6a892ffe8c3b5eb49ce65d9b9',
                '4177ba338e38801d9aadd108353ddfce15d33c79528ec0a3632e14958264f0d2']
    for key,sha in zip(('Standing','A'),expected):
        demand(array_hash(xyz(m.shape_keys.key_blocks[key].data))==sha,key)
    folder = home/('C' if cfg.variant=='base' else cfg.variant)
    record = json.loads((folder/'layer.json').read_text())
    demand(record['layer_sha256']==digest(home/'layer.py'),'layer generator')
    if cfg.variant=='D':
        demand(record['refine_sha256']==digest(home/'refine.py'),'support correction')
    demand(record['delta_archive_sha256']==digest(folder/'delta.npz'),'changed layer archive')
    a = np.load(folder/'delta.npz',allow_pickle=False)
    ix,rest,move = a['ids'],a['base'],a['delta']
    demand(array_hash(move)==record['delta_mm_sha256'],'delta')
    demand(np.all(np.diff(ix)>0) and ix[0]>=0 and ix[-1]<len(m.vertices),'vertex IDs')
    demand(np.isfinite(move).all() and (move[:,0]==0).all(),'XYZ')
    demand(np.abs(xyz(m.vertices)[ix].astype(float)*1000.-rest).max()<.0002,'base positions')
    fixed = np.ones(len(m.vertices),bool)
    fixed[ix] = False
    fi = np.flatnonzero(~fixed[t].all(axis=1))
    ring = np.unique(t[fi])
    demand(np.array_equal(fi,a['face_ids']),'face map')
    demand(np.array_equal(ring[fixed[ring]],a['ring_fixed']),'boundary')
    return ix,fi,fixed,t,move


ids,face_ids,fixed,t,deltas = region()


def unaffected():
    result = {}
    for frame in (1,2):
        scene.frame_set(frame)
        nodes = bpy.context.evaluated_depsgraph_get()
        checks = {}
        for obj in scene.objects:
            if obj.type!='MESH':
                continue
            mesh = obj.evaluated_get(nodes).data
            p = xyz(mesh.vertices)
            if obj.name=='Body':
                p=p[fixed]
            mat = np.empty(len(mesh.polygons),np.int32)
            mesh.polygons.foreach_get('material_index',mat)
            checks[obj.name] = [array_hash(p),array_hash(faces(mesh)),array_hash(mat)]
            if 'NeutralTone' in mesh.attributes:
                value = np.empty(len(mesh.attributes['NeutralTone'].data),np.float32)
                mesh.attributes['NeutralTone'].data.foreach_get('value',value)
                checks[obj.name].append(array_hash(value))
        result[str(frame)]=checks
    return result


def normals(p):
    a,b,c=(p[t[face_ids]]*1000.).transpose(1,0,2)
    n=np.cross(b-a,c-a)
    length=np.linalg.norm(n,axis=1)
    return n/length[:,None],length*.5


def apply():
    scene.frame_set(1)
    mesh=body.data
    targets=[mesh.vertices]+[mesh.shape_keys.key_blocks[key].data for key in ('Standing','A')]
    all_positions=[xyz(v) for v in targets]
    before=all_positions[0].copy()
    if cfg.variant!='base':
        for vertices,p in zip(targets,all_positions):
            p[ids]=p[ids]+deltas*.001
            vertices.foreach_set('co',p.ravel())
        mesh.update()
        body.update_tag(refresh={'DATA'})
        bpy.context.view_layer.update()
    for vertices,p in zip(targets,all_positions):
        demand(np.array_equal(xyz(vertices),p),'update mismatch')
    n0,a0=normals(before)
    n1,a1=normals(all_positions[0])
    cs=(n0*n1).sum(axis=1)
    demand((cs>0).all(),'normal reversal')
    return dict(moved=int(np.sum((before!=all_positions[0]).any(axis=1))),
                faces_checked=int(len(face_ids)),min_normal_dot=float(cs.min()),
                triangle_area_ratio=[float((a1/a0).min()),float((a1/a0).max())],
                edited_xyz_sha256=array_hash(all_positions[0]))


def intersections(frame):
    scene.frame_set(frame)
    nodes=bpy.context.evaluated_depsgraph_get()
    p=xyz(body.evaluated_get(nodes).data.vertices)
    vid,remap=np.unique(t[face_ids],return_inverse=True)
    local=BVHTree.FromPolygons(p[vid].tolist(),remap.reshape(-1,3).tolist(),all_triangles=True)
    result={}
    for obj in scene.objects:
        if obj.type!='MESH':
            continue
        full=BVHTree.FromObject(obj,nodes)
        pairs=np.array(local.overlap(full),np.int32).reshape(-1,2)
        if len(pairs) and obj.name=='Body':
            a,b=t[face_ids[pairs[:,0]]],t[pairs[:,1]]
            adjacent=np.any(a[:,:,None]==b[:,None,:],axis=(1,2))
            pairs=pairs[~adjacent]
        result[obj.name]=len(pairs)
        demand(not len(pairs),'intersection '+obj.name)
    return result


base_check=unaffected()
metrics=apply()
demand(unaffected()==base_check,'changed geometry or material beyond the selected region')
metrics.update(fixed_geometry_topology_and_materials_sha256=base_check,
               intersections={str(frame):intersections(frame) for frame in (1,2)},
               source_sha256=digest(source),variant=cfg.variant,cameras_sha256=digest(cameras))
(out/'geometry.json').write_text(json.dumps(metrics,indent=2)+'\n')
print('Geometry',metrics['variant'],metrics['moved'],metrics['intersections'],flush=True)
scene.frame_set(1)
sys.argv=['contours.py','--',str(out/'contours.json'),str(cameras)]
runpy.run_path(str(f01/'contours.py'))
runpy.run_path(str(home/'probe.py'),init_globals={'destination':out,'cameras':cameras})
if cfg.render:
    sys.path.insert(0,str(f01.parent/'shared'))
    import studio,lighting,uniform
    lighting.setup(scene)
    scene.cycles.samples=12 if cfg.variant=='B' else 14
    scene.cycles.adaptive_min_samples=12
    scene.render.use_persistent_data=True
    views=json.loads((home/'views.json').read_text())
    mat=uniform.clay()
    for name in cfg.render:
        mode,key=name.split('-',1)
        spec=views[key]
        bpy.context.view_layer.material_override=mat if mode.startswith('c') else None
        uniform.lighting(scene,mode.endswith('m'))
        cam=studio.cam_object(key,spec,scene.collection)
        studio.switchview(scene,cam,key,spec)
        bpy.context.view_layer.update()
        scene.render.filepath=str(out/(name+'.png'))
        bpy.ops.render.render(write_still=True)
demand(digest(source)==BASE,'source changed')
