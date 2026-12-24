"""第8稿原本をメモリに読み、形と明度を分けて検査する。原本の上書きはしない。"""
import json
from pathlib import Path
import sys
import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(HERE.parent),str(HERE)]
import junction_release as release
import junction_control as ctrl
from brow_release import read
from brow_control import digest
from verify import polygons
from ocular import clearance


SETUPS={
    'brow':((0.,142.,1701.,106.,0.,0.),600,0,0,1),
    'brow35':((9.,141.,1701.,106.,34.,4.),536,0,0,1),
    'plain':((0.,142.,1701.,106.,0.,0.),600,1,0,1),
    'plain35':((9.,141.,1701.,106.,34.,4.),536,1,1,1),
    'open':('shoulder_R',768,0,0,2),
    'reverseOpen':('shoulder_R',704,0,1,2),
    'rest':('shoulder_R',768,0,0,1),
    'other':('shoulder_L',768,0,0,2),
}


def setup(base):
    paths=(base/'support-study-r08',base,base.parent/'shared',base/'brow-study-r06',base/'orbit-study-r07')
    for p in paths:
        if str(p) not in sys.path:
            sys.path.append(str(p))
    import support_views as views
    import surface_check as audit
    views.check(base/'source.blend',release.BASE)
    views.check(base/'r07'/'cameras.json',views.CAMERA)
    views.check(base/'r08'/'cameras.json',views.CAMERA)
    views.check(base.parent/'shared'/'lighting.py',views.LAMP)
    views.STUDY.update(SETUPS)
    return views,audit


def trial(base,out,key,cameras):
    views,audit=setup(base)
    dest=out/key
    dest.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.open_mainfile(filepath=str(base/'source.blend'),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    s.frame_set(1)
    former,values,anchors=release.inputs(s,base)
    selected=release.SELECTED if key=='R09' else ctrl.TRIALS[key]
    latest=release.calc(former,values,anchors,ctrl.weights(selected),ctrl.broad_test(key))
    changes=release.place(s,values,latest)
    meta=dict(design=key,factors=list(selected),input_sha256=release.BASE,blender=bpy.app.version_string,
              camera_sha256=views.CAMERA,lamp_sha256=views.LAMP,changes=changes,geometry={},views={})
    print('CHANGES',key,{k:v['after'] for k,v in changes.items()},flush=True)
    for i,pose in ((2,'A'),(1,'Standing')):
        body=audit.frame(s,i)['Body']
        mesh=body.data
        v=read(mesh.vertices,expected=changes[pose]['evaluated'])
        q,t=polygons(mesh)
        r=meta['geometry'][pose]={}
        if changes[pose]['affected']:
            r.update(audit.angles(values[pose].astype('f8')*1000.,latest[pose].astype('f8')*1000.,mesh))
            assert not r['check_gt60_or_scale_outside_half_double']
        dg=bpy.context.evaluated_depsgraph_get()
        for side,sign in (('Eye.R',1.),('Eye.L',-1.)):
            eye=s.objects[side].evaluated_get(dg).data
            r[side]=clearance(v.astype('f8')*1000.,q,t,sign,read(eye.vertices).astype('f8')*1000.)
            assert r[side]>.08
    obs=audit.frame(s,1)
    if key in ('form','value','lowerOnly','both','R08','R09','nose','chin','HH','HF'):
        audit.lines(obs,1,True,dest)
    if key in ('R08','both','R09'):
        source=out/'R08'
        meta['eyes']=audit.eye_check(base,s,dest,source)
        assert all(x['eye_class_changed']==0 for x in meta['eyes'].values())
    old=dest/'views.json'
    if old.exists():
        data=json.loads(old.read_text())
        meta['views']=data['views']
        assert data==meta
    audit.save_json(old,meta)
    if cameras:
        views.photograph(base,s,dest,cameras,meta)
    views.check(base/'source.blend',release.BASE)


if __name__=='__main__':
    base,out,*work=sys.argv[sys.argv.index('--')+1:]
    for task in work:
        key,*cameras=task.split(',')
        trial(Path(base).resolve(),Path(out).resolve(),key,cameras)
