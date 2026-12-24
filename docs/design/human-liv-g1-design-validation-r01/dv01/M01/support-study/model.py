"""M01 第9稿の固定原本を非破壊で読み、両姿勢で同一の差分を確認する。"""
import json
import sys
from pathlib import Path
from hashlib import sha256
import bpy
import numpy as np

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
BASE=Path(sys.argv[sys.argv.index('--')+1]).resolve()
sys.path[:0]=[str(d) for d in (HERE,BASE.parent/'shared',BASE.parent/'parts',BASE.parent/'qa',BASE,
                              BASE/'support-study-r08',BASE/'brow-study-r06',BASE/'orbit-study-r07')]

import studio
import uniform
import lid_test
import audit
import lighting
import fan
import junction_release as r09
import surface_check as measure
from brow_control import digest
from brow_release import read
from ocular import clearance
from verify import polygons

SOURCE='61a31d64bd795841b6bb2712840ed8ad01771d55a73929fedc0627a3c2957342'
CAMERA='a201b2b03abfeb01e230fc97783916bf09e2b1e432d7ad3abbd90a07833c0a11'
LAMP='b7fb4291b20d67e4bc9c48c77575db60da19f49fe61ef5c188c3d0ba129853e2'
POSES=((1,'Standing'),(2,'A'))


def check():
    assert studio.objhash(BASE/'source.blend')==SOURCE
    assert studio.objhash(BASE/'r09'/'cameras.json')==CAMERA
    assert studio.objhash(BASE.parent/'shared'/'lighting.py')==LAMP


def open_raw():
    check()
    bpy.ops.wm.open_mainfile(filepath=str(BASE/'source.blend'),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    assert scene['revision']==r09.REVISION=='DV01-M01-09'
    assert not scene.objects['Trunks'].hide_render
    scene.frame_set(1)
    raw=scene.objects['Body'].data
    r09.topology(raw,r09.EXPECTED['Clay'])
    before={k.name:read(k.data,expected=r09.EXPECTED[k.name]) for k in raw.shape_keys.key_blocks}
    assert np.array_equal(read(raw.vertices),before['Standing'])
    return scene,before


def apply(scene,states):
    obj=scene.objects['Body']
    m=obj.data
    for key in m.shape_keys.key_blocks:
        key.data.foreach_set('co',states[key.name].ravel())
    m.vertices.foreach_set('co',states['Standing'].ravel())
    m.update()
    m.shape_keys.update_tag()
    obj.update_tag(refresh={'DATA'})
    for i,label in reversed(POSES):
        mesh=measure.frame(scene,i)['Body'].data
        posed=read(mesh.vertices)
        assert np.max(np.abs(posed-states[label]))<2.e-7
        assert np.array_equal(posed[posed[:,2]>1.65],states[label][posed[:,2]>1.65])
        r09.topology(mesh,r09.EXPECTED['Clay'])
    return m


def derive(before):
    marks=studio.readj(BASE/'junction-r09.json')['face_vertex_ids_unchanged']
    fresh,ids,controls,info=fan.patch(before['Standing'],marks)
    after={'Standing':fresh,'A':before['A'].copy()}
    assert np.array_equal(before['Standing'][ids],before['A'][ids])
    after['A'][ids]=fresh[ids]
    for label,array in after.items():
        assert np.array_equal(np.flatnonzero(np.any(array!=before[label],1)),ids)
        assert np.array_equal(array[:,::2],before[label][:,::2])
        assert np.array_equal(array[list(marks.values())],before[label][list(marks.values())])
    patch={'i':ids,'prior_m':before['Standing'][ids,1],'trial_m':fresh[ids,1]}
    report=dict(identifier='M01-r09-fan',source_sha256=SOURCE,camera_sha256=CAMERA,lamp_sha256=LAMP,
                neutral=r09.EXPECTED,changed={k:digest(v) for k,v in after.items()},
                patch_content_sha256={k:digest(v) for k,v in patch.items()},limits=info,
                rails_x_z_dy_mm=controls.tolist(),blender=bpy.app.version_string)
    return after,patch,report


def replay(scene,original,folder):
    after,proposed,report=derive(original)
    frozen=studio.readj(folder/'checks.json')
    assert all(report[k]==frozen[k] for k in report)
    with np.load(folder/'delta.npz',allow_pickle=False) as stored:
        assert all(np.array_equal(stored[k],v) for k,v in proposed.items())
    apply(scene,after)
    return report
