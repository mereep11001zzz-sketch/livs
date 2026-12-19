"""Recheck the submitted archives, Windows traces, telemetry and media. No UI."""
from pathlib import Path
from zipfile import ZipFile
import json,hashlib,math,sys,subprocess,statistics
from PIL import Image,ImageChops,ImageStat
if not __debug__:raise RuntimeError('assertions required')
root=Path(__file__).resolve().parents[1]
ev=root/'evidence/arm24'
dist=root/'dist'
def read(p):return json.loads(p.read_bytes())
def digest(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def get(s):
 events=[json.loads(l) for l in (ev/(s+'-run.jsonl')).read_bytes().splitlines()]
 assert events[-1]['event']=='escape'
 return events
m=read(dist/'LIVS-P2.24-Win64.json')
assert m['source']=='54eec80501259332dc523f68507e4590e2918222'
for f,r in m['masters'].items():assert digest((root/'master'/f).read_bytes())==r
p=dist/'LIVS-P2.24-Win64.zip'
assert digest(p.read_bytes())==m['zip']
with ZipFile(p) as z:
 assert not z.testzip() and sorted(z.namelist())==sorted(m['files'])
 for k,v in m['files'].items():assert digest(z.read(k))==v
print('PASS masters, ZIP, contents',m['zip'])
old=read(ev.parent/'elbow23/wrist-result.json')


prior=read(dist/'LIVS-P2.23-Win64.json')
assert {k for k in m['baked'] if m['baked'][k]!=prior['baked'][k]}=={'M.bin','F.bin','MX.bin','FX.bin','M1.bin','M2.bin','M3.bin'}
assert {k for k in m['masters'] if m['masters'][k]!=prior['masters'][k]}=={'Adults.blend','Forearm.blend'}
assert old['pck_sha256']!=m['files']['LIVS.pck']['sha256']
pids={old['pid']}
for s in ['arm','reload','full','restore','bench']:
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
assert len(mem)==12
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
for n in range(3):
 sweep=stage('sweep-'+str(n))
 assert len(sweep)==12 and all(abs(x['config']['orbit']-.018*j)<1e-5 and x['config']['alpha']==n for j,x in enumerate(sweep))
print('PASS motion inputs, topology switch, hair controls and matching camera sweeps')
for name in ['turn','settle']:
 print(name,'swing max, last',round(max(abs(x['models'][0]['swing']) for x in stage(name)),5),round(last(name)['models'][0]['swing'],5))



import csv,numpy as np
from cut import frame,radii
series=frames('arm')
back=frames('reload')
shots=read(ev/'body-stills.json')
base=read(ev/'body-saved.json')
assert base==series[-1]['config']==back[0]['config']==back[-1]['config']
assert not back[0]['grip'] and not back[0]['blink'] and not any(back[0]['pose'].values())
assert base['models'][0]['Triceps']==-.5 and base['models'][1]['Triceps']==1
assert base['hair']==[1,0]
arrays=dict(np.load(ev/'layers.npz'))
data={}
for key,n in shots.items():
 row=series[n]
 assert row['stage']==key
 for model in row['models']:
  tag=model['sex']
  vs=[]
  for k,sha in zip([model['lod'],2,3,4],model['parts']):
   v=arrays[tag+str(k)].copy()
   v[arrays[sha+'-ids']]=arrays[sha]
   assert hashlib.sha256(v.tobytes()).hexdigest()==sha
   vs.append(v.astype(float)*1000.)
  data[key,tag]=vs
def stage_arm(s):return series[shots['arm-'+s]]
for n,l in zip(['bone','muscle','support','skin'],[1,2,3,0]):assert stage_arm(n)['layer']==l
for n in ['base','combined','far','isolated','fat']:assert stage_arm(n)['chart']
for tag in 'MF':
 baseline=data['arm-base',tag]
 tri=arrays[tag+'0tri']
 joints=stage_arm('base')['models']['MF'.index(tag)]['joints']
 paths=json.loads(str(arrays[tag+'paths']))
 for key,part,ray in [('Biceps','Arm',12),('Triceps','Arm',36),('Flexors','Fore',24),('Extensors','Fore',0)]:
  a,b=[np.array(joints[j+'L'])*1000 for j in (('Arm','Fore') if part=='Arm' else ('Fore','Hand'))]
  o=(a+b)/2
  ax=frame(a,b)
  values=[]
  for name in [key+'-4','base',key+'2',key+'4']:
   mark=stage_arm(name)
   assert mark['chart'] and mark['models']['MF'.index(tag)]['joints']==joints
   v,bone,muscle,support=data['arm-'+name,tag]
   assert np.array_equal(bone,baseline[1])
   values.append(radii(v,tri,o,ax)[ray])
   if name!='base':
    assert not np.array_equal(muscle,baseline[2])
    assert not np.array_equal(support,baseline[3])
    changed=np.linalg.norm(v-baseline[0],axis=1)>.001
    assert changed.any()
    side=np.where(v[:,0]>0,1.,-1.)
    q=((v*np.stack([side,np.ones(len(v)),np.ones(len(v))],axis=1)-a)@ax[2])/np.linalg.norm(b-a)
    assert q[changed].min()>.06 and q[changed].max()<.91
  print('Win64 radius mm',tag,key,np.round(values,3))
  assert min(np.diff(values))>.15
 for i in range(4):assert np.array_equal(data['arm-isolated','F'][i],data['arm-fat','F'][i])
 assert not np.array_equal(data['arm-isolated','M'][0],data['arm-fat','M'][0])
 assert np.array_equal(data['arm-fat',tag][2],data['arm-combined',tag][2])
 assert not np.array_equal(data['arm-fat',tag][3],data['arm-combined',tag][3])
 ends=lambda name:np.asarray(stage_arm(name)['models']['MF'.index(tag)]['attachments'])
 moved=np.linalg.norm(ends('raise')-ends('down'),axis=2)
 assert moved.shape==(len(paths['Muscle']),2) and moved.max()>.12
 print(tag,'attachment rings',moved.size,'peak movement mm',round(moved.max()*1000,2))
print('PASS 4 isolated controls, independent F, saved profile, arm rest buffers',len(data))
for scenario in ['travel','groom','groom-wide']:
 rows=list(csv.DictReader((root/'arm'/(scenario+'.csv')).open()))
 if scenario=='travel':
  assert len(rows)==588 and all(int(r['pairs'])==0 and int(r['hits'])==0 for r in rows)
  print('PASS',scenario,len(rows),'poses',sum(int(r['held']) for r in rows),'held')
 else:
  assert len(rows)==432
  print(scenario,len(rows),'max root mm',max(float(r['max_root_mm']) for r in rows),'intersections', {k:sum(int(r[k]) for r in rows) for k in ['binding_pairs','shaft_pairs','lining_pairs']})
for name in ('report','motion'):
 rows=list(csv.DictReader((root/'arm'/(name+'.csv')).open()))
 assert len(rows)==(208 if name=='report' else 72)
 print(name,'cases with triangle overlaps',{k:sum(int(r[k])>0 for r in rows) for k in 'bone muscle support bb mm ss mb sb sm'.split()})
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
check_clip(ev/'P2.24.mp4',len(f)+len(restart),lookup)
lookup={n:title+'.jpg' for title,n in shots.items()}
lookup[len(series)+17]='reload.jpg'
check_clip(ev/'arm.mp4',len(series)+len(back),lookup)
checked=0
for line in (ev/'media.sha256').read_text().splitlines():
 expected,name=line.split('  ',1)
 assert hashlib.sha256((ev/name).read_bytes()).hexdigest()==expected,name
 checked+=1
print('PASS checksums',checked)
