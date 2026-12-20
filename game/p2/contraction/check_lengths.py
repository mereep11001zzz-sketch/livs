"""BF6. Offline checks. No window, no local saves, no Blender required."""
from pathlib import Path
import csv,json,math
if not __debug__:raise RuntimeError('assertions required')
root=Path(__file__).resolve().parents[1]
ev=root/'evidence/load54'
prev=ev.parent/'insertion53'

def read(path):
    with path.open(newline='') as fp:return list(csv.DictReader(fp))
def run(base):
    return [r for r in map(json.loads,(base/'flexor-run.jsonl').read_bytes().splitlines()) if r['event']=='frame']
def extent(label,v):
    print(label,'min,max %',round(min(v)*100,3),round(max(v)*100,3))

grid=read(ev/'span.csv')
index=[(r['rig'],int(r['profile']),int(r['frame'])) for r in grid]
assert index==[(s,k,i) for s in 'MF' for k in range(11) for i in range(134)]
a=read(root/'contraction/trials/arm-54a.csv')
b=read(ev/'arm.csv')
for rows in (a,b):assert [(r['rig'],int(r['profile']),int(r['frame'])) for r in rows]==index
assert [sum(int(r[n])>0 for r in a) for n in ('humerus','biceps')]==[6,663]
assert all(not int(r[n]) for r in b for n in ('humerus','ulna','radius','biceps','internal'))
assert all(0<float(r['ulna_mm'])<1 for r in b)
for s in 'MF':
    subset=[r for r in grid if r['rig']==s]
    for tag in ['old','new']:
        values=[float(r[tag+'_'+str(j)]) for r in subset for j in range(14)]
        surface=[float(r[tag+'_edge_'+key]) for key in ('min','max') for r in subset]
        for key,seq in [('center',values),('material edges',surface),('terminal pair',[float(r[tag+'_end']) for r in subset]),('volume',[float(r[tag+'_volume']) for r in subset])]:
            assert all(math.isfinite(v) for v in seq)
            extent('grid '+s+' '+tag+' '+key,seq)
        if tag=='old':bounds=(min(values),max(values),min(surface),max(surface))
        else:
            assert min(values)>bounds[0] and max(values)<bounds[1]
            assert min(surface)>bounds[2] and max(surface)<bounds[3]
print('PASS grid order, 2948 samples, final collision checks and reduction of both extremes')

cap=read(ev/'cap.csv')
assert [(r['rig'],int(r['profile']),int(r['frame'])) for r in cap]==index
assert all(abs(float(r['vertex_min_mm'])-float(q['ulna_mm']))<.0001 for r,q in zip(cap,b))
for s in 'MF':
    rows=[r for r in cap if r['rig']==s]
    for k in list(cap[0])[3:]:
        vals=[float(r[k]) for r in rows]
        print('BF7',s,k,min(vals),max(vals))
    assert all(float(r['close_mm2'])==0 for r in rows)
print('BF7 OPEN no continuous ulnar attachment demonstrated')

old,new=run(prev),run(ev)
assert len(old)==len(new)==2740
for i,(l,r) in enumerate(zip(old,new)):
    assert l['n']==r['n']==i
    for k in ('stage','keys','grip','piece','contact','config','layer','pose','span'):
        assert l[k]==r[k],(i,k)
    for k in ('axis','factor','angle','weights','rendered','enabled','held','rest','peer','peer_drive'):
        assert l['flexor'].get(k)==r['flexor'].get(k),(i,k)
    q=r['flexor']
    assert len(q['rest_mm'])==len(q['posed_mm'])==14
    assert all(math.isfinite(x) and x>0 for x in q['rest_mm']+q['posed_mm'])
print('PASS 2740 pairs, input, pose, control, peer, grip contact and piece')
for label,base,events in [('old',prev,old),('new',ev,new)]:
    data=read(ev/(label+'.csv'))
    geo=read(base/'geometry.csv')
    assert len(data)==len(geo)==736
    error=[]
    samples=[]
    for row,source in zip(data,geo):
        n=int(row['n'])
        q=events[n]['flexor']
        assert row['hash']==q['hash']==source['sha256']
        assert int(source['n'])==n and row['stage']==source['stage']==events[n]['stage']
        control=new[n]['flexor']['rest_mm']
        mm=[float(row['mm'+str(j)]) for j in range(14)]
        if label=='new':
            error.extend(abs(x-y) for x,y in zip(mm,q['posed_mm']))
        if q['enabled']:
            samples.extend(x/y-1 for x,y in zip(mm,control))
    if error:
        assert max(error)<.002
        print('PASS 10304 Win64 lengths versus panel, max error mm',round(max(error),6))
    extent('Win64 enabled '+label,samples)
    if label=='old':bounds=(min(samples),max(samples))
    else:assert min(samples)>bounds[0] and max(samples)<bounds[1]
