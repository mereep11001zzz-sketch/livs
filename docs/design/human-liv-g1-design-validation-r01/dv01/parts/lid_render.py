"""Temporary Blender renders of actual eyelid surfaces. No changes to material slots or the study."""
import argparse,sys
from pathlib import Path
import bpy
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lid_test import (open_file,readj,writej,objhash,switchview,lighting,clay,
                      DEFAULT,frozen,shape,move,deform,audit)

# Ordinary eye camera; one-material light reversed over a 3/4 close-up.
# No claims about dynamic behavior. Never render a crossed trial as a candidate.
PLAN={'rest':('eyes','eye_q','art_head'),'right':('eyes',),
      'raised':('eyes','eye_q','art_head'),'partial25':('eyes',),
      'partial55':('eyes','eye_q'),'partial90':('eyes','eye_q'),'combined':('eyes',)}
RIM={'wider':('eyes','eye_q','art_head'),'rim55':('eyes','eye_q'),
     'rim90':('eyes','eye_q'),'rim98':('eyes','eye_q')}


def run(study,folder,base,plan,n=704,samples=24,fold=None):
    r=readj(study/'readback.json')
    cam=readj(study/'cameras.json')
    info=readj(folder/'check.json')
    assert bool(fold)==('fold_sha256' in info)
    if fold:
        assert info['fold_sha256']==objhash(Path(__file__).with_name('fold_control.py'))
        assert all(objhash(base/f)==h for f,h in info['fold_inputs'].items())
        assert info['sweep_sha256']==objhash(base/(info['person']+'-sweep.csv'))
    assert info['study_sha256']==r['blend_sha256']==objhash(study/'study.blend')
    assert info['cameras_sha256']==r['cameras_sha256']==objhash(study/'cameras.json')
    scene=open_file(study/'study.blend')
    scene.frame_set(1)
    mesh,neutral,geom=frozen(scene,r)
    assert neutral==info['material_indices_and_neutral_geometry']
    v,t=geom['Body']
    scene.cycles.samples=samples
    scene.cycles.adaptive_min_samples=min(samples,12)
    scene.render.use_persistent_data=True
    single=clay()
    fields={k:info[k] for k in ('person','revision','study_sha256','cameras_sha256','blender','frame')}
    fields.update(n=n,samples=samples,seed=scene.cycles.seed,exposure=scene.view_settings.exposure,
                  color_transform=scene.view_settings.view_transform,look=scene.view_settings.look,
                  audit_sha256=objhash(folder/'check.json'),views=[])
    assert scene.cycles.seed==421 and scene.render.engine=='CYCLES' and scene.cycles.device=='CPU'
    fields['lights']={k:lighting(scene,k=='mirror') for k in ('mirror','saved')}
    out=folder/'renders'
    out.mkdir(exist_ok=True)
    for name,angles in plan.items():
        trial=info['cases'][name]
        assert not trial['audit']['problem_pairs']
        w,probe=(fold.deform if fold else deform)(v,r['person'],r['revision'],trial['controls'],base)
        assert trial['checks']==probe
        t2=move(mesh,scene,w,t)
        assert audit.array_digest(w)==trial['vertices_sha256'] and audit.array_digest(t2)==trial['triangles_sha256']
        for angle in angles:
            other=angle=='eye_q'
            mode='mirror' if other else 'saved'
            assert fields['lights'][mode]==lighting(scene,other)
            bpy.context.view_layer.material_override=single if other else None
            switchview(scene,scene.objects['DV.'+angle],angle,cam[angle],n)
            bpy.context.view_layer.update()
            path=out/(name+'-'+angle+'.png')
            scene.render.filepath=str(path)
            bpy.ops.render.render(write_still=True)
            fields['views'].append(dict(case=name,camera=angle,mode=mode,layer='uniform' if other else 'gray',
                  geometry_sha256=trial['geometry']['geometry_sha256'],file=path.name,sha256=objhash(path)))
            print('LID',r['person'],name,angle,flush=True)
    assert np.array_equal(t,move(mesh,scene,v,t)) and shape(scene)==neutral
    assert objhash(study/'study.blend')==r['blend_sha256']
    writej(out/'renders.json',fields)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('study',type=Path)
    ap.add_argument('folder',type=Path)
    ap.add_argument('--template',type=Path,default=DEFAULT)
    ap.add_argument('--views',nargs='+')
    method=ap.add_mutually_exclusive_group()
    method.add_argument('--rim',action='store_true')
    method.add_argument('--fold',action='store_true')
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    fold=None
    if a.fold:
        import fold_control as fold
    chosen=fold.VIEWS if fold else (RIM if a.rim else PLAN)
    run(a.study.resolve(),a.folder.resolve(),a.template.resolve(),{k:chosen[k] for k in (a.views or chosen)},fold=fold)
