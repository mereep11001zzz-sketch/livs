"""M01 第6稿の眉間の編集を、空シーンから再計算した基礎形状に適用する。"""
import json
import numpy as np
import brow_control as bc

REVISION='DV01-M01-06'
DESIGN='D'
EXPECTED_COORDS={
    'Standing':'58b08caa5c3430703bde4801811344636b0b3a3a9216e3f5ed1764c536d477e0',
    'A':'7005a91e18e252df86340ba9970e0e0370a1dd4178a90aa924b7891b508cab78',
}
# 以下は第5稿の内側の眉頭に対応する頂点。全体の座標と面を先に照合する。
ANCHORS={'brow_inner_screen_left':678201,'brow_inner_screen_right':649951}


def read(data,field='co',columns=3,dtype='f4',expected=None):
    p=np.empty((len(data),columns),dtype)
    data.foreach_get(field,p.ravel())
    if expected is not None and bc.digest(p)!=expected:
        raise ValueError('M01 第5稿と一致しない属性 '+field)
    return p


def validate(m):
    read(m.attributes['Clay'].data,'value',1,'f4',bc.CLAY)
    read(m.loops,'vertex_index',1,'i4',bc.FACES)
    read(m.polygons,'loop_start',1,'i4',bc.START)


def install(ob,folder):
    m=ob.data
    validate(m)
    if ob.name!='Body' or list(m.shape_keys.key_blocks.keys())!=list(bc.POSE):
        raise ValueError('M01 第5稿の体表と姿勢が必要')
    original=read(m.vertices,expected=bc.POSE['Standing'])
    result=bc.patch(original,DESIGN)
    ids=np.flatnonzero(original[:,1]!=result[:,1]).astype('i4')
    mask=np.zeros(len(original),bool)
    mask[ids]=True
    old,new=original[ids],result[ids]
    if not np.array_equal(old[:,::2],new[:,::2]) or len(ids)!=25195:
        raise ValueError('編集範囲または対応の不一致')
    mapped={}
    for key in m.shape_keys.key_blocks:
        pts=read(key.data,expected=bc.POSE[key.name])
        if not np.array_equal(pts[ids],old):
            raise ValueError('姿勢間で頭部が異なる')
        pts[ids]=new
        mapped[key.name]=pts
    if bc.digest(result)!=EXPECTED_COORDS['Standing']:
        raise ValueError('第6稿試作 D と不一致')
    for key in m.shape_keys.key_blocks:
        key.data.foreach_set('co',mapped[key.name].ravel())
    m.vertices.foreach_set('co',result.ravel())
    m.update()
    m.shape_keys.update_tag()
    ob.update_tag(refresh={'DATA'})
    validate(m)
    stage=folder/'landmarks.json'
    marks=json.loads(stage.read_text(encoding='utf-8'))
    if marks['revision']!=REVISION:
        raise ValueError('台帳の版が異なる')
    for name,i in ANCHORS.items():
        anchor=marks['face'][name]
        if not mask[i] or np.max(abs(original[i].astype('f8')*1000.-anchor))>.001:
            raise ValueError('眉頭の対応が不明 '+name)
        anchor[1]+=float(result[i,1]-original[i,1])*1000.
    stage.write_text(json.dumps(marks,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    np.savez_compressed(folder/'brow-r06.npz',id=ids,old_m=old,new_m=new)
    data={
        'base_revision':'DV01-M01-05','base_source_sha256':bc.BASE,
        'revision':REVISION,'design':DESIGN,'units':'m',
        'method':'Cubic control surface on Body +Y. Same vertex IDs on Standing and A.',
        'vertex_count':len(original),'changed':len(ids),'unchanged':int((~mask).sum()),
        'delta_Y_mm':[(float(f(new[:,1].astype('f8')-old[:,1]))*1000.) for f in (np.min,np.max)],
        'bounds_mm_before':[(f(old.astype('f8'),axis=0)*1000.).round(6).tolist() for f in (np.min,np.max)],
        'anchor_ids':ANCHORS,'pose_keys_sha256_before':bc.POSE,
        'pose_keys_sha256_after':{key:bc.digest(coords) for key,coords in mapped.items()},
        'index_sha256':bc.digest(ids),'before_sha256':bc.digest(old),'after_sha256':bc.digest(new),
        'loop_vertex_sha256':bc.FACES,'loop_start_sha256':bc.START,'clay_sha256':bc.CLAY,
    }
    (folder/'brow-r06.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
    ob['edit_control']='brow_control.py / D'
    ob['edit_base']=bc.BASE
