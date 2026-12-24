"""Supervised creation and independent Blender readback of the S01 ground truth."""
from pathlib import Path as P
import sys
import hashlib
import json
import bpy
import math

ROOT=P(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'inputs/form')]
from seed_shape import generate
from capture import collect,canonical,scene_setup,render,SETTINGS

def create(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    base,final,triangles,region=generate()
    data=bpy.data.meshes.new('Continuous loft')
    data.from_pydata([tuple(x*.001 for x in p) for p in base],[],triangles)
    assert not data.validate()
    data.update()
    obj=bpy.data.objects.new('S01 | Folded pod',data)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active=obj
    obj.select_set(True)
    obj.shape_key_add(name='Loft and flutes')
    depression=obj.shape_key_add(name='Local basin')
    for pt,v in zip(depression.data,final,strict=True):
        pt.co=tuple(x*.001 for x in v)
    depression.value=1
    for label,ids in [('Basin footprint',region),('Collar',[i for i,p in enumerate(base) if 96<=p[2]<=115])]:
        group=obj.vertex_groups.new(name=label)
        group.add(ids,1.,'REPLACE')
    obj['recipe_sha256']=hashlib.sha256((ROOT/'judge/form/recipe.json').read_bytes()).hexdigest()
    scene=scene_setup(obj,SETTINGS)
    bpy.context.view_layer.update()
    pts,faces,sources=collect()
    print('CREATE',sources,'localized vertices',len(region),hashlib.sha256(canonical(pts,faces)).hexdigest())
    scene.render.filepath='//renders/'
    scene.render.use_file_extension=True
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path/'s01.blend'),compress=True)

def readback(path):
    pts,faces,objects=collect()
    base,expected,tris,region=generate()
    assert len(objects)==1 and faces==tris
    error=max(math.dist(a,b) for a,b in zip(pts,expected,strict=True))
    assert error<.00005
    obj=bpy.data.objects[objects[0][0]]
    key=obj.data.shape_keys.key_blocks['Local basin']
    assert key.value==1 and obj['recipe_sha256']==hashlib.sha256((ROOT/'judge/form/recipe.json').read_bytes()).hexdigest()
    key.value=0
    bpy.context.view_layer.update()
    raw,faces0,_=collect()
    assert faces0==faces and max(math.dist(a,b) for a,b in zip(raw,base,strict=True))<.00005
    touched=[i for i,(a,b) in enumerate(zip(raw,pts)) if math.dist(a,b)>.0001]
    assert touched and not set(touched)-set(region)
    key.value=1
    bpy.context.view_layer.update()
    restored=canonical(*collect()[:2])
    assert restored==canonical(pts,faces)
    (path/'mesh.json').write_bytes(restored)
    summary=dict(blender=bpy.app.version_string,actual_objects=objects,vertices_in_group=len(region),
        moved_over_0_0001_mm=len(touched),outside_moved=0,max_recipe_error_mm=error,
        recipe_sha256=obj['recipe_sha256'],mesh_sha256=hashlib.sha256(restored).hexdigest(),
        round_trip_key=True,blend_sha256=hashlib.sha256(P(bpy.data.filepath).read_bytes()).hexdigest())
    (path/'readback.json').write_text(json.dumps(summary,indent=2)+'\n')
    print('READBACK',summary,flush=True)
    bpy.ops.export_scene.gltf(filepath=str(path/'s01.glb'),export_format='GLB',use_selection=False,
      export_cameras=False,export_lights=False,export_morph=True,export_yup=True)

def show(path,mode):
    mesh=json.loads((path/'mesh.json').read_text())
    hidden=json.loads((ROOT/'judge/form/hidden.json').read_text())
    cfg=dict(SETTINGS)
    cfg['views']={'front':SETTINGS['views']['front'],'dawn':hidden['dawn']} if mode=='preview' else hidden
    render(mesh['mm'],mesh['triangles'],cfg,path/mode)

action,dest=sys.argv[sys.argv.index('--')+1:]
dest=P(dest).resolve()
dest.mkdir(parents=True,exist_ok=True)
if action=='create':
    create(dest)
elif action=='reopen':
    readback(dest)
elif action in ('preview','hidden'):
    show(dest,action)
else:
    raise SystemExit('unknown job')
