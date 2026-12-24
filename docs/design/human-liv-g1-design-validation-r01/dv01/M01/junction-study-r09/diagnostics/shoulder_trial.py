"""前腋と三角筋の支持間隔の診断。両腕・両姿勢。採用版としては保存しない。"""
from pathlib import Path
import json
import numpy as np
import bpy

import support_views as views
import surface_check as audit
import support_release as release
from brow_release import read
from brow_control import digest
from input08 import level
from forms import B,ease
from stance import shift


def span(sx,y,z,controls=None):
    """立位の胸筋の停止部から三角筋前面へ渡る移行。第7稿相当の立位 mm 座標。"""
    x=np.abs(sx)
    inside=ease(x,162.,186.)*ease(x,270.,241.)*ease(z,1254.,1286.)*ease(z,1386.,1355.)
    front=ease(y-shift(x,z),21.,58.)
    # 立位のまま肩が開くときの変位も同じ支持を受ける。外側の輪郭は不変。
    lateral=x-211.8+.68*(z-1318.)
    support=3.56*B(lateral,z-1318.,19.6,33.)
    support-=.49*B(lateral-27.,z-1329.,21.,38.)
    support-=.53*B(lateral+25.,z-1307.,20.,33.)
    return inside*front*support*level(controls,'shoulder',sx,27.)


def adjust(raw,now):
    chosen=np.flatnonzero((np.abs(raw[:,0])>.162)&(np.abs(raw[:,0])<.270)&(raw[:,2]>1.254)&(raw[:,2]<1.386))
    dp=span(*((raw[chosen].astype('f8')*1000.).T))
    alt={k:now[k].copy() for k in ('Standing','A')}
    for k,v in alt.items():
        v[chosen,1]=now[k][chosen,1].astype('f8')+.001*dp
        assert np.array_equal(v[:,(0,2)],now[k][:,(0,2)])
    return alt


def diagnose(raw,now,scene,root,base08,design):
    assert design=='PD'
    alt=adjust(raw['Standing'],now)
    record={'code':design,'base_sha256':json.loads((base08/'support-study-r08'/'joined.json').read_text())['current_sha256'],
            'design_scope':'independent shoulder surface test only','keys':{},'evaluation':{}}
    body=scene.objects['Body']
    m=body.data
    for key in m.shape_keys.key_blocks:
        k=key.name
        assert np.array_equal(now[k],read(key.data))
        record['keys'][k]=release.patch_entry(now[k],alt[k])
        key.data.foreach_set('co',alt[k].ravel())
    m.vertices.foreach_set('co',alt['Standing'].ravel())
    m.update()
    m.shape_keys.update_tag()
    body.update_tag(refresh={'DATA'})
    for i,k in ((2,'A'),(1,'Standing')):
        old=json.loads((base08/'support-study-r08'/'R08'/'geometry.json').read_text())[str(i)]
        obs=audit.frame(scene,i)
        sig=audit.identity(obs)
        audit.compare_parts(old['identity'],sig,('Body',))
        m2=obs['Body'].data
        v=audit.vertex(m2)
        assert np.max(np.abs(v-alt[k]))<2.e-7
        d=record['evaluation'][k]=dict(identity=sig,max_key_error_mm=float(np.max(abs(v-alt[k]))*1000.))
        d.update(audit.angles(now[k].astype('f8')*1000.,alt[k].astype('f8')*1000.,m2))
        d['volume_mm3_delta']=(audit.volume(v.astype('f8')*1.e3,m2)-old['Body']['cm3'])*1.e3
        assert d['turn_ge90']==0 and d['check_gt60_or_scale_outside_half_double']==0
        audit.lines(obs,i,False,root)
        with np.load(root/f'pose{i}-cuts.npz') as modified,np.load(base08/'support-study-r08'/'PC'/f'pose{i}-cuts.npz') as original:
            d['peak_shift_along_section_mm']={n:float(abs(modified[n][:,1]-original[n][:,1]).max()) for n in modified.files}
        if i==1:
            assert d['peak_shift_along_section_mm']['R_cap']==0.
        else:
            assert d['peak_shift_along_section_mm']['R_capA']==0.
    audit.save_json(root/'diagnostic.json',record)


def shoot(base07,scene,root,design):
    meta=dict(design=design,views={})
    views.STUDY.update(open=('shoulder_R',768,0,0,2),reverseOpen=('shoulder_R',704,0,1,2),
                       rest=('shoulder_R',768,0,0,1),other=('shoulder_L',768,0,0,2))
    views.photograph(base07,scene,root,['open','reverseOpen','rest','abduct','upper','other','wide','reverse','full'],meta)
