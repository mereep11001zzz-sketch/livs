"""Recheck the submitted archives, Windows traces, telemetry and media. No UI."""
from pathlib import Path
from zipfile import ZipFile
import json,hashlib,math,sys,subprocess,statistics
from PIL import Image,ImageChops,ImageStat
if not __debug__:raise RuntimeError('assertions required')
root=Path(__file__).resolve().parent
ev=root/'evidence'
dist=root/'dist'
def read(p):return json.loads(p.read_bytes())
def digest(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def get(s):
 events=[json.loads(l) for l in (ev/(s+'-run.jsonl')).read_bytes().splitlines()]
 assert events[-1]['event']=='escape'
 return events
m=read(dist/'LIVS-P2.08-Win64.json')
assert m['source']=='1622a4a700175d9fc2be9f948887699fe38c3dea'
for f,r in m['masters'].items():assert digest((root/'master'/f).read_bytes())==r
p=dist/'LIVS-P2.08-Win64.zip'
assert digest(p.read_bytes())==m['zip']
with ZipFile(p) as z:
 assert not z.testzip() and sorted(z.namelist())==sorted(m['files'])
 for k,v in m['files'].items():assert digest(z.read(k))==v
print('PASS masters, ZIP, contents',m['zip'])
old=read(ev/'04/LIVS-P2.04-Win64.json')
assert old['files']['LIVS.pck']!=m['files']['LIVS.pck']
link=read(ev/'04/full.json')['link_sha256']
pids=set()
for s in ['full','restore','bench']:
 for record,ver in [(read(ev/'04'/(s+'.json')),old),(read(ev/(s+'-result.json')),m)]:
  assert record['link_sha256']==link and record['exe'].lower().startswith('d:')
  assert record['build']==ver['build'] and record['exit']==0 and record['last_event']=='escape'
  for ext in ['exe','pck']:assert record[ext+'_sha256']==ver['files']['LIVS.'+ext]['sha256']
  pids.add(record['pid'])
 e=get(s)[0]
 assert e['pid']==record['pid'] and e['build']==m['build'] and e['path']==record['exe'].replace(chr(92),'/')
 print('PASS',s,e['pid'],e['path'],record['startup_ms'],'ms')
assert len(pids)==6
intermediate=read(ev/'05/full.json')
assert intermediate['pck_sha256']==read(ev/'05/LIVS-P2.05-Win64.json')['files']['LIVS.pck']['sha256']
assert intermediate['link_sha256']==link and intermediate['exe']==record['exe'] and not intermediate['exit']
v6=read(ev/'06/full.json')
assert v6['link_sha256']==link and v6['pck_sha256']==read(ev/'06/LIVS-P2.06-Win64.json')['files']['LIVS.pck']['sha256']
v7=read(ev/'07/full.json')
assert v7['link_sha256']==link and v7['pck_sha256']==read(ev/'07/LIVS-P2.07-Win64.json')['files']['LIVS.pck']['sha256']
assert len({v7['pck_sha256'],v6['pck_sha256'],old['files']['LIVS.pck']['sha256'],intermediate['pck_sha256'],record['pck_sha256']})==5
assert (ev/'before.png').read_bytes()==(ev/'after.png').read_bytes()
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
  assert math.dist(held[-1]['piece'],(.17,1.165,.308))<1e-4
  assert all(x['contact'][1]==0 for x in batch)
  mx=max(abs(g) for x in held for g in x['contact'][0][:2])
  assert mx<.002 and all(x['contact'][0][2]>0 for x in held)
  print('PASS measured hand faces','MF'[i],lod,held[0]['n'],held[-1]['n'],dropped['n'],'max gap mm',round(mx*1000,5))
saved=read(ev/'saved.json')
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
assert len(mem)==11
for r in f:
 if r['stage'] in ['squat-side','motion-C','motion-R','motion-T','carry'] and 'strain' in r['models'][r['config']['selected']]:
  stats=r['models'][r['config']['selected']]['strain']
  print('region p05/p95',r['n'],{k:[round(x,3) for x in p[2:4]] for k,p in stats.items()})
# Motion, shape and bounded contact regressions in the final records.
for i in range(2):
 assert last('forearm')['models'][i]['bones']==last('FRONT')['models'][i]['bones']-11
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
for n in range(3):
 sweep=stage('sweep-'+str(n))
 assert len(sweep)==12 and all(abs(x['config']['orbit']-.018*j)<1e-5 and x['config']['alpha']==n for j,x in enumerate(sweep))
print('PASS motion inputs, topology switch, hair controls and matching camera sweeps')
for name in ['turn','settle']:
 print(name,'swing max, last',round(max(abs(x['models'][0]['swing']) for x in stage(name)),5),round(last(name)['models'][0]['swing'],5))
for version in ['06','07']:
 oldr=read(ev/version/'full.json')
 assert oldr['exe']==record['exe'] and oldr['exit']==0
for s in ('full','restore','bench'):
 assert read(ev/(s+'-result.json'))['link_path']==read(ev/'04/full.json')['link_path']
index=read(ev/'frames.json')
lookup={n:k for k,n in index['stills'].items()}
assert len(f)==index['full'] and len(restart)==index['restart'] and len(lookup)==len(index['stills'])
video=ev/'P2.mp4'
assert digest(video.read_bytes())['sha256']=='0de44b8af668b3563da64535316715f25eacb7d3c62e51b53fbaee19cc666342'
max_mae=0.
for p in ev.rglob('*'):
 if p.suffix in ('.jpg','.png'):
  with Image.open(p) as im:im.load()
with subprocess.Popen([sys.argv[1] if len(sys.argv)>1 else 'ffmpeg','-v','error','-xerror','-i',str(video),'-an','-f','rawvideo','-pix_fmt','gray','-'],stdout=subprocess.PIPE) as proc:
 for i in range(len(f)+len(restart)):
  pixels=proc.stdout.read(1152*648)
  assert len(pixels)==1152*648
  if i in lookup:
   with Image.open(ev/'views'/(lookup[i]+'.jpg')) as im:
    diff=ImageChops.difference(im.convert('L'),Image.frombytes('L',im.size,pixels))
    max_mae=max(max_mae,ImageStat.Stat(diff).mean[0])
 assert not proc.stdout.read(1) and proc.wait()==0 and max_mae<4
print('PASS media',len(f)+len(restart),'decoded frames,',len(lookup),'paired stills. Maximum luma MAE',round(max_mae,4))
checked=0
for line in (ev/'media.sha256').read_text().splitlines():
 expected,name=line.split('  ',1)
 assert hashlib.sha256((root/name).read_bytes()).hexdigest()==expected,name
 checked+=1
print('PASS checksums',checked)
