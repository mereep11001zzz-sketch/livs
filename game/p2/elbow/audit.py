"""Recheck the submitted archives, Windows traces, telemetry and media. No UI."""
from pathlib import Path
from zipfile import ZipFile
import json,hashlib,math,sys,subprocess,statistics
from PIL import Image,ImageChops,ImageStat
if not __debug__:raise RuntimeError('assertions required')
root=Path(__file__).resolve().parents[1]
ev=root/'evidence/elbow23'
dist=root/'dist'
def read(p):return json.loads(p.read_bytes())
def digest(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def get(s):
 events=[json.loads(l) for l in (ev/(s+'-run.jsonl')).read_bytes().splitlines()]
 assert events[-1]['event']=='escape'
 return events
m=read(dist/'LIVS-P2.23-Win64.json')
assert m['source']=='382931bf78e3c1b30631ec0635511b02e5cdb856'
for f,r in m['masters'].items():assert digest((root/'master'/f).read_bytes())==r
p=dist/'LIVS-P2.23-Win64.zip'
assert digest(p.read_bytes())==m['zip']
with ZipFile(p) as z:
 assert not z.testzip() and sorted(z.namelist())==sorted(m['files'])
 for k,v in m['files'].items():assert digest(z.read(k))==v
print('PASS masters, ZIP, contents',m['zip'])
old=read(ev.parent/'wrist22/wrist-result.json')


prior=read(dist/'LIVS-P2.22-Win64.json')
assert {k for k in m['baked'] if m['baked'][k]!=prior['baked'][k]}=={'M.bin','F.bin','MX.bin','FX.bin'}
assert {k for k in m['masters'] if m['masters'][k]!=prior['masters'][k]}=={'Adults.blend','Forearm.blend'}
assert old['pck_sha256']!=m['files']['LIVS.pck']['sha256']
pids={old['pid']}
for s in ['wrist','full','restore','bench']:
 record=read(ev/(s+'-result.json'))
 for k in ['link_sha256','link_path','exe']:assert record[k]==old[k]
 assert record['exe'].startswith('D:') and record['build']==m['build'] and record['exit']==0 and record['last_event']=='escape'
 for ext in ['exe','pck']:assert record[ext+'_sha256']==m['files']['LIVS.'+ext]['sha256']
 e=get(s)[0]
 assert e['pid']==record['pid'] and e['build']==m['build'] and e['path']==record['exe'].replace(chr(92),'/')
 pids.add(record['pid'])
 print('PASS',s,e['pid'],e['path'],record['startup_ms'],'ms')
assert len(pids)==5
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
r=rows('segments')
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
def maximum(rs,k):return max(float(x[k]) for x in rs)
def minimum(rs,k):return min(float(x[k]) for x in rs)
for group in ['after']:
 skin=rows(group+'-skin')
 assert len(skin)==936
 collisions=sum(int(x['pairs'])>0 for x in skin)
 print(group,'skin samples',len(skin),'intersecting',collisions)
 if group=='after':assert collisions==0 and all(abs(float(x['floor_mm']))<2 for x in skin)
 path=rows(group)
 assert len(path)==2700 and len({(x['model'],x['lod'],x['profile'],x['step']) for x in path})==2700
 for x in path:
  assert abs(float(x['floor']))<=2 and max(float(x[k]) for k in ['elbow_length','fore_length'])<.1
  assert not int(x['hit'])
  if int(x['step'])>=50 and x['profile']!='8':
   assert float(x['gap'])<=2 and float(x['area'])*.04*.45>=.3924 and x['ok']=='1'
  if int(x['step'])==50 and x['profile']=='8':assert x['rejected']=='1' and x['ok']=='0'
 for tag in 'MF':
  for profile in ['0','reachable']:
   tests=[x for x in path if x['model']==tag and x['profile']!='8' and (profile!='0' or x['profile']=='0')]
   print(group,tag,profile,'peak/hold/end bend, step, wrist 05/95, elbow 05/95, min pad mm2',*[round(v,3) for v in [
    maximum(tests,'bend'),maximum([x for x in tests if x['step']=='50'],'bend'),maximum([x for x in tests if x['step']=='74'],'bend'),
    maximum(tests,'speed'),minimum(tests,'w05'),maximum(tests,'w95'),minimum(tests,'e05'),maximum(tests,'e95'),minimum([x for x in tests if int(x['step'])>=50],'area')]])
checks=[x for x in (folder/'hand.log').read_text().splitlines() if 'area ' in x]
assert len(checks)==64 and all(x.endswith('bad []') for x in checks)
print('PASS hand and dedicated forearm cases',len(checks),'x 81 steps')
ident=lambda x:(x['model'],x['lod'],x['profile'],x['step'])
previous={ident(r):r for r in rows('previous')}
fit={ident(r):r for r in rows('sections')}
assert len(previous)==len(fit)==936 and set(previous)==set(fit)
for tag in 'MF':
 for kind in ['previous','collapse','sections']:
  subset=[r for r in rows(kind) if r['model']==tag]
  assert len(subset)==468 and all(float(x['broken'])==0 for x in subset)
  ratio=[float(x['area'])/float(previous[ident(x)[:3]+('0',)]['area']) for x in subset]
  print('Sections',tag,kind,'area ratio min,max',round(min(ratio),4),round(max(ratio),4),'max dihedral',round(maximum(subset,'fold_max'),2))
  if kind=='sections':
   assert min(ratio)>.70 and max(ratio)<1.15
   assert maximum(subset,'fold_max')<maximum([x for x in previous.values() if x['model']==tag],'fold_max')
   assert min(minimum(subset,k)for k in ('middle','ring','little'))>3
assert (folder/'edit.log').read_text().splitlines()[-1]=='PASS isolated posed edit'
series=frames('wrist')
shots=read(ev/'wrist-stills.json')
assert {r['stage']:r['n'] for r in series if 'markers' in r}==shots
def at(name):return series[shots[name]]
def angle(u,v):
 return math.degrees(math.acos(np.clip(np.dot(u,v)/np.linalg.norm(u)/np.linalg.norm(v),-1,1)))
world=np.load(ev/'world.npz')
real=rows('real')
assert len(real)==len(shots)
for x in real:
 r=at(x['name'])
 assert r['n']==int(x['frame']) and int(x['inside'])==int(x['pairs'])==0 and abs(float(x['floor_mm']))<2,x
 model=r['models'][r['config']['selected']]
 assert model['sex']==x['model'] and model['lod']==int(x['lod'])
 h=model['world_sha']
 assert hashlib.sha256(world[h].tobytes()).hexdigest()==h
 assert abs(float(x['floor_mm'])-world[h][:,1].min()*1000)<.0001
print('PASS retained surfaces',len(real),'triangle-box interiors, ground height and disjoint-face intersections')
for r in series:
 model=r['models'][r['config']['selected']]
 data=r['arm']
 p={name:np.asarray(v) for name,v in data['joints'].items()}
 assert math.dist(p['HandL'],model['wrist'])<1e-6 and math.dist(p['ArmL'],model['arm'])<1e-6
 assert abs(angle(p['HandL']-p['ForeL'],p['Digit2L']-p['HandL'])-data['bend'])<.002
 assert abs(min(model['sole']))<.002 and r['contact'][1]==0,r['n']
 if r['grip']==2:
  assert max(abs(z) for z in r['contact'][0][:2])<=.002 and min(r['pinch']['area_mm2'])>=6
  assert r['pinch']['limit_n']>=r['pinch']['required_n']
  for i,point in enumerate(r['points']):
   d=np.array(point)-np.array(r['piece'])
   assert abs(d[0]-(1-2*i)*.016)<.002 and abs(d[1])<=.018001 and abs(d[2])<=.042501
dots=0
for tag in 'MF':
 for suffix in ('slip','refused','outside','blocked'):
  x=at(tag+'-'+suffix)
  assert x['grip']==5 and math.dist(x['piece'],(.255,1.07,.355))<.00001
  if suffix in ('slip','refused'):
   assert min(x['pinch']['area_mm2'])>=6 and x['pinch']['limit_n']<x['pinch']['required_n']
  else:
   assert max(x['pinch']['area_mm2'])==0 and x['models'][x['config']['selected']]['unreachable']
 for case in ['0','1','-broad','-slim']:
  prefix=tag+case+'-'
  rs=[r for r in series if r['stage'].startswith(prefix)]
  assert rs
  start=next(r for r in rs if r['grip']==2)
  active=[r for r in rs if r['grip']==2]
  end=active[-1]
  assert math.dist(start['piece'],(.255,1.07,.355))<1e-5 and math.dist(end['piece'],(.193,1.165,.397))<1e-5
  assert rs[-1]['grip']==4 and abs(rs[-1]['piece'][1]-.018)<1e-6
  assert math.dist(rs[-1]['arm']['joints']['HandL'],end['arm']['joints']['HandL'])>.06
  for parent,child in [('ArmL','ForeL'),('ForeL','HandL')]:
   lengths=[math.dist(r['arm']['joints'][parent],r['arm']['joints'][child]) for r in rs]
   assert np.ptp(lengths)<.0001
  if case in ['0','1']:
   assert all(r['models'][r['config']['selected']]['lod']==int(case) for r in rs)
   for stage_name in ('axis','lift'):
    r=at(prefix+stage_name)
    assert r['arm']['wide'] and r['arm']['overlay']
    im=np.asarray(Image.open(ev/(r['stage']+'.jpg'))).astype(float)
    for name in ('ArmL','ForeL','HandL','Digit2L'):
     x,y=map(round,r['arm']['projected'][name])
     assert 4<x<879 and 4<y<640
     color=[98,238,225] if name=='Digit2L' else [255,208,122]
     assert np.min(np.linalg.norm(im[y-3:y+4,x-3:x+4]-color,axis=2))<65,(name,x,y)
     dots+=1
  print('PASS',prefix,'frames',start['n'],end['n'],rs[-1]['n'],'bend max,hold,end',*[round(a,3) for a in (max(r['arm']['bend'] for r in rs),start['arm']['bend'],end['arm']['bend'])],'min pad mm2',round(min(min(r['pinch']['area_mm2']) for r in active),3))
print('PASS wrist projected pivots',dots,'and low friction and reach rejection')
comparisons={x['name']:x for x in real}
for tag in 'MF':
 for lod in '01':
  prefix=tag+lod+'-'
  x,y,z,g=[at(prefix+n) for n in ['elbow-base','elbow-fit','straight','grip']]
  for p,q in [(x,y),(z,g)]:
   assert not p['elbow']['corrected'] and q['elbow']['corrected']
   assert p['elbow']['center']==q['elbow']['center'] and p['span']==q['span']
   assert p['piece']==q['piece'] and p['grip']==q['grip']==2
   for key in ['ArmL','ForeL','HandL','Tip0L','Tip1L']:
    assert math.dist(p['arm']['joints'][key],q['arm']['joints'][key])<1.e-6
   assert p['pinch']['area_mm2']==q['pinch']['area_mm2']
   assert p['elbow']['close_up']==q['elbow']['close_up']==(p==x)
   dif=ImageChops.difference(Image.open(ev/(p['stage']+'.jpg')),Image.open(ev/(q['stage']+'.jpg'))).convert('L').crop((80,65,804,565))
   assert sum(dif.histogram()[15:])>150
  base,applied=[comparisons[v['stage']]for v in [x,y]]
  assert float(applied['fold_max'])<float(base['fold_max']) and float(applied['area'])>float(base['area'])
  assert all(float(applied[n])<float(base[n]) and float(applied[n])>3 for n in ('middle','ring','little'))
  for digit in ['Tip2L','Tip3L','Tip4L']:
   assert math.dist(g['arm']['joints'][digit],z['arm']['joints'][digit])>.002
  print('PASS matched arm',tag,lod,'angle',base['fold_max'],applied['fold_max'],'area',base['area'],applied['area'])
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
check_clip(ev/'P2.23.mp4',len(f)+len(restart),lookup)
lookup={n:title+'.jpg' for title,n in shots.items()}
check_clip(ev/'wrist.mp4',len(series),lookup)
checked=0
for line in (ev/'media.sha256').read_text().splitlines():
 expected,name=line.split('  ',1)
 assert hashlib.sha256((ev/name).read_bytes()).hexdigest()==expected,name
 checked+=1
print('PASS checksums',checked)
