"""空シーンで作った第6稿と同じ基礎面に、下眼瞼の試案 B を適用する。"""
import json
import numpy as np
import orbit_control as control
from brow_control import digest
from brow_release import read,validate


REVISION='DV01-M01-07'
DESIGN='B'
EXPECTED_COORDS={
    'Standing':'99938c48cd7e7d2f43595d0b3b0f6ee3ddf625182858e8777566e1166df9477e',
    'A':'528d852c6786565cfa51993986e29cfc2ba939f93abb6e31dee380c9674a2774',
}


def install(scene,ob,folder):
    m=ob.data
    if scene['revision']!=control.VERSION or ob.name!='Body' or list(m.shape_keys.key_blocks.keys())!=list(control.POSE):
        raise ValueError('M01 第6稿の体表と両姿勢が必要')
    validate(m)
    before=read(m.vertices,expected=control.POSE['Standing'])
    after,ids,guards=control.patch(before,DESIGN)
    if len(ids)!=17846 or not np.array_equal(before[:,::2],after[:,::2]):
        raise ValueError('編集領域の不一致')
    if digest(after)!=EXPECTED_COORDS['Standing']:
        raise ValueError('試案 B の全身座標と不一致')
    with np.load(folder/'brow-r06.npz',allow_pickle=False) as brow:
        if np.intersect1d(ids,brow['id']).size:
            raise ValueError('眉間の編集に干渉')
    old,new=before[ids],after[ids]
    points=old.astype('f8')*1000.
    path=folder/'landmarks.json'
    marks=json.loads(path.read_text(encoding='utf-8'))
    if marks['revision']!=control.VERSION:
        raise ValueError('原本と台帳の版が異なる')
    for tag,p in marks['face'].items():
        if p is not None and np.any(np.linalg.norm(points-np.array(p),axis=1)<.002):
            raise ValueError('顔の基準点が移動 '+tag)
    hashes={}
    for key in m.shape_keys.key_blocks:
        p=read(key.data,expected=control.POSE[key.name])
        if not np.array_equal(p[ids],old):
            raise ValueError('両姿勢の顔が異なる')
        p[ids]=new
        hashes[key.name]=digest(p)
        key.data.foreach_set('co',p.ravel())
    m.vertices.foreach_set('co',after.ravel())
    m.update()
    m.shape_keys.update_tag()
    ob.update_tag(refresh={'DATA'})
    validate(m)
    scene['revision']=REVISION
    ob['orbit_control']='orbit_control.py / '+DESIGN
    ob['orbit_base']=control.BASE
    marks['revision']=REVISION
    path.write_text(json.dumps(marks,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    np.savez_compressed(folder/'orbit-r07.npz',id=ids,old_m=old,new_m=new)
    delta=(new[:,1].astype('f8')-old[:,1])*1000.
    report={
        'base_revision':control.VERSION,'base_source_sha256':control.BASE,
        'revision':REVISION,'design':DESIGN,'units':'m',
        'vertex_count':len(before),'changed':len(ids),'unchanged':len(before)-len(ids),
        'delta_Y_mm':[float(np.min(delta)),float(np.max(delta))],
        'bounds_mm_before':[f(points,axis=0).round(6).tolist() for f in (np.min,np.max)],
        'aperture_and_socket':guards,'index_sha256':digest(ids),
        'before_sha256':digest(old),'after_sha256':digest(new),
        'pose_keys_sha256_before':control.POSE,'pose_keys_sha256_after':hashes,
        'evaluated_sha256_after':EXPECTED_COORDS,
    }
    (folder/'orbit-r07.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf-8')
