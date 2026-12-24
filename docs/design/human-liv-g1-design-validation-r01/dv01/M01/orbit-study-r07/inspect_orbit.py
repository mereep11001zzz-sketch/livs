"""第6稿・第7稿の保存原本と試案 B を照合する。撮影用カメラは第6稿で固定。"""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(HERE),str(HERE.parent)]
from orbit_rays import sample
from orbit_audit import cast_art
from compare import signatures
from brow_release import read,validate
from brow_control import digest
import orbit_control as oc
from orbit_release import REVISION,DESIGN


def hash_file(p):
    return sha256(p.read_bytes()).hexdigest()


def parse(path):
    return json.loads(path.read_text(encoding='utf-8'))


def equal_npz(a,b):
    with np.load(a,allow_pickle=False) as x,np.load(b,allow_pickle=False) as y:
        assert x.files==y.files
        for k in x.files:
            assert np.array_equal(x[k],y[k],equal_nan=True),(a,b,k)


def load(place,tag,trial,camera,temp):
    scene_tag,geometry=signatures(place)
    assert scene_tag==tag
    s=bpy.context.scene
    data={}
    for frame,key in ((2,'A'),(1,'Standing')):
        s.frame_set(frame)
        bpy.context.view_layer.update()
        g=bpy.context.evaluated_depsgraph_get()
        m=s.objects['Body'].evaluated_get(g).data
        validate(m)
        one={
            'raw':read(s.objects['Body'].data.shape_keys.key_blocks[key].data),
            'evaluated':read(m.vertices),
            'transforms':{n:[list(row) for row in s.objects[n].evaluated_get(g).matrix_world]
                          for n in geometry[str(frame)]},
            'material_sha256':digest(read(m.polygons,'material_index',1,'i4')),
            'others':{k:v for k,v in geometry[str(frame)].items() if k!='Body'},
        }
        data[key]=one
    assert np.array_equal(read(s.objects['Body'].data.vertices),data['Standing']['evaluated'])
    sample(s,temp)
    cast_art(camera,s,temp)
    for f in ('orbit-rays.npz','art-hit.npz'):
        equal_npz(temp/f,trial/f)
    return data


def main(previous,current,tests,destination):
    previous,current,tests,output=map(lambda p:Path(p).resolve(),(previous,current,tests,destination))
    assert hash_file(previous/'source.blend')==oc.BASE
    report=parse(current/'orbit-r07.json')
    assert report['revision']==REVISION and report['base_source_sha256']==oc.BASE
    assert report['design']==DESIGN
    chosen=tests/DESIGN
    assert parse(chosen/'images.json')['camera_sha256']==hash_file(previous/'r06'/'cameras.json')
    equal_npz(chosen/'patch.npz',current/'orbit-r07.npz')
    equal_npz(previous/'brow-r06.npz',current/'brow-r06.npz')
    assert (previous/'brow-r06.json').read_bytes()==(current/'brow-r06.json').read_bytes()
    with np.load(chosen/'patch.npz',allow_pickle=False) as q:
        ids,old,new=q['id'],q['old_m'],q['new_m']
    with TemporaryDirectory(dir=output.parent) as work:
        before=load(previous,oc.VERSION,tests/'R06',previous,Path(work))
        after=load(current,REVISION,chosen,previous,Path(work))
    proof={}
    for mode in ('Standing','A'):
        base=before[mode]
        candidate=after[mode]
        assert all(base[k]==candidate[k] for k in ('transforms','material_sha256','others'))
        values={'unchanged_meshes':base['others'],'body_material':base['material_sha256']}
        for kind in ('raw','evaluated'):
            p=base[kind]
            q=candidate[kind]
            assert np.array_equal(p[:,::2],q[:,::2])
            assert np.array_equal(np.flatnonzero(p[:,1]!=q[:,1]),ids)
            assert np.array_equal(p[ids],old) and np.array_equal(q[ids],new)
            values[kind]=[digest(p),digest(q)]
        assert values['raw'][0]==oc.POSE[mode]
        assert values['evaluated'][1]==parse(chosen/'shape.json')['coords'][mode]
        proof[mode]=values
    before_marks=parse(previous/'landmarks.json')
    after_marks=parse(current/'landmarks.json')
    before_marks['revision']=REVISION
    assert before_marks==after_marks
    old_s=parse(previous/'profiles-r06.json')
    new_s=parse(current/'profiles-r07.json')
    for obj,folder in ((old_s,previous),(new_s,current)):
        assert obj.pop('source_sha256')==hash_file(folder/'source.blend')
        obj.pop('revision')
    assert old_s==new_s
    result={
        'base_sha256':oc.BASE,'source_sha256':hash_file(current/'source.blend'),
        'revision':REVISION,'trial':DESIGN,'poses':proof,
        'both_saved_sources_match_trial_rays_art_and_ortho':True,
        'trial_identical_patch':True,'same_material_brow_topology_and_transforms':True,
        'landmarks_except_revision_match':True,'profiles_except_revision_and_hash_match':True,
        'vertices_Y_only':len(ids),'untouched_vertices':len(before['Standing']['raw'])-len(ids),
        'trial_manifest_sha256':hash_file(tests/'review.json')}
    output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print('Orbit match',result['revision'],result['source_sha256'])


if __name__=='__main__':
    main(*sys.argv[sys.argv.index('--')+1:])
