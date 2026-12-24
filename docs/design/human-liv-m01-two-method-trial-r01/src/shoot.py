"""Render immutable originals with identical framing, material and light."""
from pathlib import Path
import argparse
import sys,time
import bpy
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from studio import SPEC,CAM,CONFIG,open_model,material,studio,lamps,mode,digest,save,calibrate
R09='2ee0a2725a3b37f94d2e2d14ad9e36f13824e868e706180c99161ad9d0195e08'


def expose(src,dst,views,pixels=None,samples=None,zero=False):
    target=src.resolve(strict=True)
    sha=digest(target)
    scene=open_model(target)
    if sha==R09:
        assert scene['dv_person']=='M01' and scene['dv_revision']=='r09'
        # Comparator is read only. Reset scene lighting and optics in memory.
        studio(scene)
        for o in scene.objects:
            if o.type=='MESH':
                o.hide_render=o.name not in ('Body','Eye.R','Eye.L')
    else:
        assert scene['capture_sha256']==digest(CONFIG)
        assert scene['method'] in ('A','B')
        if zero:
            obj=scene.objects['A.Rails' if scene['method']=='A' else 'Skin']
            obj.data.shape_keys.key_blocks['Review adjustments'].value=0.
    scene.frame_set(1)
    scene.render.use_persistent_data=True
    bpy.context.view_layer.material_override=material()
    errors=calibrate(scene)
    dst.mkdir(exist_ok=True,parents=True)
    for key in views:
        name=key.removeprefix('reverse_')
        flip=key!=name
        lamps(scene,flip)
        n=pixels or CAM[name]['n']
        count=samples or (SPEC['samples']['diagnostic'] if flip else None)
        mode(scene,name,n,count)
        photo=dst/(key+'.png')
        receipt=photo.with_suffix('.json')
        common=dict(view=key,configuration=digest(CONFIG),model=sha,base_override=zero,
                    n=n,samples=scene.cycles.samples,seed=scene.cycles.seed,engine='Cycles CPU',
                    reprojection_max_px=errors[name]['max_error_px'],blender=bpy.app.version_string)
        if receipt.exists() and photo.exists():
            import json
            old=json.loads(receipt.read_text())
            assert all(old[k]==v for k,v in common.items()) and old['image']==digest(photo)
            continue
        if receipt.exists() or photo.exists():
            raise FileExistsError(photo)
        scene.render.filepath=str(photo.resolve())
        start=time.monotonic()
        bpy.ops.render.render(write_still=True)
        elapsed=round(time.monotonic()-start,3)
        save(receipt,dict(**common,elapsed_s=elapsed,image=digest(photo),bytes=photo.stat().st_size))
        print('DONE',key,n,scene.cycles.samples,elapsed,flush=True)
    assert digest(target)==sha


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('src',type=Path)
    ap.add_argument('dst',type=Path)
    ap.add_argument('--views',nargs='+',default=list(CAM)+['reverse_art_head','reverse_head_q35'])
    ap.add_argument('--pixels',type=int)
    ap.add_argument('--samples',type=int)
    ap.add_argument('--zero',action='store_true')
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    expose(a.src,a.dst,a.views,a.pixels,a.samples,a.zero)
