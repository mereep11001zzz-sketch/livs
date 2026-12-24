"""第9稿。第8稿の両姿勢の同じ頂点へ支持量と眉頭の寄与を記録する。"""
import json
from pathlib import Path
import numpy as np
from brow_control import digest,CLAY,FACES,START
from brow_release import read
import support_release as previous_stage
import junction_control as controls

BASE='805c766cf99b52c939e47852d4404b84144892ed6a9c229d864b53ceb4473455'
VERSION=previous_stage.REVISION
REVISION='DV01-M01-09'
INITIAL=dict(Standing=previous_stage.AFTER['Standing'],A=previous_stage.AFTER['A'],Clay=CLAY)
SELECTED=('inner_orbit', 'nasal', 'lower_face', 'axilla', 'brow_value')
EXPECTED={
    'Standing': '129f09e9647eebf3df9eb47f724f9b31cf2f18b8664eb179da5677ec2b508ce6',
    'A': 'fe6e243b67f8ed55c0ebf859bc2d57e73b4e79f4ed5b21e70c8e8092004222d2',
    'Clay': '2a1801ef665ca2bbb1a42f1712578762c452d60b3c3ee4356e152e45f1d36b5e'
}


def topology(mesh,clay=CLAY):
    read(mesh.loops,'vertex_index',1,'i4',FACES)
    read(mesh.polygons,'loop_start',1,'i4',START)
    read(mesh.attributes['Clay'].data,'value',1,expected=clay)


def inputs(scene,folder):
    if scene['revision']!=VERSION:
        raise ValueError('第8稿の両姿勢を指定')
    body=scene.objects['Body']
    mesh=body.data
    topology(mesh)
    read(scene.objects['Trunks'].data.vertices,expected=previous_stage.AFTER['Trunks'])
    values={k.name:read(k.data,expected=INITIAL[k.name]) for k in mesh.shape_keys.key_blocks}
    assert np.array_equal(values['Standing'],read(mesh.vertices))
    values['Clay']=read(mesh.attributes['Clay'].data,'value',1)
    log=json.loads((folder/'support-r08.json').read_text())
    assert log['revision']==VERSION
    with np.load(folder/'support-r08.npz') as p:
        former={'Standing':previous_stage.previous(values['Standing'],'Standing',p,log)}
    anchors={k:r['id'] for k,r in log['face_vertices'].items()}
    assert len(anchors)==35
    return former,values,anchors


def calc(former,values,anchors,weights,broad=False):
    updated,tone=controls.solve(former,values,values['Clay'],weights,broad)
    updated['Clay']=tone
    ids=list(anchors.values())
    for k in ('Standing','A'):
        a,b=values[k],updated[k]
        assert np.array_equal(a[:,::2],b[:,::2])
        assert np.array_equal(a[ids],b[ids]),[name for name,i in anchors.items() if np.any(a[i]!=b[i])]
        rigid=(a[:,2]<=1.254)|(a[:,2]>=1.735)
        assert np.array_equal(a[rigid],b[rigid])
    changed=updated['Clay']!=values['Clay']
    assert np.all(updated['Clay']>=values['Clay']) and np.all(updated['Clay'][changed]<=.440001)
    return updated


def summary(before,updated):
    data={}
    for k,a in before.items():
        b=updated[k]
        ids=np.flatnonzero((a!=b).any(axis=1)).astype('i4')
        v=b[ids].astype(float)-a[ids]
        scale=1. if k=='Clay' else 1.e3
        v*=scale
        assert np.isfinite(v).all()
        data[k]=dict(before=digest(a),after=digest(b),affected=len(ids),
                     index_sha256=digest(ids),before_subset_sha256=digest(a[ids]),
                     after_subset_sha256=digest(b[ids]),unit='linear' if k=='Clay' else 'mm',
                     lower=v.min(axis=0,initial=0.).tolist(),upper=v.max(axis=0,initial=0.).tolist())
    return data


def place(scene,before,updated):
    import bpy
    ob=scene.objects['Body']
    m=ob.data
    report=summary(before,updated)
    for k in m.shape_keys.key_blocks:
        k.data.foreach_set('co',updated[k.name].ravel())
    m.vertices.foreach_set('co',updated['Standing'].ravel())
    m.attributes['Clay'].data.foreach_set('value',updated['Clay'].ravel())
    m.update()
    m.shape_keys.update_tag()
    ob.update_tag(refresh={'DATA'})
    for i,k in ((2,'A'),(1,'Standing')):
        scene.frame_set(i)
        bpy.context.view_layer.update()
        ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        topology(ev,report['Clay']['after'])
        p=read(ev.vertices)
        assert np.max(abs(p-updated[k]))<2.e-7
        report[k]['evaluated']=digest(p)
    return report


def patch(before,updated):
    packs={}
    for key,raw in before.items():
        changed=updated[key]
        ids=np.flatnonzero((raw!=changed).any(axis=1)).astype('i4')
        packs[key+'_id']=ids
        packs[key+'_before']=raw[ids]
        packs[key+'_after']=changed[ids]
    return packs


def previous(latest,tag,pack,report):
    r=report['changes'][tag]
    a,b,c=(pack[tag+'_'+suffix] for suffix in ('id','before','after'))
    assert digest(latest)==r['after']==EXPECTED[tag]
    assert len(a)==r['affected'] and np.all(a[1:]>a[:-1]) and digest(a)==r['index_sha256']
    assert digest(b)==r['before_subset_sha256'] and digest(c)==r['after_subset_sha256']
    assert np.array_equal(latest[a],c)
    out=latest.copy()
    out[a]=b
    assert digest(out)==r['before']==INITIAL[tag]
    return out


def install(scene,out):
    former,before,anchors=inputs(scene,out)
    weights=controls.weights(SELECTED)
    latest=calc(former,before,anchors,weights)
    changes=place(scene,before,latest)
    assert {k:r['after'] for k,r in changes.items()}==EXPECTED
    report={'revision':REVISION,'base_revision':VERSION,'base_sha256':BASE,
            'applied':list(SELECTED),'changes':changes,'face_vertex_ids_unchanged':anchors,
            'storage':'zero-based i4 vertex ID, before/after f4 raw keys in m or Clay linear values'}
    np.savez_compressed(out/'junction-r09.npz',**patch(before,latest))
    path=out/'landmarks.json'
    marks=json.loads(path.read_text(encoding='utf-8'))
    assert marks['revision']==VERSION
    scene['revision']=marks['revision']=REVISION
    scene.objects['Body']['junction_source_sha256']=BASE
    scene.objects['Body']['junction_factors']=','.join(SELECTED)
    path.write_text(json.dumps(marks,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (out/'junction-r09.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
