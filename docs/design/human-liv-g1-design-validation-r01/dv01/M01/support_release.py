"""第8稿。第7稿からの同一頂点差分と、空シーンで再生成した前段への適用。"""
import json
from pathlib import Path
import numpy as np
from brow_control import digest
from brow_release import read,validate

BASE='a4f289fc374591d1783a80910d3c0f69ddd85cb41be46ecb1f81f5b25caf7461'
VERSION='DV01-M01-07'
REVISION='DV01-M01-08'
POSE={
    'Standing':'99938c48cd7e7d2f43595d0b3b0f6ee3ddf625182858e8777566e1166df9477e',
    'A':'9500dff790b114f4ef4f50adacdbd123fb15f0a01bf3014a3d0b0cc89ede6dce',
}


DESIGN='HD+PC'
TRUNKS='40a624a9bcebc20d4930437809848fe300c6a02e715a2037a186634baf716205'
AFTER={
    'Standing':'13c0a90625fa54f0a1a625ce73504ae80ea7a31e33dec45d7cb2840e318ba98b',
    'A':'d551f0f9746a35c69195d2251268b6fb0a0631aec6288d85004b0fb4fdb150f0',
    'Trunks':'1fe2359197384a9bb72d3bf3fb8bdd7249d029e119066fbed462f337d68efc7b',
}


def solve(body,edges,trunks,cloth_edges,code,controls=None):
    """H と P は独立な第7稿相当から求める。頂点重複や一方の上書きは不可。"""
    tags=code.split('+')
    if len(tags)>2 or len({k[0] for k in tags})!=len(tags):
        raise ValueError(code)
    result={k:p.copy() for k,p in body.items()}
    wear=trunks.copy()
    for key in tags:
        if key.startswith('H'):
            import head_planes
            changed=head_planes.apply(body['Standing'],key[1:],controls)
            ids=np.flatnonzero((changed!=body['Standing']).any(axis=1))
            assert np.array_equal(body['Standing'][ids],body['A'][ids])
            for tag in result:
                if not np.array_equal(body[tag][ids],result[tag][ids]):
                    raise ValueError('頭部と体幹の支持域の重複')
                result[tag][ids]=changed[ids]
        elif key.startswith('P'):
            import body_planes
            part,wear=body_planes.apply(body,edges,trunks,cloth_edges,key[1:],controls)
            for tag in result:
                ids=np.flatnonzero((part[tag]!=body[tag]).any(axis=1))
                if not np.array_equal(body[tag][ids],result[tag][ids]):
                    raise ValueError('頭部と体幹の支持域の重複')
                result[tag][ids]=part[tag][ids]
        else:
            raise ValueError('試案を選択')
    return result,wear


def store(ob):
    m=ob.data
    validate(m)
    if list(m.shape_keys.key_blocks.keys())!=list(POSE):
        raise ValueError('姿勢キーの定義が異なる')
    raw={k.name:read(k.data,expected=POSE[k.name]) for k in m.shape_keys.key_blocks}
    assert np.array_equal(raw['Standing'],read(m.vertices))
    return raw


def patch_entry(prior,after):
    idx=np.flatnonzero((prior!=after).any(axis=1)).astype('i4')
    a,b=prior[idx],after[idx]
    diff=(b.astype('f8')-a)*1000.
    amount=np.linalg.norm(diff,axis=1)
    assert np.isfinite(diff).all()
    return dict(before=digest(prior),after=digest(after),affected=len(idx),kept=len(prior)-len(idx),
                index_sha256=digest(idx),old_m_sha256=digest(a),new_m_sha256=digest(b),
                max_mm=float(amount.max(initial=0.)),mean_moved_mm=float(amount.mean()) if len(idx) else 0.,
                min_xyz_mm=diff.min(axis=0,initial=0.).tolist(),max_xyz_mm=diff.max(axis=0,initial=0.).tolist())


