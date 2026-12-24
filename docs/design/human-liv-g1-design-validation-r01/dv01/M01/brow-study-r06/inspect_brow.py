"""第5稿・第6稿の保存原本と全試作の対応を調べる。再生成の一致は別途 compare.py が扱う。"""
from hashlib import sha256
from pathlib import Path
import json
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]
import brow_control as control
import brow_release as release
from brow_trial import check_skin, get, CAMERA, LAMP
from brow_archive import pixels
from brow_sections import read, measure
from compare import signatures


def json_at(path):
    return json.loads(path.read_text(encoding='utf-8'))


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def verify_study(root):
    common=None
    records={}
    metrics=json_at(root/'section-metrics.json')
    for v in ('R05','A','B','C','D'):
        folder=root/v
        setup=json_at(folder/'images.json')
        views=setup.pop('views')
        assert setup==json_at(folder/'shape.json')
        assert setup['base_sha256']==control.BASE and setup['design']==v
        assert setup['camera_sha256']==CAMERA and setup['lamp_sha256']==LAMP
        assert setup['body']==json_at(folder/'check.json')['poses']
        assert sorted(views)==sorted('art clay mirror cross profile under front eye'.split())
        for view,row in views.items():
            path=folder/(view+'.png')
            assert row.pop('sha256')==digest(path)
            assert row.pop('idat_sha256')==pixels(path.read_bytes())
        if common is None:
            common=views
        assert common==views
        assert metrics[v]==measure(read(folder))
        records[v]={name:digest(folder/name) for name in (
            'shape.json','images.json','check.json','planes.npz','projection.csv')}
        if v!='R05':
            records[v]['patch.npz']=digest(folder/'patch.npz')
    return records


def load(folder,version,trial_dir):
    revision,summary=signatures(folder)
    assert revision==version
    scene=bpy.context.scene
    pose_sha=json_at(trial_dir/'shape.json')['body']
    stars={}
    for i,mode in ((1,'Standing'),(2,'A')):
        scene.frame_set(i)
        graph=bpy.context.evaluated_depsgraph_get()
        ob=scene.objects['Body'].evaluated_get(graph)
        check_skin(ob.data)
        p=get(ob.data.vertices,expected=pose_sha[mode])
        stars[mode]={
            'points':p,
            'material':control.digest(get(ob.data.polygons,'material_index',1,'i4')),
            'transform':{n:[list(row) for row in scene.objects[n].evaluated_get(graph).matrix_world]
                         for n in summary[str(i)]},
            'raw':get(scene.objects['Body'].data.shape_keys.key_blocks[mode].data),
        }
        if i==1:
            assert np.array_equal(p,get(scene.objects['Body'].data.vertices))
            x,z,Y=read(trial_dir)
            def sample(a,b):
                hit,pt,_,_=ob.ray_cast(Vector((a,209.,b))*.001,Vector((0,-1,0)),distance=.09)
                return float(pt.y)*1000. if hit else np.nan
            sampled=np.array([[sample(a,b) for a in x] for b in z])
            assert np.array_equal(sampled,Y,equal_nan=True)
    return summary,stars

def compare_sources(before,after,root,output):
    before,after,root=map(lambda p: Path(p).resolve(),(before,after,root))
    assert digest(before/'source.blend')==control.BASE
    records=verify_study(root)
    old,src=load(before,'DV01-M01-05',root/'R05')
    new,dst=load(after,release.REVISION,root/'D')
    ledger=json_at(after/'brow-r06.json')
    assert ledger['base_source_sha256']==control.BASE
    assert ledger['revision']==release.REVISION and ledger['design']=='D'
    with np.load(after/'brow-r06.npz',allow_pickle=False) as a, np.load(root/'D'/'patch.npz',allow_pickle=False) as b:
        assert a.files==b.files==['id','old_m','new_m']
        assert all(np.array_equal(a[k],b[k]) for k in a.files)
        ids,orig,changed=a['id'],a['old_m'],a['new_m']
    for key,p in [('index',ids),('before',orig),('after',changed)]:
        assert ledger[key+'_sha256']==control.digest(p)
    assert len(ids)==25195 and (np.diff(ids)>0).all()
    checks={}
    for i,mode in ((1,'Standing'),(2,'A')):
        independent={k:x for k,x in old[str(i)].items() if k!='Body'}
        assert independent=={k:x for k,x in new[str(i)].items() if k!='Body'}
        a,b=src[mode],dst[mode]
        assert a['transform']==b['transform'] and a['material']==b['material']
        recalc=control.patch(a['raw'],'D',mode)
        assert np.array_equal(recalc,b['raw'])
        checks[mode]={'unchanged_parts':independent,'material':a['material']}
        for what in ('raw','points'):
            p,q=a[what],b[what]
            assert np.array_equal(p[:,::2],q[:,::2])
            assert np.array_equal(ids,np.flatnonzero(p[:,1]!=q[:,1]))
            assert np.array_equal(p[ids],orig) and np.array_equal(q[ids],changed)
            checks[mode][what]=[control.digest(p),control.digest(q)]


    x0=json_at(before/'landmarks.json')
    x1=json_at(after/'landmarks.json')
    x0['revision']=release.REVISION
    for tag,i in release.ANCHORS.items():
        x0['face'][tag][1]+=1000.*float(dst['Standing']['raw'][i,1]-src['Standing']['raw'][i,1])
    assert x0==x1
    q0=json_at(before/'profiles-r05.json')
    q1=json_at(after/'profiles-r06.json')
    for content,folder in ((q0,before),(q1,after)):
        assert content.pop('source_sha256')==digest(folder/'source.blend')
        content.pop('revision')
    assert q0==q1
    with np.load(root/'C'/'patch.npz',allow_pickle=False) as c:
        assert np.array_equal(c['id'],ids) and np.array_equal(c['old_m'],orig)
        transfer=(changed[:,1].astype('f8')-c['new_m'][:,1])*1000.
    result={
        'source_sha256':{'R05':control.BASE,'R06':digest(after/'source.blend')},
        'revision':release.REVISION,'design':'D','versions':['R05','A','B','C','D'],
        'design_D_matches_both_saved_poses':True,
        'method':'Exact array comparison after separate loads. points are evaluated, raw are the shape keys.',
        'checks':checks,'body_vertices_changed_only_in_Y':len(ids),
        'body_vertices_unchanged':len(src['Standing']['points'])-len(ids),
        'before_after_id_sha256':control.digest(ids),
        'connectivity_clay_body_material_and_transforms_match':True,
        'other_3_meshes_evaluated_match':True,
        'landmarks_matching_except_revision_and_brow_inner_Y':True,
        'profiles_match_except_revision_and_file_digest':True,
        'trial_saved_planes_exact_match':['R05','D'],
        'trial_views_fixed_settings':True,'trial_data_sha256':records,
        'C_to_D_Y_only':{'changed':int(np.count_nonzero(transfer)),
                         'min_mm':float(transfer.min()),'max_mm':float(transfer.max())},
    }
    Path(output).write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print('M01 R06 verified against R05 and D',digest(after/'source.blend'))


if __name__=='__main__':
    compare_sources(*sys.argv[sys.argv.index('--')+1:])
