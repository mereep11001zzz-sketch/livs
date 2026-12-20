"""Cross-check the Win64 movement, skin hashes and old/new long-hair measurements."""
from pathlib import Path
import csv,json,math
if not __debug__:raise RuntimeError('enable assertions')
src=Path(__file__).resolve().parent
ev=src.parent/'evidence'/'drape45'
def read(p):
    with p.open() as f:return list(csv.DictReader(f))
for label in ('base','chest','replay'):
    a=read((ev if label=='replay' else src)/(label+'.csv'))
    b=read(ev/(label+'-folds.csv'))
    assert len(a)==len(b)==(2592 if label=='replay' else 432)
    for m,q in zip(a,b):
        assert all(m[k]==q[k] for k in ('rig_lod','style','profile','frame'))
        assert int(q['folds_over_90'])==0 and 0<=float(q['max_deg'])<=90
    print(label,len(b),'cases, max deg',max(float(x['max_deg']) for x in b))
sections=read(src/'distance.csv')
assert len(sections)==80
def lookup(version):
    return {(x['rig_lod'],x['side'],int(x['drop_mm'])):x for x in sections if x['version']==version}
old,new=lookup('44'),lookup('45')
assert old.keys()==new.keys() and len(old)==40
for k,x in new.items():
    before=old[k]
    assert int(x['paths'])==int(before['paths'])>0
    assert 0<float(x['median_mm'])<float(before['median_mm']),k
    assert float(x['min_mm'])>0
print('PASS 40 paired rest sections. Median distances at 150 mm drop, 44 -> 45')
for k in sorted(new):
    if k[2]==150:print(*k,old[k]['median_mm'],new[k]['median_mm'])
profiles=[{},{"NeckLength":-1,"HeadHeight":-1,"Skull":-1,"SkullDepth":-1},{"NeckLength":1,"HeadHeight":1,"Skull":1,"SkullDepth":1},{"Fat":1,"RibDepth":1,"RibWidth":1,"Chest":1,"Pectoral":1,"Lat":1},{"Fat":-0.75,"RibDepth":-0.75,"RibWidth":-0.5,"Chest":-1,"Shoulders":-0.75},{"Posture":1,"Age":1,"Asymmetry":1,"Shoulders":1,"Deltoid":1},{"Posture":-0.5,"Age":-1,"Asymmetry":-1,"Fat":0.5,"Chest":0.5},{"NeckLength":-0.75,"Lat":0.75,"ChestSet":0.5,"Chest":0.5,"Pectoral":1,"RibWidth":0.5,"Age":0.5,"SkullDepth":-0.75}]
frames=[r for r in map(json.loads,(ev/'drape-run.jsonl').read_bytes().splitlines()) if r['event']=='frame']
assert len(frames)==1152
for n,r in enumerate(frames):
    lod,k=divmod(n//72,8)
    i=n%72
    cfg=r['config']
    assert r['stage']==f'fall-{lod}-{k}' and r['n']==n and r['local_frame']==i
    assert cfg['models']==[profiles[k]]*2 and cfg['pair'] and cfg['hair']==[2,2]
    assert cfg['view']==4 and cfg['alpha']==3 and abs(cfg['orbit']-1.48)<1e-6 and abs(cfg['zoom']-1.56)<1e-6
    assert all(m['visible'] and m['lod']==lod for m in r['models'])
    for key,start in [('81',0),('82',9),('74',12)]:
        expected=max(0.,min(1.,(i-start+1)/10.,(47-i)/10.))
        assert abs(expected-r['pose'][key])<1e-6,(n,key)
    assert abs(r['turn']-.63*math.sin(i/6)*r['pose']['81'])<1e-6
    if i==0:assert r['keys'][-2:]==['F6','Q']
    if i==9:assert r['keys']==['R']
    if i==12:assert r['keys']==['B','J']
    if i==38:assert r['keys']==['R','Q','J']
    if i==18:assert r['blink']>.98
    if i==71:assert all(abs(m['swing'])<.02 for m in r['models'])
    for m in r['models']:
        t=m['ribbon']
        assert len(t)==24 and t[0]==i and abs(t[1]-r['turn'])<1e-6
        assert abs(t[4]-m['swing'])<1e-6 and abs(t[-2]-profiles[k].get("Age",0.))<1e-6
        assert 0<=t[-1]<=1
        assert len(m['skin_sha256'])==64
shots=json.loads((ev/'drape-stills.json').read_bytes())
assert shots=={f'drape-{lod}-{k}-{i}':(lod*8+k)*72+i for lod in range(2) for k in range(8) for i in (0,19,28,71)}
rows=read(ev/'live.csv')
assert len(rows)==2304 and len({(x['rig'],x['video_frame']) for x in rows})==2304
for x in rows:
    n=int(x['video_frame'])
    r=frames[n]
    m=r['models']['MF'.index(x['rig'][0])]
    assert int(x['profile'])==(n//72)%8 and int(x['step'])==n%72 and int(x['rig'][1])==n//576
    assert abs(float(x['fit'])-m['ribbon'][-1])<1e-6
    assert abs(float(x['raise'])-r['pose']['82'])<1e-6 and abs(float(x['yaw'])-r['turn'])<1e-6
    assert x['skin_sha256']==m['skin_sha256']
    assert all(int(x[k])==0 for k in ['shaft_pairs','lining_pairs','folds']),x
    assert float(x['root_mm'])<1 and 0<=float(x['max_deg'])<=90
print('PASS Win64 frames',len(frames),'posed surfaces',len(rows),'matched keys, geometry digests and pose channels')
print('Peak attachment mm',max(float(x['root_mm']) for x in rows),'max dihedral',max(float(x['max_deg']) for x in rows))
print('Root strip pairs',min(int(x['binding_pairs']) for x in rows),max(int(x['binding_pairs']) for x in rows))
