"""比較画像の実ファイルと各試写の形状・明度の対応を確認する。"""
from pathlib import Path
from hashlib import sha256
import json
import sys
import numpy as np


def load(path):
    return json.loads(path.read_text())


def check(path):
    # 同じ画像ハッシュのファイルは参照を一本化した。
    shared={('R08','art'):'diagnostics/R08',('form','plain'):'both',('form','plain35'):'both'}
    report=load(path/'factors.json')
    count=0
    used=set()
    for f in sorted(path.rglob('views.json')):
        trial=load(f)
        case=f.parent.relative_to(path).as_posix()
        for view,d in trial['views'].items():
            p=path/shared.get((case,view),case)/(view+'.png')
            assert sha256(p.read_bytes()).hexdigest()==d['sha256'],p
            used.add(p)
            count+=1
        if case.startswith('diagnostics/'):
            continue
        if case=='R09':
            expect=report['variants']['+'.join(trial['factors'])]
        else:
            expect={k:v['after'] for k,v in report['trials'][case].items()}
        assert expect=={k:v['after'] for k,v in trial['changes'].items()},case
    assert used==set(path.rglob('*.png'))
    for file in ('R08','HI'):
        values=load(path/'diagnostics'/file/'views.json')
        for key in ('noTone','noTone35'):
            assert not values['views'][key]['uniform']
        mats=load(path/'materials-r08.json')['materials']
        assert mats['Eye.R']==mats['Eye.L']==['Sclera','Iris','Limbus','Pupil']
        if file=='HI' or 'tone_materials' in values:
            assert values['tone_materials']==mats
    field='without_eyebrow_tone'
    reference=load(path/'diagnostics'/'R08'/'views.json')[field]
    assert reference==load(path/'diagnostics'/'HI'/'views.json')[field]
    if (path.parent/'junction-r09.npz').exists():
        with np.load(path.parent/'junction-r09.npz') as data:
            assert np.all(np.isin(data['Standing_id'],data['A_id']))
            extra=~np.isin(data['A_id'],data['Standing_id'])
            delta=abs(data['A_before'][extra]-data['A_after'][extra])
            assert extra.sum()==4 and delta.max()*1.e3<.000004
    print('M01',count,'views',len(used),'unique files OK')


if __name__=='__main__':
    path=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parent
    check(path)
