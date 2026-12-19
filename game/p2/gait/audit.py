"""Recheck the submitted archives, Windows traces, telemetry and media. No UI."""
from pathlib import Path
from zipfile import ZipFile
import json,hashlib,math,sys,subprocess,statistics
from PIL import Image,ImageChops,ImageStat
if not __debug__:raise RuntimeError('assertions required')
root=Path(__file__).resolve().parents[1]
version='P2.33'
ev=root/'evidence/gait33'
dist=root/'dist'
def read(p):return json.loads(p.read_bytes())
def digest(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def get(s):
 events=[json.loads(l) for l in (ev/(s+'-run.jsonl')).read_bytes().splitlines()]
 assert events[-1]['event']=='escape'
 return events
m=read(dist/f'LIVS-{version}-Win64.json')
assert m['source']=='6456754a27a6c1437e3ddc33f561e4abcb72c501'
for f,r in m['masters'].items():assert digest((root/'master'/f).read_bytes())==r
p=dist/f'LIVS-{version}-Win64.zip'
assert digest(p.read_bytes())==m['zip']
with ZipFile(p) as z:
 assert not z.testzip() and sorted(z.namelist())==sorted(m['files'])
 for k,v in m['files'].items():assert digest(z.read(k))==v
print('PASS masters, ZIP, contents',m['zip'])
old=read(ev.parent/'distal32/extremities-result.json')
prior=read(dist/'LIVS-P2.32-Win64.json')
assert {k for k in m['baked'] if m['baked'][k]!=prior['baked'][k]}=={'Growth.bin'}
assert {k for k in m['masters'] if m['masters'][k]!=prior['masters'][k]}=={'Growth.blend'}
assert old['exe_sha256']==m['files']['LIVS.exe']['sha256']
assert old['pck_sha256']!=m['files']['LIVS.pck']['sha256']
pids={old['pid']}
for s in ['gait','reload','full','restore','bench']:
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
where=Path(__file__).resolve().parent
series=frames('gait')
back=frames('reload')
shots=read(ev/'gait-stills.json')
assert len(series)==714
assert all(name.endswith('-'+series[i]['stage']) for name,i in shots.items())
by_stage={s:list(seq) for s,seq in itertools.groupby(series,key=lambda r:r['stage'])}
for name in ['profile','oblique','mix0','mix1','balance','ratio','crouch','tap']:
 run=by_stage[name+'-walk']
 stop=by_stage[name+'-stop']
 assert stop[-1]['step']['state']==0 and stop[-1]['step']['support']==[True,True]
 if name=='tap':
  assert stop[-1]['step']['travel']==0 and all(x['step']['state']<2 for x in run+stop)
  continue
 assert stop[-1]['step']['travel']>.75
 assert all(a['step']['travel']<=b['step']['travel']+1e-7 for a,b in zip(run,run[1:]))
 assert {tuple(x['step']['support']) for x in run}=={(True,True),(False,True),(True,False)}
 assert all(x['config']['models']==run[-1]['config']['models'] for x in run+stop)
 for frame in run:
  st=frame['step']
  assert st['support']==[st['state']==0 or st['phase']<=.1 or st['phase']>=.9 or d==st['side'] for d in (1,-1)]
print('PASS walk, alternating single and double support, stop and short tap')
edited=read(ev/'edited.json')
assert edited==by_stage['balance-saved'][-1]['config']==back[0]['config']==back[-1]['config']
assert [m['WeightShift'] for m in edited['models']]==[.5,-.75]
assert all(x['step']['state']==2 and x['pose']['87']>.99 for x in by_stage['balance-saved'])
assert not back[0]['grip'] and not back[0]['blink'] and not any(back[0]['pose'].values())
print('PASS saved bias, distinct proportions and neutral restart')
for tag in ['mix0','mix1']:
 for r in by_stage[tag+'-walk']:
  assert [leg['lod'] for leg in r['legs']]==[int(tag[-1])]*2
  assert all(len(m)==10 for m in r['config']['models'])
for idx in range(2):
 signed=[]
 for row in by_stage['profile-walk']:
  s=row['step']
  a=row['legs'][idx]
  if s['state']!=2:continue
  j=a['joints']
  assert a['pelvis'][1]*a['chest'][1]<=1e-7
  if .38<s['phase']<.62:
   signed.append(s['side']*(j['Root'][0]-a['origin'][0]))
  if abs(s['arm'])>.8:
   hands=j['HandL'][2]-j['HandR'][2]
   feet=j['FootL'][2]-j['FootR'][2]
   assert hands*feet<0
 assert min(signed)>.025
 print('PASS',idx,'thorax counterrotation, opposite arm/foot, mid stance displacement mm',min(signed)*1000,max(signed)*1000)
for tag,n in [('regular',948),('limits',632),('variants',474),('timing',1964),('bend',316),('live',1428)]:
 geo=list(csv.DictReader(((ev if tag=='live' else where)/(tag+'.csv')).open()))
 assert len(geo)==2*n
 assert all(int(r['intersections'])==0 and min(float(r['heel']),float(r['ball']))>=-2 for r in geo)
 assert all(bool(r['stance_id'])==bool(int(r['contact'])) for r in geo)
 assert all(int(l['contact'])+int(r['contact'])>0 for l,r in zip(geo[::2],geo[1::2]))
 peaks={k:max(abs(float(r[k])) for r in geo if r[k]) for k in ['stance_dt','anchored','plant_height','shared_dt','length_error','knee_dt','ankle_dt']}
 assert max(peaks[k] for k in ['stance_dt','anchored','plant_height'])<=2 and peaks['length_error']<=.1
 print('PASS',tag,n,'actor frames, peaks mm',peaks)
assert [(int(t['frame']),t['stage'],t['actor'],t['side'],int(t['contact'])) for t in geo]==[(x['n'],x['stage'],a['sex']+str(a['lod']),d,int(x['step']['support'][i])) for x in series for a in x['legs'] for i,d in enumerate('LR')]
for actor in ['M0','F0','M1','F1']:
 sub=[r for r in geo if r['actor']==actor and r['stage']=='mix'+actor[-1]+'-walk' and r['shared_dt']]
 vals=[float(r['shared_dt']) for r in sub]
 print('near-floor',actor,len(vals),'median/p95/peak mm',np.percentile(vals,[50,95,100]))
with np.load(ev/'legs.npz') as poses:
 assert set(poses.files)=={x['surface_sha256'] for x in series}
 for sha in poses.files:assert hashlib.sha256(poses[sha].tobytes()).hexdigest()==sha
 print('PASS',len(poses.files),'distinct leg captures,',len(geo),'foot records')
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
lookup[len(series)+17]='reload.jpg'
check_clip(ev/'gait.mp4',len(series)+len(back),lookup)
checked=0
for line in (ev/'media.sha256').read_text().splitlines():
 expected,name=line.split('  ',1)
 assert hashlib.sha256((ev/name).read_bytes()).hexdigest()==expected,name
 checked+=1
print('PASS checksums',checked)