def edit(scene,base,code,out,release=False):
    """両姿勢の生のキーと評価後の座標を別々に照合する。"""
    import bpy
    base=Path(base)
    out=Path(out)
    assert scene['revision']==VERSION
    ob=scene.objects['Body']
    m=ob.data
    cloth=scene.objects['Trunks']
    raw=store(ob)
    shorts=read(cloth.data.vertices)
    edges=read(m.edges,'vertices',2,'i4')
    cloth_edges=read(cloth.data.edges,'vertices',2,'i4')
    edited,wear=solve(raw,edges,shorts,cloth_edges,code)
    report={'design':code,'base':BASE,'version':VERSION,'keys':{},'trunks':patch_entry(shorts,wear)}
    for key in m.shape_keys.key_blocks:
        tag=key.name
        report['keys'][tag]=patch_entry(raw[tag],edited[tag])
        key.data.foreach_set('co',edited[tag].ravel())
    m.vertices.foreach_set('co',edited['Standing'].ravel())
    m.update()
    m.shape_keys.update_tag()
    ob.update_tag(refresh={'DATA'})
    if not np.array_equal(wear,shorts):
        cloth.data.vertices.foreach_set('co',wear.ravel())
        cloth.data.update()
        cloth.update_tag(refresh={'DATA'})
    for frame,tag in ((2,'A'),(1,'Standing')):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        dg=bpy.context.evaluated_depsgraph_get()
        mesh=ob.evaluated_get(dg).data
        validate(mesh)
        xyz=read(mesh.vertices)
        assert np.max(np.abs(xyz-edited[tag]))<2.e-7
        report['keys'][tag]['evaluated']=digest(xyz)
        assert np.array_equal(read(cloth.evaluated_get(dg).data.vertices),wear)
    if release:
        deliver(scene,ob,cloth,out,report,raw,edited,shorts,wear)
        return report
    (out/'edit.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    return report



def reanchor(marks,old,new):
    """同じ頂点に追従。動かない点の台帳値は再丸めせず引き継ぐ。"""
    from scipy.spatial import cKDTree
    rows={}
    tree=cKDTree(old.astype('f8')*1.e3)
    for key,src in marks['face'].items():
        if src is None or key.startswith('pupil_'):
            continue
        distance,i=tree.query(np.asarray(src))
        if distance>=.001:
            raise ValueError('元の参照頂点を特定できない '+key)
        a=old[i].astype('f8')*1.e3
        b=new[i].astype('f8')*1.e3
        rows[key]=dict(id=int(i),prior_anchor_mm=src,delta_mm=(b-a).tolist())
        if not np.array_equal(a,b):
            if key.startswith(('outer_canthus','inner_canthus','upper_lid','lower_lid','ear_')):
                raise ValueError('固定すべき基準点が移動 '+key)
            marks['face'][key]=b.tolist()
    if len(rows)!=35:
        raise ValueError('計測点の個数が異なる')
    return rows


def deliver(scene,ob,cloth,out,report,raw,edited,shorts,wear):
    from input08 import FACTORS
    if report['design']!=DESIGN or digest(shorts)!=TRUNKS:
        raise ValueError('試作または下着の版が異なる')
    pack={}
    for key in ('Standing','A','Trunks'):
        old=shorts if key=='Trunks' else raw[key]
        new=wear if key=='Trunks' else edited[key]
        if digest(new)!=AFTER[key]:
            raise ValueError('比較試作と異なる '+key)
        idx=np.flatnonzero((new!=old).any(axis=1)).astype('i4')
        pack[key+'_id']=idx
        pack[key+'_old_m']=old[idx]
        pack[key+'_new_m']=new[idx]
    np.savez_compressed(out/'support-r08.npz',**pack)
    path=out/'landmarks.json'
    marks=json.loads(path.read_text(encoding='utf-8'))
    if marks['revision']!=VERSION:
        raise ValueError('台帳の版が異なる')
    report['face_vertices']=reanchor(marks,raw['Standing'],edited['Standing'])
    report['revision']=REVISION
    report['roles']={'version':'prior','revision':'current','base':'prior source.blend SHA-256'}
    report['control']={k:1. for k in FACTORS}
    report['storage']='0-based i4 vertex ID, old/new float32 metres. Raw keys before Blender evaluation.'
    for tag in raw:
        x,y,z=raw['Standing'].T
        stable=((np.abs(x)>.226)&(z<=.903))|(z<=.111)|(z>=1.747)
        assert np.array_equal(raw[tag][stable],edited[tag][stable])
    scene['revision']=marks['revision']=REVISION
    for item in (ob,cloth):
        item['surface_control']='support_release.py / '+DESIGN
        item['surface_base']=BASE
    path.write_text(json.dumps(marks,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (out/'support-r08.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf-8')


def install(scene,folder):
    return edit(scene,folder,DESIGN,folder,release=True)


def previous(p,tag,patch,report):
    """保存した生の頂点位置を差分から厳密に前段へ戻し、変更前後のSHAを照合。"""
    rec=report['trunks'] if tag=='Trunks' else report['keys'][tag]
    a=patch[tag+'_id']
    b=patch[tag+'_old_m']
    c=patch[tag+'_new_m']
    assert digest(p)==rec['after']==AFTER[tag]
    assert digest(a)==rec['index_sha256'] and digest(b)==rec['old_m_sha256'] and digest(c)==rec['new_m_sha256']
    assert np.all(a[1:]>a[:-1]) and len(a)==rec['affected'] and np.array_equal(p[a],c)
    x=p.copy()
    x[a]=b
    assert digest(x)==rec['before']==(TRUNKS if tag=='Trunks' else POSE[tag])
    return x
