"""第8稿の .blend を別起動で読み、増減の単独性・複合・左右・順序・復帰を検査。"""
from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(HERE.parent),str(HERE)]
from brow_release import read,validate
from brow_control import digest
from input08 import FACTORS,weights
import support_release as patch


def read_values(base):
    path=base/'source.blend'
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    if scene['revision']!=patch.REVISION:
        raise ValueError('第8稿を指定してください')
    body=scene.objects['Body'].data
    cloth=scene.objects['Trunks'].data
    validate(body)
    report=json.loads((base/'support-r08.json').read_text())
    latest={k.name:read(k.data) for k in body.shape_keys.key_blocks}
    latest['Trunks']=read(cloth.vertices)
    assert np.array_equal(read(body.vertices),latest['Standing'])
    with np.load(base/'support-r08.npz',allow_pickle=False) as p:
        raw={k:patch.previous(v,k,p,report) for k,v in latest.items()}
    return raw,latest


def trial(raw,code,control):
    chosen={k:raw[k] for k in ('Standing','A')}
    q,t=patch.solve(chosen,None,raw['Trunks'],None,code,control)
    q['Trunks']=t
    return q


def identical(a,b):
    assert set(a)==set(b)
    for k in a:
        assert np.array_equal(a[k],b[k]),k


def amounts(base,edited):
    result={}
    for k,p in base.items():
        changed=np.flatnonzero((p!=edited[k]).any(axis=1)).astype('<i4')
        d=np.linalg.norm((edited[k][changed].astype(float)-p[changed])*1000.,axis=1)
        result[k]=[len(changed),round(float(d.max(initial=0.)),7),digest(changed)]
    return result


def one_axis(raw,baseline,code,name):
    result={}
    a=trial(raw,code,weights({name:0.}))
    m=trial(raw,code,weights({name:.5}))
    span=amounts(baseline,a)
    half=amounts(baseline,m)
    assert sum(x[0] for x in span.values())>0
    assert sum(x[0] for x in half.values())>0
    result['zero']=span
    result['half']=half
    result['min_to_full_mid_error_mm']={}
    for key,p in baseline.items():
        d=((a[key].astype(float)+p)*.5-m[key])*1.e3
        # 停止点が数値的に正中で交差する場合を含め、単精度の両端の丸めを考慮。
        err=float(np.max(np.abs(d)))
        if err>.00025:
            raise AssertionError((name,key,err))
        result['min_to_full_mid_error_mm'][key]=round(err,8)
    for suffix,sign in (('.R',1.),('.L',-1.)):
        # 立位で決めた人物の左右を両姿勢で共用。
        b=trial(raw,code,weights({name+suffix:0.}))
        result[suffix]=amounts(baseline,b)
        assert sum(x[0] for x in result[suffix].values())>0
        for key,p in baseline.items():
            original_x=raw['Standing' if key=='A' else key][:,0]
            wrong=(original_x*sign<=0.)
            if not np.array_equal(b[key][wrong],p[wrong]):
                raise AssertionError((name,suffix,key,'反対側へ漏れた'))
    return result


def run(base,destination):
    base=Path(base).resolve()
    raw,latest=read_values(base)
    selected=patch.DESIGN
    h,p=selected.split('+')
    full=trial(raw,selected,weights())
    identical(full,latest)
    identical(trial(raw,selected,weights(initial=0.)),raw)
    identical(trial(raw,p+'+'+h,weights()),latest)
    log={'source_sha256':sha256((base/'source.blend').read_bytes()).hexdigest(),
         'before':{k:digest(v) for k,v in raw.items()},'after':{k:digest(v) for k,v in latest.items()},
         'individual':{},'combinations':{},'record':['changed','max_delta_mm','index_sha256']}
    for code,names in ((h,FACTORS[:7]),(p,FACTORS[7:])):
        common=trial(raw,code,weights())
        for name in names:
            log['individual'][name]=one_axis(raw,common,code,name)
            print('CONTROL',name,'ok',flush=True)
    for key,user in (
        ('orbital_r',{'forehead.R':.27,'socket.R':.44,'ala.R':.67,'cheek.R':.83}),
        ('mouth_jaw_l',{'muzzle.L':0.,'jaw.L':.20,'throat.L':.45}),
        ('arm_r',{'shoulder.R':0.,'elbow.R':.42,'forearm.R':.08,'thorax.R':.16}),
        ('leg_l',{'pelvis.L':.30,'thigh.L':.62,'calf.L':0.,'ankle.L':.72,'briefs.L':.46}),
        ('cross',{'back':.12,'back.R':.81,'knee.R':.39,'socket.L':.38,'throat':0.,'abdomen':.59}),
    ):
        a=trial(raw,selected,weights(user))
        b=trial(raw,selected,weights(dict(reversed(list(user.items())))))
        identical(a,b)
        if key!='cross':
            direction=1. if key.endswith('_r') else -1.
            for tag,v in a.items():
                wrong=raw['Standing' if tag=='A' else tag][:,0]*direction<=0.
                assert np.array_equal(v[wrong],latest[tag][wrong])
        log['combinations'][key]={'settings':user,'delta_from_full':amounts(latest,a)}
    for bad in ({'arm':.5},{'socket':-1.},{'forehead.R':1.0001},{'ankle.L':float('nan')}):
        try:
            weights(bad)
        except (KeyError,ValueError):
            continue
        raise AssertionError('想定外の入力を受理')
    identical(trial(raw,selected,weights()),latest)
    identical(trial(raw,selected,weights(initial=0.)),raw)
    log.update(one_side_opposite_changed=0,order_mismatches=0,restore_mismatches=0,
               wrong_inputs_rejected=4,scope='neutral coordinate controls only, shape keys and garment')
    Path(destination).write_text(json.dumps(log,indent=2,allow_nan=False)+'\n')
    print('CONTROL SWEEP OK',flush=True)


if __name__=='__main__':
    run(*sys.argv[sys.argv.index('--')+1:])
