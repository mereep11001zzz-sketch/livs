"""Recheck the submitted archives, Windows traces, telemetry and media. No UI."""
from pathlib import Path
from zipfile import ZipFile
import json,hashlib,math,sys,subprocess,statistics
from PIL import Image,ImageChops,ImageStat
if not __debug__:raise RuntimeError('assertions required')
root=Path(__file__).resolve().parents[1]
ev=root/'evidence/measure21'
dist=root/'dist'
def read(p):return json.loads(p.read_bytes())
def digest(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def get(s):
 events=[json.loads(l) for l in (ev/(s+'-run.jsonl')).read_bytes().splitlines()]
 assert events[-1]['event']=='escape'
 return events
m=read(dist/'LIVS-P2.21-Win64.json')
assert m['source']=='6db6e86d81229398e987d0e06362c2a0001dbdde'
for f,r in m['masters'].items():assert digest((root/'master'/f).read_bytes())==r
p=dist/'LIVS-P2.21-Win64.zip'
assert digest(p.read_bytes())==m['zip']
with ZipFile(p) as z:
 assert not z.testzip() and sorted(z.namelist())==sorted(m['files'])
 for k,v in m['files'].items():assert digest(z.read(k))==v
print('PASS masters, ZIP, contents',m['zip'])
old=read(ev.parent/'measure20/measure-result.json')


failed=ev.parent/'measure20'
attempt=read(failed/'failed-manifest.json')
assert attempt['baked']==m['baked'] and attempt['files']['LIVS.pck']['sha256']==old['pck_sha256']
assert read(failed/'saved.json')!=json.loads((failed/'restart.jsonl').read_bytes().splitlines()[1])['config']
assert (failed/'before.png').read_bytes()==(failed/'after.png').read_bytes()==(ev/'before.png').read_bytes()
assert old['pck_sha256']!=m['files']['LIVS.pck']['sha256']
pids={old['pid']}
for s in ['measure','reload','full','restore','bench']:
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
folder=Path(__file__).resolve().parent
def rows(name):
 with (folder/(name+'.csv')).open(newline='') as f:return list(csv.DictReader(f))
motion=rows('travel')
assert len(motion)==588 and len({(r['sex'],r['lod'],r['profile'],r['step']) for r in motion})==588
assert all(abs(float(r['floor_mm']))<=2 and int(r['pairs'])==int(r['hits'])==0 and (int(r['step'])<40 or r['held']=='1') for r in motion)
for name in ['travel-before','travel-rigid','travel']:
 print('Motion',name,'intersecting poses',sum(int(r['pairs'])>0 for r in rows(name)))
for name in ['groom','groom-wide']:
 test=rows(name)
 assert len(test)==432
 assert all(int(r['roots_gt_1mm'])==int(r['shaft_pairs'])==int(r['lining_pairs'])==0 for r in test)
 print('PASS',name,len(test),'root max mm',max(float(r['max_root_mm']) for r in test))
r=rows('after')
assert len(r)==680
assert all(int(x['pairs'])==int(x['hit'])==0 and abs(float(x['floor']))<=2 and float(x['matrix_mm'])<.1 and not float(x['open']) for x in r)
lost=[x for x in r if int(x['unheld'])]
assert len(lost)==8 and all(x['name']=='short-reach' and float(x['slack_mm'])<0 for x in lost)
good=[x for x in r if not int(x['unheld'])]
assert all(float(x['gap_mm'])<=2 and float(x['patch_mm2'])>=6 and float(x['wrist_error'])<.1 for x in good)
print('PASS',len(good),'reachable, min pad mm2',min(float(x['patch_mm2']) for x in good),'max gap mm',max(float(x['gap_mm']) for x in good),'rejected',len(lost))
error=0.
for tag in ['M','F','MX','FX']:
 for lod in '01':
  table={x['name']:x for x in r if x['model']==tag and x['lod']==lod}
  assert len(table)==85
  for name,x in table.items():
   if not name.startswith('Height') and not name.endswith('-reach'):
    error=max(error,abs(float(x['height'])-float(table['base']['height'])))
   for ctl,cols in [('Shoulders',['upper','fore']),('Pelvis',['shin','femur']),('UpperArm',['fore']),('Forearm',['upper']),('SkullDepth',['head_x']),('Skull',['head_z']),('PelvisDepth',['hips'])]:
    if name.startswith(ctl) and (ctl!='Skull' or not name.startswith('SkullDepth')):
     for col in cols:assert abs(float(x[col])-float(table['base'][col]))<.1,(tag,lod,name,col)
   if name.startswith('Wrist'):assert float(x['hand_drift'])<.1
   if name.startswith('Ankle'):assert float(x['toe_drift'])<.1
  for ctl,col in zip('Height HeadHeight NeckLength ThoraxLength TrunkLength PelvicHeight UpperArm Forearm Femur Shin Wrist Ankle PelvisDepth SkullDepth Shoulders Pelvis Skull'.split(),'height head neck thorax trunk pelvis upper fore femur shin wrist_c ankle_c pelvis_z head_z shoulders hips head_x'.split()):
   seq=[float(table[ctl+k if k else 'base'][col]) for k in ['-4','-2','','2','4']]
   assert min(np.diff(seq))>1,(tag,lod,ctl,seq)
assert error<=1
print('PASS',len(r),'rest states, maximum height drift mm',round(error,4))
series=frames('measure')
back=frames('reload')
shots=read(ev/'body-stills.json')
assert {x['stage']:x['n'] for x in series if 'markers' in x}==shots
def at(k):return series[shots[k]]
assert [at(k)['layer'] for k in ('athlete','links','tendons','sheet','light')]==[0,1,2,3,0]
assert all(m['lod']==1 for m in at('light')['models'])
assert all(r['models'][1]['world_sha']==at('unseen')['models'][1]['world_sha'] for r in [at('independent')])
assert at('independent')['models'][0]['world_sha']!=at('unseen')['models'][0]['world_sha']
assert read(ev/'body-saved.json')==at('saved-segments')['config']==back[0]['config']==back[-1]['config']
assert not back[0]['grip'] and not back[0]['blink'] and not any(back[0]['pose'].values())
for i in range(2):
 assert at('saved-segments')['models'][i]['world_sha']==back[-1]['models'][i]['world_sha']
 for lod in range(2):
  prefix=f'pass-{i}-{lod}-'
  hold,carry,free=[at(prefix+k) for k in ('hold','carry','free')]
  assert [x['grip'] for x in (hold,carry,free)]==[2,2,4]
  assert math.dist(hold['piece'],(.255,1.07,.355))<1e-4
  assert math.dist(carry['piece'],(.193,1.165,.397))<1e-4 and abs(free['piece'][1]-.018)<1e-4
  batch=[x for x in series if x['stage'].startswith(prefix)]
  assert all(x['models'][i]['lod']==lod and x['contact'][1]==0 for x in batch)
  picked=[x for x in batch if x['grip']==2]
  gap=max(abs(z) for r in picked for z in r['contact'][0][:2])*1000
  pad=min(min(r['pinch']['area_mm2']) for r in picked)
  assert gap<=2 and pad>=6
  print('PASS segment grip',i,lod,len(picked),'max gap mm',round(gap,5),'minimum contact mm2',round(pad,4))
 for k in ('short-','denied-'):
  x=at(k+str(i))
  assert x['grip']==5 and x['models'][i]['unreachable'] and math.dist(x['piece'],(.255,1.07,.355))<1e-4
  assert not x['contact'][1] and max(x['pinch']['area_mm2'])==0
print('PASS out-of-range rejection, independent edit and saved model')
world=np.load(ev/'world.npz')
checked=0
portraits=0
for r in series+back:
 if 'markers' not in r:continue
 for m in r['models']:
  if not m['visible']:continue
  h=m['world_sha']
  assert hashlib.sha256(world[h].tobytes()).hexdigest()==h
  if r['config']['view'] in (4,5,7,9):
   portraits+=1
   assert not r['grip'] and not r['pose'].get('87',0)
  else:assert abs(world[h][:,1].min())<=.002
  assert abs(min(m['sole']))<=.002
  checked+=1
  for name,field in [('ArmL','arm'),('HandL','wrist'),('ThighL','hip')]:
   assert math.dist(m[field],m['pivots'][name])<1e-5
real=rows('real')
assert len(real)==checked and all(int(x['pairs'])==0 for x in real)
print('World floor samples',checked-portraits,'aligned close-up samples without a floor test',portraits)
print('World-space samples',len(real),'intersecting records',[(x['name'],x['model'],x['pairs']) for x in real if int(x['pairs'])])
for tag in 'MF':
 table={x['name']:x for x in real if x['model']==tag}
 for ctl,col in zip('Height HeadHeight NeckLength ThoraxLength TrunkLength PelvicHeight UpperArm Forearm Femur Shin Wrist Ankle PelvisDepth SkullDepth Shoulders Pelvis Skull'.split(),'height head neck thorax trunk pelvis upper fore femur shin wrist_c ankle_c pelvis_z head_z shoulders hips head_x'.split()):
  assert float(table[ctl+'-low'][col])<float(table['reference'][col])<float(table[ctl+'-high'][col]),(tag,ctl)
  for label in ['-low','-high']:
   if ctl!='Height':assert abs(float(table[ctl+label]['height'])-float(table['reference']['height']))<1.
print('PASS Win64 measured directions and fixed height')
# Check positions against actual marker pixels on the frontal captures.
dots=0
for label in ('reference','athlete','light','UpperArm-low','UpperArm-high','Femur-low','Femur-high','Shin-low','Shin-high','Shoulders-low','Shoulders-high'):
 row=at(label)
 assert row['markers']
 pic=np.asarray(Image.open(ev/('seg-'+label+'.jpg')).convert('RGB')).astype(float)
 for model in row['models']:
  for side in 'LR':
   for name in ('Arm','Fore','Hand','Thigh','Shin','Foot'):
    x,y=[int(round(c)) for c in model['screen'][name+side]]
    assert 3<x<882 and 3<y<590,(label,x,y)
    target=[255,208,122] if name in ('Arm','Fore','Hand') else [98,238,225]
    d=np.linalg.norm(pic[y-3:y+4,x-3:x+4]-target,axis=2)
    assert d.min()<65,(label,model['sex'],name,side,x,y,d.min())
    dots+=1
print('PASS arm/leg overlay',dots,'projected pivots checked in Win64 images')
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
check_clip(ev/'P2.21.mp4',len(f)+len(restart),lookup)
lookup={n:'seg-'+title+'.jpg' for title,n in shots.items()}
lookup[len(series)+17]='reload.jpg'
check_clip(ev/'measure.mp4',len(series)+len(back),lookup)
checked=0
for line in (ev/'media.sha256').read_text().splitlines():
 expected,name=line.split('  ',1)
 assert hashlib.sha256((ev/name).read_bytes()).hexdigest()==expected,name
 checked+=1
print('PASS checksums',checked)
