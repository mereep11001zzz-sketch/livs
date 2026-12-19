"""Recheck the submitted archives, Windows traces, telemetry and media. No UI."""
from pathlib import Path
from zipfile import ZipFile
import json,hashlib,math,sys,subprocess,statistics
from PIL import Image,ImageChops,ImageStat
if not __debug__:raise RuntimeError('assertions required')
root=Path(__file__).resolve().parents[1]
version='P2.34'
ev=root/'evidence/frame34'
dist=root/'dist'
def read(p):return json.loads(p.read_bytes())
def digest(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def get(s):
 events=[json.loads(l) for l in (ev/(s+'-run.jsonl')).read_bytes().splitlines()]
 assert events[-1]['event']=='escape'
 return events
m=read(dist/f'LIVS-{version}-Win64.json')
assert m['source']=='61ceffa3682ad378239c71f6c25a4a0cbe07ad68'
for f,r in m['masters'].items():assert digest((root/'master'/f).read_bytes())==r
p=dist/f'LIVS-{version}-Win64.zip'
assert digest(p.read_bytes())==m['zip']
with ZipFile(p) as z:
 assert not z.testzip() and sorted(z.namelist())==sorted(m['files'])
 for k,v in m['files'].items():assert digest(z.read(k))==v
print('PASS masters, ZIP, contents',m['zip'])
old=read(ev.parent/'gait33/gait-result.json')
prior=read(dist/'LIVS-P2.33-Win64.json')
assert m['baked']==prior['baked'] and m['masters']==prior['masters']
assert old['exe_sha256']==m['files']['LIVS.exe']['sha256']
assert old['pck_sha256']!=m['files']['LIVS.pck']['sha256']
pids={old['pid']}
for s in ['initial','extremities','reload','full','restore','bench']:
 record=read(ev/(s+'-result.json'))
 for k in ['link_sha256','link_path','exe']:assert record[k]==old[k]
 assert record['exe'].startswith('D:') and record['build']==m['build'] and record['exit']==0 and record['last_event']=='escape'
 for ext in ['exe','pck']:assert record[ext+'_sha256']==m['files']['LIVS.'+ext]['sha256']
 e=get(s)[0]
 assert e['pid']==record['pid'] and e['build']==m['build'] and e['path']==record['exe'].replace(chr(92),'/')
 pids.add(record['pid'])
 print('PASS',s,e['pid'],e['path'],record['startup_ms'],'ms')
assert len(pids)==7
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
assert saved['alpha']==(3)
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
assert len(mem)==(18)
print('Budget exceptions', [r['name'] for r in get('bench') if r['event']=='bench' and (r['median']>16.67 or r['p95']>25 or r['max']>50 or mem[r['name']]['ram']>1536*2**20 or mem[r['name']]['gpu']>1024*2**20)])
for r in f:
 if r['stage'] in ['squat-side','motion-C','motion-R','motion-T','carry'] and 'strain' in r['models'][r['config']['selected']]:
  stats=r['models'][r['config']['selected']]['strain']
  print('region p05/p95',r['n'],{k:[round(x,3) for x in p[2:4]] for k,p in stats.items()})
# Motion, shape and bounded contact regressions in the final records.
for i in range(2):
 assert last('forearm')['models'][i]['bones']==last('FRONT')['models'][i]['bones']-12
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
for n in range(4):
 sweep=stage('sweep-'+str(n))
 assert len(sweep)==12 and all(abs(x['config']['orbit']-.018*j)<1e-5 and x['config']['alpha']==n for j,x in enumerate(sweep))
print('PASS motion inputs, topology switch, hair controls and matching camera sweeps')
for name in ['turn','settle']:
 print(name,'swing max, last',round(max(abs(x['models'][0]['swing']) for x in stage(name)),5),round(last(name)['models'][0]['swing'],5))



import csv,itertools,numpy as np
from edges import edges
def rows(path):return list(csv.DictReader(path.open()))
def previous(folder,label):
 return [e for e in map(json.loads,(ev.parent/folder/(label+'-run.jsonl')).read_bytes().splitlines()) if e['event']=='frame']
series=frames('extremities')
back=frames('reload')
initial=frames('initial')
assert len(initial)==len(back)==41
assert initial[0]['config']==read(ev/'initial.json')==initial[-1]['config']==get('extremities')[1]['config']
assert initial[0]['keys']==['X','Y','Tab','X','Y','Y','Tab','F5','F10','F12']
assert all(x['config']['special']==[True,True] and x['config']['hair']==[1,2] for x in initial+series+back)
assert all([a['bones'] for a in r['models']]==[30,30] for r in initial+series+back)
save=read(ev/'edited.json')
assert save==back[0]['config']==back[-1]['config']==next(r['config'] for r in series if r['stage']=='saved')
assert back[0]['grip']==0 and back[0]['blink']==0 and not any(back[0]['pose'].values())
print('PASS dedicated forearm pair, hair, hand and foot edits after restart')
here=Path(__file__).resolve().parent
bounds=rows(here/'after.csv')
prior_bounds=rows(here/'before.csv')
assert len(bounds)==len(prior_bounds)==384
for a,b in zip(bounds,prior_bounds):
 assert all(a[k]==b[k] for k in ('sex','lod','height','hair','azimuth'))
 assert (int(a['width']),int(a['height_px']))==(1152,648)
 assert min(float(a['left']),float(a['top']),884-float(a['right']),648-float(a['bottom']))>=24
print('PASS',len(bounds),'camera projections, old upper edge overrun',sum(float(x['top'])<0 for x in prior_bounds))
groups={}
for label,new,old in [('base',f,previous('gait33','full')),('limb',series,previous('limb33','extremities'))]:
 assert len(new)==len(old)
 for a,b in zip(new,old):
  assert a['n']==b['n'] and a['stage']==b['stage']
  for key in ['config','pose','piece','contact','pinch','grip','surface_sha256']:
   assert a.get(key)==b.get(key),(label,a['n'],key)
  if a['stage'].endswith('release'):
   assert abs(a['span']-2.44)<.0001 and abs(b['span']-1.76)<.0001
  else:assert a['span']==b['span']
 current=rows(ev/(label+'.csv'))
 before=rows(here/('old-'+label+'.csv'))
 assert len(before)==len(current)==120
 for a,b in zip(current,before):
  assert all(a[key]==b[key] for key in ('actor','frame','phase'))
  assert int(b['row0']) and not int(a['row0'])
  assert min(int(a[k]) for k in ('top','bottom','left','right'))>=24
  x=new[int(a['frame'])]
  model=x['models'][x['config']['selected']]
  assert x['stage'].endswith('release') and model['sex']+str(model['lod'])==a['actor']
 for tag in sorted(set(x['actor'] for x in current)):
  trial=[x for x in current if x['actor']==tag]
  assert len(trial)==30
  print('PASS',tag,'raw margins l/t/r/b px',*[min(int(x[k]) for x in trial) for k in ('left','top','right','bottom')])
 groups[label]={int(x['frame']):x for x in current}
 print('PASS',label,len(new),'unchanged controls, pose, piece, contact and capture hashes where present')
assert all('surface_sha256' in r for r in series)
for p in ev.rglob('*'):
 if p.suffix in ('.jpg','.png'):
  with Image.open(p) as im:im.load()
def check_clip(video,count,lookup,label,offset):
 pending=groups[label].copy()
 max_mae=0.
 with subprocess.Popen([sys.argv[1] if len(sys.argv)>1 else 'ffmpeg','-v','error','-xerror','-i',str(video),'-an','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE) as proc:
  for i in range(count):
   pixels=proc.stdout.read(1152*648*3)
   assert len(pixels)==1152*648*3
   if i-offset in pending:
    r=pending.pop(i-offset)
    edge=edges(np.frombuffer(pixels,'u1').reshape(648,1152,3))
    assert min(edge[:4])>=24 and not edge[-1],(label,i,edge)
    if i in lookup:assert digest((ev/lookup[i]).read_bytes())['sha256']==r['jpg_sha256']
   if i in lookup:
    with Image.open(ev/lookup[i]) as im:
     diff=ImageChops.difference(im.convert('L'),Image.frombytes('RGB',im.size,pixels).convert('L'))
     max_mae=max(max_mae,ImageStat.Stat(diff).mean[0])
  assert not proc.stdout.read(1) and proc.wait()==0 and max_mae<4
 assert not pending
 print('PASS media',count,'decoded frames,',len(lookup),'paired stills. Maximum luma MAE',round(max_mae,4))

lookup={n:title+'.jpg' for title,n in read(ev/'stills.json').items()}
assert all(title.endswith(f[n]['stage'].replace('/','-')+'.jpg') for n,title in lookup.items())
lookup[len(f)+17]='restore.jpg'
check_clip(ev/(version+'.mp4'),len(f)+len(restart),lookup,'base',0)
shots=read(ev/'extremities-stills.json')
assert all(name=='edit-'+series[n]['stage'] for name,n in shots.items())
lookup={len(initial)+n:title+'.jpg' for title,n in shots.items()}
lookup[len(initial)-1]='initial.jpg'
lookup[len(initial)+len(series)+17]='reload.jpg'
check_clip(ev/'extremities.mp4',len(initial)+len(series)+len(back),lookup,'limb',len(initial))
checked=0
for line in (ev/'media.sha256').read_text().splitlines():
 expected,name=line.split('  ',1)
 assert hashlib.sha256((ev/name).read_bytes()).hexdigest()==expected,name
 checked+=1
print('PASS checksums',checked)
