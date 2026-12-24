"""編集原本を別起動で開き、局所試写・前段・各部の不変性を照合する。"""
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
import json
import sys
import numpy as np
import bpy

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(HERE.parent),str(HERE)]
from trial import setup
from brow_release import read
from brow_control import digest
import junction_release as release


def load(folder,name):
    return json.loads((folder/name).read_text(encoding='utf-8'))


def main(base,latest,refs,dest):
    views,audit=setup(base)
    model=latest/'source.blend'
    name=sha256(model.read_bytes()).hexdigest()
    trial=load(refs/'R09','views.json')
    fresh=load(latest,'junction-r09.json')
    assert fresh['applied']==trial['factors']==list(release.SELECTED)
    assert fresh['changes']==trial['changes']
    before=load(base,'landmarks.json')
    after=load(latest,'landmarks.json')
    assert before.pop('revision')==release.VERSION and after.pop('revision')==release.REVISION and after==before
    meta=dict(previous_sha256=release.BASE,source_sha256=name,all_landmarks_equal_except_revision=True,poses={})
    prev=base/'support-study-r08'
    old=load(prev/'R08','geometry.json')
    bpy.ops.wm.open_mainfile(filepath=str(model),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    assert scene['revision']==release.REVISION
    for i,label in ((2,'A'),(1,'Standing')):
        obs=audit.frame(scene,i)
        expected=old[str(i)]['identity']
        checks={}
        for key,obj in obs.items():
            m=obj.data
            p=read(m.vertices)
            sig={
                'co':digest(p),'index':digest(read(m.loops,'vertex_index',1,'i4')),
                'start':digest(read(m.polygons,'loop_start',1,'i4')),
                'material':digest(read(m.polygons,'material_index',1,'i4')),
            }
            first=expected[key].copy()
            if key=='Body':
                sig['clay']=digest(read(m.attributes['Clay'].data,'value',1))
                first.update(co=trial['changes'][label]['evaluated'],clay=trial['changes']['Clay']['after'])
            assert sig==first,(i,key)
            checks[key]=sig
        record=meta['poses'][label]=dict(identity=checks)
        with TemporaryDirectory(dir=dest.parent) as folder:
            x=audit.lines(obs,i,False,Path(folder))
        with np.load(refs/'diagnostics'/'PD'/f'pose{i}-cuts.npz') as arm:
            assert set(arm.files)==set(x)
            record['body_sections_equal_PD']={k:len(a) for k,a in x.items() if np.array_equal(a,arm[k])}
            assert len(record['body_sections_equal_PD'])==len(x)
        if i==1:
            with TemporaryDirectory(dir=dest.parent) as folder:
                lines=audit.lines(obs,i,True,Path(folder))
            with np.load(refs/'R09'/'face-cuts.npz') as test:
                assert set(test.files)==set(lines) and all(np.array_equal(a,test[k]) for k,a in lines.items())
            record['face_sections_equal_integration']={k:len(v) for k,v in lines.items()}
            for trial_key,lower,upper in (('HF',1670.,1704.),('HH',1559.,1669.5)):
                with np.load(prev/'inner'/trial_key/'face-cuts.npz') as probe:
                    count=0
                    for key,d in lines.items():
                        if '_face' not in key:
                            continue
                        use=(d[:,0]>=lower)&(d[:,0]<=upper)
                        error=np.abs(probe[key][use,1]-d[use,1])
                        assert error.max()<.0001,(key,error.max())
                        count+=len(error)
                    record['vertical_samples_within_0p0001_mm_'+trial_key]=count
    views.check(base/'source.blend',release.BASE)
    views.check(model,name)
    audit.save_json(dest,meta)


if __name__=='__main__':
    main(*(Path(p).resolve() for p in sys.argv[sys.argv.index('--')+1:]))
