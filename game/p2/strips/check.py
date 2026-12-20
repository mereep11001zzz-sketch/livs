"""Validate the static and animated strip checks against recorded cases."""
from pathlib import Path
import csv
if not __debug__: raise RuntimeError('enable assertions')
src=Path(__file__).resolve().parent
ev=src.parent/'evidence'/'strip44'
def load(p):
    with p.open() as f:
        return list(csv.DictReader(f))
for label in ('base','chest','replay'):
    rows=load((ev if label=='replay' else src)/(label+'.csv'))
    angles=load(ev/(label+'-folds.csv'))
    assert len(rows)==len(angles)==(2592 if label=='replay' else 432)
    for a,b in zip(rows,angles):
        assert all(a[k]==b[k] for k in ('rig_lod','style','profile','frame'))
    failures=[r for r in angles if int(r['folds_over_90']) or float(r['max_deg'])>90]
    print(label,'frames',len(rows),'max degrees',max(float(v['max_deg']) for v in angles),'folded cases',len(failures))
    assert not failures, failures[:1]
static=load(src/'static.csv')
assert len(static)==24
for style in '123':
    counts=[0,0]
    for r in static:
        if r['style']!=style: continue
        k=int(r['pass'])
        counts[k]+=int(r['folds_over_90'])
        assert float(r['shortest_mm'])>0
        assert float(r['max_shift_mm'])<={'1':0.001,'2':6.001,'3':3.001}[style]
    assert counts[0]>0 and not counts[1]
    print('static',style,counts)
