"""第8稿をメモリだけで診断。M01 の元ファイルは保存しない。"""
from hashlib import sha256
from pathlib import Path
import sys
import json
import numpy as np
import bpy

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(HERE),str(HERE.parent)]
import support_views as views
import support_release as release
import surface_check as audit
import medial
import sections
from forms import B,ease
from brow_control import digest
from brow_release import validate,read
from ocular import clearance
from verify import polygons


def taper(prior,now):
    """X12 mm の近くで目頭の保護域に入る前から前後の寄与をゆっくり消す。"""
    xyz=prior.astype('f8')*1000.
    x,y,z=xyz.T
    x=np.abs(x)
    gate=(x>2.)&(x<24.)&(z>1678.)&(z<1704.)&(y>98.)
    weight=.97*B(x[gate]-12.,z[gate]-1684.,6.3,11.7)
    weight*=ease(x[gate],2.,8.)*ease(x[gate],24.,18.)
    weight*=ease(z[gate],1678.,1681.5)*ease(z[gate],1704.,1699.)
    a=prior[gate,1].astype('f8')
    b=now[gate,1].astype('f8')
    out=now.copy()
    out[gate,1]=b+weight*(a-b)
    return out


def probe(base,out,reference,code,solver,cameras):
    base=Path(base).resolve()
    d=Path(out).resolve()/code
    d.mkdir(parents=True,exist_ok=True)
    sys.path.append(str(base/'orbit-study-r07'))
    views.check(base/'r07'/'cameras.json',views.CAMERA)
    views.check(base.parent/'shared'/'lighting.py',views.LAMP)
    sys.path.extend((str(base.parent/'shared'),str(base/'brow-study-r06')))
    src=HERE.parent/'source.blend'
    original=json.loads((HERE/'joined.json').read_text())['current_sha256']
    views.check(src,original)
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    assert scene['revision']==release.REVISION
    scene.frame_set(1)
    obj=scene.objects['Body']
    mesh=obj.data
    validate(mesh)
    saved=json.loads((HERE.parent/'support-r08.json').read_text())
    anchors=[r['id'] for r in saved['face_vertices'].values()]
    poses={}
    report=dict(base=original,design=code,stage='diagnostic only',keys={},geometry={})
    with np.load(HERE.parent/'support-r08.npz') as pairs:
        for key in mesh.shape_keys.key_blocks:
            name=key.name
            now=read(key.data,expected=release.AFTER[name])
            prior=release.previous(now,name,pairs,saved)
            alt=solver(prior,now)
            assert np.array_equal(now[anchors],alt[anchors])
            idx=np.flatnonzero((alt!=now).any(axis=1))
            if name=='Standing':
                ids=idx.copy()
            assert np.array_equal(idx,ids)
            poses[name]=(now,alt)
            report['keys'][name]=release.patch_entry(now,alt)
            key.data.foreach_set('co',alt.ravel())
    assert np.array_equal(poses['Standing'][1][ids],poses['A'][1][ids])
    mesh.vertices.foreach_set('co',poses['Standing'][1].ravel())
    mesh.update()
    mesh.shape_keys.update_tag()
    obj.update_tag(refresh={'DATA'})
    for i,name in ((2,'A'),(1,'Standing')):
        obs=audit.frame(scene,i)
        before,after=poses[name]
        data=obs['Body'].data
        validate(data)
        v=audit.vertex(data)
        assert np.max(abs(after-v))<2.e-7
        assert np.array_equal(after[ids],v[ids])
        current=audit.identity(obs)
        prior=json.loads((HERE/'R08'/'geometry.json').read_text())[str(i)]['identity']
        audit.compare_parts(prior,current,('Body',))
        check=report['geometry'][name]=dict(evaluated=digest(v))
        q,t=polygons(data)
        z=v.astype('f8')*1000.
        check.update(audit.angles(before.astype('f8')*1000.,after.astype('f8')*1000.,data))
        for side,sign in (('R',1.),('L',-1.)):
            eye='Eye.'+side
            check[eye]=clearance(z,q,t,sign,audit.vertex(obs[eye].data).astype('f8')*1000.)
            assert check[eye]>.08
    obs=audit.frame(scene,1)
    records=audit.lines(obs,1,True,d)
    report['eyes']=audit.eye_check(base,scene,d,Path(reference))
    assert all(rec['eye_class_changed']==0 for rec in report['eyes'].values())
    for side in ('R','L'):
        x,y=sections.data(d.parent,code,'face','face12',side,1677.,1727.)
        report[side+'_face12']=sections.stats(x,y,3.)
    audit.save_json(d/'diagnostic.json',report)
    print('DIAGNOSTIC',report,flush=True)
    meta=dict(design=code,views={})
    views.STUDY.update(medial.CLOSE)
    views.photograph(base,scene,d,cameras,meta)
    body=scene.objects['Body'].evaluated_get(bpy.context.evaluated_depsgraph_get())
    medial.ART_DISTANCE=json.loads((base/'r07'/'cameras.json').read_text())['art_head']['d_mm']
    other=json.loads((HERE/'HD'/'views.json').read_text())['views']
    checks={**other,**meta['views']}
    audit.save_json(d/'visibility.json',medial.position(body,checks))
    views.check(src,original)


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    probe(*args,'HE',taper,['reflectedL','turnedR','frontal','turnedL','art','orbit','left','mirror'])
