"""Recheck the submitted archives, Windows traces, telemetry and media. No UI."""
from pathlib import Path
from zipfile import ZipFile
import json,hashlib,math,sys,subprocess,statistics
from PIL import Image,ImageChops,ImageStat
if not __debug__:raise RuntimeError('assertions required')
root=Path(__file__).resolve().parents[1]
ev=root/'evidence/body16'
dist=root/'dist'
def read(p):return json.loads(p.read_bytes())
def digest(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def get(s):
 events=[json.loads(l) for l in (ev/(s+'-run.jsonl')).read_bytes().splitlines()]
 assert events[-1]['event']=='escape'
 return events
m=read(dist/'LIVS-P2.16-Win64.json')
assert m['source']=='bd87dea049ac2dc11809ed53c23e8eb28cf2276b'
for f,r in m['masters'].items():assert digest((root/'master'/f).read_bytes())==r
p=dist/'LIVS-P2.16-Win64.zip'
assert digest(p.read_bytes())==m['zip']
with ZipFile(p) as z:
 assert not z.testzip() and sorted(z.namelist())==sorted(m['files'])
 for k,v in m['files'].items():assert digest(z.read(k))==v
print('PASS masters, ZIP, contents',m['zip'])
old=read(ev.parent/'body15/volume-result.json')


assert old['pck_sha256']!=m['files']['LIVS.pck']['sha256']
pids={old['pid']}
for s in ['volume','reload','full','restore','bench']:
 record=read(ev/(s+'-result.json'))
 for k in ['link_sha256','link_path','exe']:assert record[k]==old[k]
 assert record['exe'].startswith('D:') and record['build']==m['build'] and record['exit']==0 and record['last_event']=='escape'
 for ext in ['exe','pck']:assert record[ext+'_sha256']==m['files']['LIVS.'+ext]['sha256']
 e=get(s)[0]
 assert e['pid']==record['pid'] and e['build']==m['build'] and e['path']==record['exe'].replace(chr(92),'/')
 pids.add(record['pid'])
 print('PASS',s,e['pid'],e['path'],record['startup_ms'],'ms')
assert len(pids)==6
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


import csv,numpy as np
from baseline import vol
def table(name):
 with (root/'volume'/name).open() as stream:return list(csv.DictReader(stream))
prior=table('first.csv')
sweep=table('after.csv')
assert len(prior)==len(sweep)==1512 and sum(int(x['pairs'])>0 for x in prior)==16
assert [list(x.values())[:9] for x in prior]==[list(x.values())[:9] for x in sweep]
assert all(not int(x['pairs']) and float(x['error_ml'])<1 and float(x['residual_mm'])==0 for x in sweep)
print('PASS 1512 edit cages, max volume error mL',max(float(x['error_ml']) for x in sweep))
series=frames('volume')
back=frames('reload')
shots=read(ev/'body-stills.json')
vsave=read(ev/'body-saved.json')
assert vsave==series[-1]['config']==back[0]['config']==back[-1]['config']
assert not any(back[0]['pose'].values()) and not back[0]['blink'] and not back[0]['grip'] and vsave['view']==10
assert [p['ArmShare'] for p in vsave['models']]==[-.75,.75]
def at(label):return series[shots[label]]
def mark(row):return [m['surface_sha'] for m in row['models']]
assert mark(series[-1])==mark(back[17])==mark(back[-1])
orig=mark(at('mix'));change=mark(at('individual'))
assert orig[0]!=change[0] and orig[1]==change[1]
print('PASS new distribution profile, unchanged second person, byte-identical runtime surfaces after restart')
for field in ['Biceps','Quadriceps','Fat','Distribution','ArmShare']:
 assert mark(at(field+'-0'))==mark(at('rest'))
 for n in [2,4,-4,0]:
  row=at(field+'-'+str(n))
  for person in row['config']['models']:assert person[field]==n/4 and not any(v for k,v in person.items() if k!=field)
 for suffix,layer in [('muscle',2),('support',3),('far',0)]:
  r=at(field+'-4-'+suffix)
  assert r['layer']==layer and all(p['lod']==int(suffix=='far') for p in r['models'])
with np.load(ev/'surface.npz',allow_pickle=False) as file:
 cache={}
 def recover(model):
  name=model['sex']+str(model['lod'])
  sha=model['surface_sha']
  if sha not in cache:
   v=file[name].copy()
   v[file[sha+'-ids']]=file[sha]
   assert hashlib.sha256(v.tobytes()).hexdigest()==sha
   cache[sha]=v.astype(float)*1000
  return name,cache[sha]
 errors=[]
 for label,n in shots.items():
  row=series[n]
  assert row['stage']==label
  for i,model in enumerate(row['models']):
   name,v=recover(model)
   if label.startswith(('Biceps','Quadriceps','minimum','mix','individual','save','ear','blink')):continue
   t=file[name+'tri']
   reference=file[name].astype(float)*1000
   local=[]
   person=row['config']['models'][i]
   fat=person.get('Fat',0.)
   if fat<0:fat*=.64
   belly=360.*person.get('Distribution',0.)
   arm=(215. if i==0 else 120.)*person.get('ArmShare',0.)
   for k,amount in zip(['DepotBelly','DepotArm','DepotThigh'],[650.*fat+belly,(335. if i==0 else 190.)*fat+arm,770.*fat-belly-arm]):
    assert abs(amount-model['target_ml'][k])<.00001
    ids=file[name+k]
    faces=t[np.isin(t,ids).any(1)]
    delta=vol(v,faces)-vol(reference,faces)
    local.append(round(float(delta),4))
    errors.append(abs(delta-amount))
    if amount==0:assert (v[ids]==reference[ids]).all()
   total=vol(v,t)-vol(reference,t)
   if label.startswith(('Distribution','ArmShare','side')):assert abs(total)<1.
   errors.append(abs(total-sum(model['target_ml'].values())))
   if label in ['Distribution-4','ArmShare-4','Fat-4','Fat--4']:
    print(name,label,'belly arm thigh mL',local)
 assert max(errors)<1.
 print('PASS',len(cache),'unique runtime surfaces, peak volume error',round(max(errors),6),'mL (single-control frames)')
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
check_clip(ev/'P2.16.mp4',len(f)+len(restart),lookup)
lookup={n:title+'.jpg' for title,n in shots.items()}
lookup[len(series)+17]='reload.jpg'
check_clip(ev/'volume.mp4',len(series)+len(back),lookup)
checked=0
for line in (ev/'media.sha256').read_text().splitlines():
 expected,name=line.split('  ',1)
 assert hashlib.sha256((ev/name).read_bytes()).hexdigest()==expected,name
 checked+=1
print('PASS checksums',checked)
