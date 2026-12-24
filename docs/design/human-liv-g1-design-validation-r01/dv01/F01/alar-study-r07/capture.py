"""Frame-1 local trial, same source geometry and light, no file save."""
from pathlib import Path
import argparse,sys,json,hashlib
import bpy,numpy as np
from mathutils.bvhtree import BVHTree

ap=argparse.ArgumentParser()
ap.add_argument('f01',type=Path)
ap.add_argument('choices',nargs='+')
ap.add_argument('--views',nargs='+',default=['s-alar','cm-oblique'])
ap.add_argument('--samples',type=int,default=14)
cfg=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
home=Path(__file__).resolve().parent
f=cfg.f01.resolve()
src=Path(bpy.data.filepath)
sys.dont_write_bytecode=True
sys.path[:0]=[str(home),str(f.parent/'shared')]
import studio,uniform,lighting
from fold import SOURCE,CAMERA
sha=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
assert sha(src)==SOURCE
table=f/'r05/cameras.json'
assert sha(table)==CAMERA
c=json.loads(table.read_text())
s=bpy.context.scene
assert s['version']=='DV01-06'
s.frame_set(1)
m=s.objects['Body'].data
p=np.empty((len(m.vertices),3),np.float32)
m.vertices.foreach_get('co',p.ravel())
t=np.empty(len(m.loops),np.int32)
m.loops.foreach_get('vertex_index',t)
t=t.reshape(-1,3)
assert hashlib.sha256(p).hexdigest()=='ec5d8d4bf6b49fc95a4603ed25fe4a3ecaadc1b8c2384bbe64fa9fc9b39f26a0'
assert hashlib.sha256(t).hexdigest()=='ebccaf1cb927e91ae72dda80d6d91b5acf8b78a3bca3b9b31c4b668a32a6a603'
# Comparison uses the same viewpoint. The subframe increases focal length
# by four, then shifts down to centre original image row 620.
specs={'art_head':c['art_head'],
       'alar':dict(c['art_head'],width_mm=c['art_head']['width_mm']*.25,n=520,shift=[0.,-.48]),
       'oblique':dict(c['nose_q'],center_mm=[0.,140.,1536.],width_mm=86.,n=480),
       'front':dict(c['nose'],center_mm=[0.,140.,1536.],width_mm=82.,n=480),
       'side':dict(c['head_right'],center_mm=[0.,135.,1536.],width_mm=79.,n=480),
       'high':dict(c['head_q35'],center_mm=[0.,140.,1536.],width_mm=86.,n=480)}
if not (home/'views.json').exists():(home/'views.json').write_text(json.dumps(specs,ensure_ascii=False,indent=2)+'\n')
else:assert specs==json.loads((home/'views.json').read_text())
lighting.setup(s)
s.cycles.samples=cfg.samples
s.cycles.adaptive_min_samples=min(12,cfg.samples)
s.render.use_persistent_data=True
mat=uniform.clay()
cams={k:studio.cam_object(k,v,s.collection) for k,v in specs.items()}

def geometry(variant):
    q=p.copy()
    if variant!='base':
        data=np.load(home/variant/'delta.npz',allow_pickle=False)
        i=data['ids']
        assert np.array_equal(p[i],(data['base']*.001).astype(np.float32))
        q[i]=((data['base']+data['delta'])*.001).astype(np.float32)
        assert (p[i,2]==q[i,2]).all()
    for verts in (m.vertices,m.shape_keys.key_blocks['Standing'].data):
        verts.foreach_set('co',q.ravel())
    m.update()
    s.objects['Body'].update_tag(refresh={'DATA'})
    bpy.context.view_layer.update()
    actual=s.objects['Body'].evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    r=np.empty_like(p)
    actual.vertices.foreach_get('co',r.ravel())
    assert np.array_equal(q,r)
    if variant!='base':
        local=np.where((q[:,1]>.11)&(np.abs(q[:,0])<.04)&(q[:,2]>1.510)&(q[:,2]<1.57))[0]
        choose=np.zeros(len(p),bool);choose[local]=True
        fi=t[choose[t].any(axis=1)]
        v,remap=np.unique(fi,return_inverse=True)
        tree=BVHTree.FromPolygons(q[v].tolist(),remap.reshape(-1,3).tolist(),all_triangles=True)
        pairs=np.asarray(tree.overlap(tree),np.int32).reshape(-1,2)
        if len(pairs):
            a,b=fi[pairs[:,0]],fi[pairs[:,1]]
            pairs=pairs[~np.any(a[:,:,None]==b[:,None,:],axis=(1,2))]
        assert len(pairs)==0
    print('Trial',variant,'changed',int(np.count_nonzero((q!=p).any(axis=1))),flush=True)


for variant in cfg.choices:
    geometry(variant)
    for text in cfg.views:
        mode,k=text.split('-',1)
        photo=home/variant/(text+'.png')
        if photo.exists():raise FileExistsError(photo)
        bpy.context.view_layer.material_override=mat if mode.startswith('c') else None
        uniform.lighting(s,mode.endswith('m'))
        studio.switchview(s,cams[k],k,specs[k])
        bpy.context.view_layer.update()
        s.render.filepath=str(photo)
        bpy.ops.render.render(write_still=True)
assert sha(src)==SOURCE
