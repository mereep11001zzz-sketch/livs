"""BF8. Retain two uncompressed, fully recheckable Win64 muscle frames."""
from pathlib import Path
import sys,csv,json,shutil
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from measure import arrays,compare
from attachment import inspect
root=Path(__file__).resolve().parents[1]/('evidence/allocation57' if '--allocation' in sys.argv else 'evidence/humerus56' if '--origins' in sys.argv else 'evidence/heads55')
if not __debug__:raise RuntimeError('assertions required')
def read(path):
    with (root/path).open(newline='') as f:return list(csv.DictReader(f))
index=json.loads((root/'flexor-stills.json').read_bytes())
events=[r for r in map(json.loads,(root/'flexor-run.jsonl').read_bytes().splitlines()) if r['event']=='frame']
measure=read('geometry.csv')
full=read('patch.csv')
for s in 'MF':
    stage=s+'0-0-muscle'
    n=index[stage]
    row=events[n]
    assert row['stage']==stage and row['layer']==2
    file='%04d.flex'%n
    if '--copy' in sys.argv:shutil.copyfile(Path(sys.argv[-1])/file,root/file)
    _,(_,bt,b,_),(ids,t,x,d),_=arrays(root/file,row['flexor']['hash'])
    sel=((ids>=ids[0]+240)&(ids<ids[0]+960))|(ids>=ids[-1]-191)
    f=(np.cumsum(sel)-1)[t[sel[t].all(1)]]
    for mode,y in [('run',x),('off',x-d)]:
        obs=np.array(inspect(b,bt,y[sel],f))
        r=next(r for r in full if int(r['n'])==n and r['mode']==mode)
        assert np.max(np.abs(obs-np.array(list(r.values())[4:],float)))<.000001
    assert '--heads' in sys.argv and '--insertion' in sys.argv
    test=compare(row,root)
    target=list(next(r for r in measure if int(r['n'])==n).values())
    assert list(map(str,test[:3]))==target[:3]
    assert np.max(np.abs(np.array(test[3:],float)-np.array(target[3:],float)))<.0001
    if '--allocation' in sys.argv:
        from envelope import distances
        for off in [0,1]:
            ref=next(r for r in read('envelope.csv') if int(r['n'])==n and r['mode']==['run','off'][off])
            result=distances(arrays(root/file,row['flexor']['hash']),off)
            assert np.max(np.abs(np.array(result)-np.array(list(ref.values())[4:],float)))<.00001
        print('PASS envelope',stage)
    print('PASS',stage,n,row['flexor']['hash'],'attachment patches, contact and outer layers')
