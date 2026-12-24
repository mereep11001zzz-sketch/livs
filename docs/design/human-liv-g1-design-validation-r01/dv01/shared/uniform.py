"""Matched relief inspection on a temporary read-back scene. Never rewrites the study."""
from pathlib import Path
import argparse
import sys

import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio import open_file, readj, objhash, switchview, writej
from lighting import LAMP

HEAD = ('art_head','head_q35','head_right','eye_q','nose_q','ear_rear_R')
CLOTHED = ('body_q','shoulder_R','2-shoulder_R','knee')


def clay():
    mat=bpy.data.materials.new('DV.SingleClay')
    mat.use_nodes=True
    bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value=(.44,.44,.44,1)
    bs.inputs['Roughness'].default_value=.72
    bs.inputs['IOR'].default_value=1.4
    return mat


def lighting(scene,reverse):
    # Geometry, camera, total light, area, spectrum, exposure and world are unchanged.
    result={}
    for nm,base,power,width in LAMP:
        lamp=scene.objects['DV.'+nm]
        assert lamp.data.type=='AREA'
        assert abs(lamp.data.energy-power)<.0001 and abs(lamp.data.size-width)<.0001
        p=Vector(base)
        if reverse:p.x*=-1
        lamp.location=p
        lamp.rotation_euler=(Vector((0,0,1.24))-p).to_track_quat('-Z','Y').to_euler()
        result[nm]=dict(position_m=list(p),watts=power,diameter_m=width)
    return result


def expose(src,dest,views,size,samples,modes):
    dest.mkdir(parents=True,exist_ok=True)
    scene=open_file(src/'study.blend')
    r=readj(src/'readback.json')
    c=readj(src/'cameras.json')
    assert objhash(src/'study.blend')==r['blend_sha256']
    assert objhash(src/'cameras.json')==r['cameras_sha256']
    mat=clay()
    scene.render.use_persistent_data=True
    if samples:
        scene.cycles.samples=samples
        scene.cycles.adaptive_min_samples=min(12,samples)
    for mode in modes:
        out=dest/mode
        out.mkdir(exist_ok=True)
        lamps=lighting(scene,mode!='saved')
        images={}
        body=mode=='clothed'
        bpy.context.view_layer.material_override=None if body else mat
        for k in CLOTHED if body else views:
            frame=2 if k.startswith('2-') else 1
            view=k[2:] if frame==2 else k
            assert view in c and frame in c[view]['frames']
            assert body or view in HEAD+('head_front','eyes','nose','ear_R')
            spec=c[view]
            scene.frame_set(frame)
            switchview(scene,scene.objects['DV.'+view],view,spec,size)
            bpy.context.view_layer.update()
            photo=out/(k+'.png')
            scene.render.filepath=str(photo)
            bpy.ops.render.render(write_still=True)
            images[k]=dict(filename=photo.name,n=size or spec['n'],frame=frame,camera=view,
                           sha256=objhash(photo))
            print('UNIFORM',mode,k,images[k]['sha256'],flush=True)
        writej(out/'uniform.json',dict(person=r['person'],revision=r['revision'],
                     study_sha256=r['blend_sha256'],cameras_sha256=r['cameras_sha256'],
                     material='Study materials incl. underwear' if body else
                              'All slots use linear RGB 0.44, roughness 0.72, IOR 1.40',
                     lighting='Mirror X' if mode!='saved' else 'As saved in study',
                     lights=lamps,exposure=scene.view_settings.exposure,
                     samples=scene.cycles.samples,views=images))
    assert objhash(src/'study.blend')==r['blend_sha256']


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('study',type=Path)
    ap.add_argument('out',type=Path)
    ap.add_argument('--views',nargs='+',default=HEAD)
    ap.add_argument('--size',type=int,default=704)
    ap.add_argument('--samples',type=int,default=24)
    ap.add_argument('--modes',nargs='+',choices=['saved','mirror','clothed'],
                    default=['saved','mirror','clothed'])
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    expose(a.study.resolve(),a.out.resolve(),a.views,a.size,a.samples,a.modes)
