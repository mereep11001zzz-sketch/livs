"""Recheck the submitted archives, Windows traces, telemetry and media. No UI."""
from pathlib import Path
from zipfile import ZipFile
import json,hashlib,math,sys,subprocess,statistics
from PIL import Image,ImageChops,ImageStat
if not __debug__:raise RuntimeError('assertions required')
root=Path(__file__).resolve().parents[1]
drape='--drape' in sys.argv
if drape:sys.argv.remove('--drape')
strips=drape or '--strips' in sys.argv
if '--strips' in sys.argv:sys.argv.remove('--strips')
fibers=strips or '--fibers' in sys.argv
if '--fibers' in sys.argv:sys.argv.remove('--fibers')
current=fibers or '--coverage' in sys.argv
if '--coverage' in sys.argv:sys.argv.remove('--coverage')
version='P2.45' if drape else 'P2.44' if strips else 'P2.43' if fibers else 'P2.31' if current else 'P2.30'
folder='drape45' if drape else 'strip44' if strips else 'fibers43' if fibers else 'coverage31' if current else 'locks30'
ev=root/'evidence'/folder
dist=root/'dist'
def read(p):return json.loads(p.read_bytes())
def digest(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def get(s):
 events=[json.loads(l) for l in (ev/(s+'-run.jsonl')).read_bytes().splitlines()]
 assert events[-1]['event']=='escape'
 return events
m=read(dist/f'LIVS-{version}-Win64.json')
assert m['source']==('6d08e115d81a42a6db8e68e1814dd4620a32b3bf' if drape else 'b5342a0a88687bbd241e4d089c2310564220a6c1' if strips else '283b41d1afd3312189f39d30b174c98c911cb594' if fibers else 'a2cba304a40db607596f3b0fad6d5024c6896a58' if current else '9fdb1898df26badd46dea1b392df4d9e200cb8d3')
for f,r in m['masters'].items():assert digest((root/'master'/f).read_bytes())==r
p=dist/f'LIVS-{version}-Win64.zip'
assert digest(p.read_bytes())==m['zip']
with ZipFile(p) as z:
 assert not z.testzip() and sorted(z.namelist())==sorted(m['files'])
 for k,v in m['files'].items():assert digest(z.read(k))==v
print('PASS masters, ZIP, contents',m['zip'])
old=read(ev.parent/('strip44/full-result.json' if drape else 'fibers43/full-result.json' if strips else 'axis42/full-result.json' if fibers else 'locks30/groom-result.json' if current else 'shoulder29/shoulder-result.json'))


if drape:
 prior=read(dist/'LIVS-P2.44-Win64.json')
 assert {k for k in m['baked'] if m['baked'][k]!=prior['baked'][k]}=={'M2.bin','F2.bin'}
 assert {k for k in m['masters'] if m['masters'][k]!=prior['masters'][k]}=={'Hair.blend'}
elif strips:
 prior=read(dist/'LIVS-P2.43-Win64.json')
 assert m['baked']==prior['baked'] and m['masters']==prior['masters']
elif current and not fibers:
 prior=read(dist/'LIVS-P2.30-Win64.json')
 assert m['baked']==prior['baked'] and m['masters']==prior['masters']
else:
 prior=read(dist/('LIVS-P2.42-Win64.json' if fibers else 'LIVS-P2.29-Win64.json'))
 assert {k for k in m['baked'] if m['baked'][k]!=prior['baked'][k]}=={f'{s}{n}.bin' for s in 'MF' for n in (1,2,3)}
 assert {k for k in m['masters'] if m['masters'][k]!=prior['masters'][k]}=={'Hair.blend'}
assert old['exe_sha256']==m['files']['LIVS.exe']['sha256']
assert old['pck_sha256']!=m['files']['LIVS.pck']['sha256']
pids={old['pid']}
for s in ['groom','full','restore','bench']+(['drape'] if drape else []):
 record=read(ev/(s+'-result.json'))
 for k in ['link_sha256','link_path','exe']:assert record[k]==old[k]
 assert record['exe'].startswith('D:') and record['build']==m['build'] and record['exit']==0 and record['last_event']=='escape'
 for ext in ['exe','pck']:assert record[ext+'_sha256']==m['files']['LIVS.'+ext]['sha256']
 e=get(s)[0]
 assert e['pid']==record['pid'] and e['build']==m['build'] and e['path']==record['exe'].replace(chr(92),'/')
 pids.add(record['pid'])
 print('PASS',s,e['pid'],e['path'],record['startup_ms'],'ms')
assert len(pids)==(6 if drape else 5)
assert (ev/'before.png').read_bytes()==(ev/'after.png').read_bytes()==(ev.parent/'before.png').read_bytes()


def frames(s):
 f=[x for x in get(s) if x['event']=='frame']
 assert [x['n'] for x in f]==list(range(len(f)))
 return f
f=frames('full');restart=frames('restore')
def stage(s):return [r for r in f if r['stage']==s]
def last(s):return stage(s)[-1]
for n in ['FRONT','PROFILE','BACK','3/4','FACE','HAND','FEET','EAR','Bone','Muscle','Support','growth','forearm','simplified','detailed','trained-muscle','adipose','hand-mix','foot-mix']:
 assert stage(n)
assert last('orbit')['config']['zoom']<1 and last('reset')['config']['zoom']==1
for name in ['Height','Shoulders','Fat','Biceps']:
 for label,num in [('mid',.5),('end',1)]:
  q=last(name+'-'+label)
  assert q['config']['models']==[{name:num},{}] and q['models'][1]['shape_delta']==0
  if name in ['Fat','Biceps']:assert q['models'][0]['shape_delta']>.001
for r in f:
 for a in r['models']:
  if a['visible']:assert abs(min(a['sole']))<.002
print('PASS supporting sole minimum, control inputs and comparison state')
for i in range(2):
 for lod in range(2):
  batch=[x for x in f if x['stage'] in ('reach','carry','release') and x['config']['selected']==i and x['models'][i]['lod']==lod]
  held=[x for x in batch if x['grip']==2]
  dropped=batch[-1]
  assert held and dropped['grip']==4 and abs(dropped['piece'][1]-.018)<1e-5
  assert math.dist(held[0]['piece'],(.255,1.07,.355))<1e-4
  assert math.dist(held[-1]['piece'],(.193,1.165,.397))<1e-4
  assert all(x['contact'][1]==0 for x in batch)
  mx=max(abs(g) for x in held for g in x['contact'][0][:2])
  assert mx<.002 and all(x['contact'][0][2]>0 for x in held)
  print('PASS measured hand faces','MF'[i],lod,held[0]['n'],held[-1]['n'],dropped['n'],'max gap mm',round(mx*1000,5))
saved=read(ev/'full-saved.json')
assert saved['alpha']==(3 if current else 2)
assert stage('saved')[0]['grip']==2 and stage('saved')[0]['blink']>.5
assert saved==last('saved')['config']==restart[0]['config']==restart[-1]['config']
assert not restart[0]['grip'] and not restart[0]['blink'] and not any(restart[0]['pose'].values())
inv=next(x for x in get('full') if x['event']=='invalid')
assert inv['unchanged'] and inv['rejected']
print('PASS profile roundtrip, rejection and idle restart')
mem=read(ev/'os.json')
print('scenario     median   p95    max   edit    RAM MiB  GPU MiB')
for row in get('bench'):
 if row['event']!='bench':continue
 k=row['name'];a=row['samples'];v=mem[k]
 assert row['size'][:2]==[1152,648] and len(a)==140
 assert abs(statistics.median(a)-row['median'])<1e-5 and sorted(a)[132]==row['p95'] and max(a)==row['max']
 assert v['matches']>0 and v['gpu']>0
 print(f"{k:11s}",*[f"{row[j]:6.2f}" for j in ['median','p95','max','edit']],*[f"{v[j]/2**20:8.2f}" for j in ['ram','gpu']])
assert len(mem)==(18 if current else 12)
print('Budget exceptions', [r['name'] for r in get('bench') if r['event']=='bench' and (r['median']>16.67 or r['p95']>25 or r['max']>50 or mem[r['name']]['ram']>1536*2**20 or mem[r['name']]['gpu']>1024*2**20)])
for r in f:
 if r['stage'] in ['squat-side','motion-C','motion-R','motion-T','carry'] and 'strain' in r['models'][r['config']['selected']]:
  stats=r['models'][r['config']['selected']]['strain']
  print('region p05/p95',r['n'],{k:[round(x,3) for x in p[2:4]] for k,p in stats.items()})
# Motion, shape and bounded contact regressions in the final records.
for i in range(2):
 assert last('forearm')['models'][i]['bones']==last('FRONT')['models'][i]['bones']-(18 if fibers else 12)
 assert last('forearm-far')['models'][i]['lod']==1
 assert last('forearm')['models'][i]['sex'].endswith('X')
 assert last('bare')['config']['hair'][i]==0
 for n in range(1,4):
  assert last('hair-'+str(n))['config']['hair'][i]==n
  assert last('hair-'+str(n))['config']['models']==last('bare')['config']['models']
 assert max(abs(r['models'][i]['swing']) for r in stage('turn'))>.1
 assert abs(last('settle')['models'][i]['swing'])<.02
 assert last('squat-side')['models'][i]['strain']['knee'][2]>.75
 assert last('rise-side')['models'][i]['strain']['knee'][2]>.99
 for k,l in [('motion-R','82'),('motion-W','87'),('motion-C','67'),('motion-T','84'),('close','72'),('jaw','74')]:
  assert max(r['pose'][l] for r in stage(k))>.99
for n in range(4 if current else 3):
 sweep=stage('sweep-'+str(n))
 assert len(sweep)==12 and all(abs(x['config']['orbit']-.018*j)<1e-5 and x['config']['alpha']==n for j,x in enumerate(sweep))
print('PASS motion inputs, topology switch, hair controls and matching camera sweeps')
for name in ['turn','settle']:
 print(name,'swing max, last',round(max(abs(x['models'][0]['swing']) for x in stage(name)),5),round(last(name)['models'][0]['swing'],5))



import csv,itertools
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
for table in [root/('drape/base.csv' if drape else 'strips/base.csv' if strips else 'filaments/base.csv' if fibers else 'locks/e-0.csv'),root/('drape/chest.csv' if drape else 'strips/chest.csv' if strips else 'filaments/chest.csv' if fibers else 'locks/e-1.csv'),ev/'replay.csv']:
 rows=list(csv.DictReader(table.open()))
 replay=table.parent==ev
 assert len(rows)==(2592 if replay else 432)
 assert len({(r['rig_lod'],r['style'],r['profile'],r['frame']) for r in rows})==len(rows)
 for r in rows:
  assert int(r['roots'])==(720 if r['rig_lod'][1]=='0' else (416 if fibers else 314))
  assert float(r['max_root_mm'])<=1 and all(int(r[k])==0 for k in ('roots_gt_1mm','shaft_pairs','lining_pairs'))
  if replay:
   x=motion(int(r['style']),int(r['rig_lod'][1]),int(r['profile']))[int(r['frame'])]
   for k,v in [('yaw',x['turn']),('lag',x['models'][0]['swing']),('blink',x['blink']),('jaw',x['pose']['74'])]:
    assert abs(float(r[k])-v)<.0001
 print('PASS',table.name,len(rows),'cases, max root mm',max(float(r['max_root_mm']) for r in rows),'binding pair range',min(int(r['binding_pairs']) for r in rows),max(int(r['binding_pairs']) for r in rows))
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
 print('Mode',i,'avg d2, missing%, reversed MAE',*[round(statistics.mean(float(o[k]) for o in opt if int(o['mode'])==i),4) for k in ['mean_abs_d2','vs_union_missing_pct','reversed_mae']])
if current:
 def avg(i,k):return statistics.mean(float(o[k]) for o in opt if int(o['mode'])==i)
 for k in ('mean_abs_d2','absent_pct','reversed_pct_over_12'):
  print(k,*[round(avg(i,k),4) for i in range(4)])
 print('Fringe candidate criteria',avg(3,'reversed_pct_over_12')<=2 and avg(3,'absent_pct')<=5 and avg(3,'mean_abs_d2')<avg(0,'mean_abs_d2'))
for p in ev.rglob('*'):
 if p.suffix in ('.jpg','.png'):
  with Image.open(p) as im:im.load()
def check_clip(video,count,lookup):
 max_mae=0.
 with subprocess.Popen([sys.argv[1] if len(sys.argv)>1 else 'ffmpeg','-v','error','-xerror','-i',str(video),'-an','-f','rawvideo','-pix_fmt','gray','-'],stdout=subprocess.PIPE) as proc:
  for i in range(count):
   pixels=proc.stdout.read(1152*648)
   assert len(pixels)==1152*648
   if i in lookup:
    with Image.open(ev/lookup[i]) as im:
     diff=ImageChops.difference(im.convert('L'),Image.frombytes('L',im.size,pixels))
     max_mae=max(max_mae,ImageStat.Stat(diff).mean[0])
  assert not proc.stdout.read(1) and proc.wait()==0 and max_mae<4
 print('PASS media',count,'decoded frames,',len(lookup),'paired stills. Maximum luma MAE',round(max_mae,4))

lookup={n:title+'.jpg' for title,n in read(ev/'stills.json').items()}
assert all(f[n]['stage'].replace('/','-')+'.jpg'==title for n,title in lookup.items())
lookup[len(f)+17]='restore.jpg'
check_clip(ev/(version+'.mp4'),len(f)+len(restart),lookup)
lookup={n:title+'.jpg' for title,n in shots.items()}
check_clip(ev/'groom.mp4',len(series),lookup)
checked=0
for line in (ev/'media.sha256').read_text().splitlines():
 expected,name=line.split('  ',1)
 assert hashlib.sha256((ev/name).read_bytes()).hexdigest()==expected,name
 checked+=1
print('PASS checksums',checked)
if fibers:subprocess.run([sys.executable,root/'filaments/compare.py',ev],check=True)
if fibers and not strips:subprocess.run([sys.executable,root/'filaments/flow_check.py',ev/'diagnostic'],check=True)
if drape:
 footage=frames('drape')
 pictures=read(ev/'drape-stills.json')
 check_clip(ev/'drape.mp4',len(footage),{n:title+'.jpg' for title,n in pictures.items()})
 subprocess.run([sys.executable,root/'drape/check.py'],check=True)
elif strips:subprocess.run([sys.executable,root/'strips/check.py'],check=True)
