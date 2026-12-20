"""Audit P2.50f hair captures and replays using the P2.45 motion protocol."""
from pathlib import Path
import json,hashlib,csv,math,itertools,statistics
if not __debug__:raise RuntimeError('assertions required')
root=Path(__file__).resolve().parent.parent
import sys
lower='--lower' in sys.argv
temple='--temple' in sys.argv
ev=root/'evidence'/('lower52' if lower else 'temple51' if temple else 'cranial50')
def read(p):return json.loads(p.read_bytes())
def digest(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def frames(name):
 data=[r for r in map(json.loads,(ev/(name+'-run.jsonl')).read_bytes().splitlines()) if r['event']=='frame']
 assert all(r['n']==i for i,r in enumerate(data))
 return data
m=read(root/'dist'/('LIVS-P2.52d-Win64.json' if lower else 'LIVS-P2.51d-Win64.json' if temple else 'LIVS-P2.50f-Win64.json'))
def table(file):
 with file.open(newline='') as f:return list(csv.DictReader(f))
roots=table(ev/'roots.csv')
assert len(roots)==12 and sum(int(r['roots']) for r in roots)==6816
for r in roots:
 assert r['sha256']==m['baked'][r['guide']+'.bin']['sha256']
 assert float(r['max_mm'])<.001
print('Rebound roots max mm',max(float(r['max_mm']) for r in roots))
current=fibers=True
series=frames('groom')
shots=read(ev/'groom-stills.json')
assert all(series[n]['stage']==s for s,n in shots.items())
by_stage={s:list(seq) for s,seq in itertools.groupby(series,key=lambda r:r['stage'])}
assert len(by_stage['shoulder-check'])==30 and by_stage['shoulder-check'][-1]['pose']['82']>.99
def motion(style,lod,shape):return by_stage[f'swing-{style}-{lod}-{shape}']
for style,lod in itertools.product([1,2,3],[0,1]):
 prefix=f'{style}-{lod}'
 assert len(by_stage['crown-'+prefix])==3
 for angle in [0.,.86,1.56,3.14]:
  for title in ['tips','shape']:
   values=by_stage[f'{title}-{prefix}-{angle}']
   assert len(values)==3
   for x in values:
    assert abs(x['config']['orbit']+.08-angle)<1e-5 and x['config']['hair']==[style,style]
    assert all(a['lod']==lod for a in x['models'])
 for shape in [-1,0,1]:
  seq=motion(style,lod,shape)
  assert len(seq)==72 and max(x['blink'] for x in seq)>.97 and max(x['pose']['74'] for x in seq)>.99
  assert all(abs(m['swing'])<.02 for m in seq[-1]['models'])
  assert max(abs(x['turn']) for x in seq)>.62
  for v,w in zip(seq,motion(1,0,shape)):
   assert v['config']['hair']==[style,style] and v['config']['alpha']==(3 if current else 0)
   for j,model in enumerate(v['config']['models']):
    assert all(model.get(k,0)==shape for k in ['Skull','SkullDepth','Ear'])
    assert abs(v['models'][j]['swing']-w['models'][0]['swing'])<1e-5
   assert [v['turn'],v['blink'],v['pose']['74']]==[w['turn'],w['blink'],w['pose']['74']]
print('PASS paired crown, face and tip views, 18 matched 72-frame turns, blink, jaw and settling')
for path in [ev/'base.csv',ev/'chest.csv',ev/'replay.csv']:
 rows=table(path)
 replay=path.name=='replay.csv'
 assert len(rows)==(2592 if replay else 432)
 assert len({(r['rig_lod'],r['style'],r['profile'],r['frame']) for r in rows})==len(rows)
 for r in rows:
  assert int(r['roots'])==(720 if r['rig_lod'][1]=='0' else (416 if fibers else 314))
  assert float(r['max_root_mm'])<=1 and all(int(r[k])==0 for k in ('roots_gt_1mm','shaft_pairs','lining_pairs'))
  if replay:
   x=motion(int(r['style']),int(r['rig_lod'][1]),int(r['profile']))[int(r['frame'])]
   for k,v in [('yaw',x['turn']),('lag',x['models'][0]['swing']),('blink',x['blink']),('jaw',x['pose']['74'])]:
    assert abs(float(r[k])-v)<.0001
 print('PASS',path.name,len(rows),'cases, max root mm',max(float(r['max_root_mm']) for r in rows),'binding pair range',min(int(r['binding_pairs']) for r in rows),max(int(r['binding_pairs']) for r in rows))
opt=list(csv.DictReader((ev/'optics.csv').open()))
assert len(opt)==(24 if current else 18)
files={name:sha for sha,name in [x.split('  ') for x in (ev/'png.sha256').read_text().splitlines()]}
for o in opt:
 key='-'.join(o[k] for k in ['style','lod','mode'])
 assert int(o['first'])==by_stage['optic-'+key][0]['n']
 assert int(o['last'])==by_stage['optic-'+key][-1]['n']
 for n in [int(o['first'])+8,by_stage['reverse-'+key][-1]['n']]:
  image=ev/'frames'/f'{n:04d}.png'
  assert digest(image.read_bytes())['sha256']==files[image.name]
for i in range(4 if current else 3):
 print('Mode',i,'avg d2, signed area deficit vs modes 0-2 (%), reversed MAE',*[round(statistics.mean(float(o[k]) for o in opt if int(o['mode'])==i),4) for k in ['mean_abs_d2','vs_union_missing_pct','reversed_mae']])
if current:
 def avg(i,k):return statistics.mean(float(o[k]) for o in opt if int(o['mode'])==i)
 for k in ('mean_abs_d2','absent_pct','reversed_pct_over_12'):
  print(k,*[round(avg(i,k),4) for i in range(4)])
 print('Fringe candidate criteria',avg(3,'reversed_pct_over_12')<=2 and avg(3,'absent_pct')<=5 and avg(3,'mean_abs_d2')<avg(0,'mean_abs_d2'))

for label in ('base','chest','replay'):
    a=table(ev/(label+'.csv'))
    b=table(ev/(label+'-folds.csv'))
    assert len(a)==len(b)==(2592 if label=='replay' else 432)
    for m,q in zip(a,b):
        assert all(m[k]==q[k] for k in ('rig_lod','style','profile','frame'))
        assert int(q['folds_over_90'])==0 and 0<=float(q['max_deg'])<=90
    print(label,len(b),'cases, max deg',max(float(x['max_deg']) for x in b))

profiles=[{},{"NeckLength":-1,"HeadHeight":-1,"Skull":-1,"SkullDepth":-1},{"NeckLength":1,"HeadHeight":1,"Skull":1,"SkullDepth":1},{"Fat":1,"RibDepth":1,"RibWidth":1,"Chest":1,"Pectoral":1,"Lat":1},{"Fat":-0.75,"RibDepth":-0.75,"RibWidth":-0.5,"Chest":-1,"Shoulders":-0.75},{"Posture":1,"Age":1,"Asymmetry":1,"Shoulders":1,"Deltoid":1},{"Posture":-0.5,"Age":-1,"Asymmetry":-1,"Fat":0.5,"Chest":0.5},{"NeckLength":-0.75,"Lat":0.75,"ChestSet":0.5,"Chest":0.5,"Pectoral":1,"RibWidth":0.5,"Age":0.5,"SkullDepth":-0.75}]
frames=frames('drape')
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
rows=table(ev/'drape.csv')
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
