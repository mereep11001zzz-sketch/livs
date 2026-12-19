"""Recheck the submitted archives, Windows traces, telemetry and media. No UI."""
from pathlib import Path
from zipfile import ZipFile
import json,hashlib,math,sys,subprocess,statistics
from PIL import Image,ImageChops,ImageStat
if not __debug__:raise RuntimeError('assertions required')
root=Path(__file__).resolve().parents[1]
ev=root/'evidence/groom13'
dist=root/'dist'
def read(p):return json.loads(p.read_bytes())
def digest(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def get(s):
 events=[json.loads(l) for l in (ev/(s+'-run.jsonl')).read_bytes().splitlines()]
 assert events[-1]['event']=='escape'
 return events
m=read(dist/'LIVS-P2.13-Win64.json')
assert m['source']=='8dd6150778707fa687a1b095c096a3c19a0fccd0'
for f,r in m['masters'].items():assert digest((root/'master'/f).read_bytes())==r
p=dist/'LIVS-P2.13-Win64.zip'
assert digest(p.read_bytes())==m['zip']
with ZipFile(p) as z:
 assert not z.testzip() and sorted(z.namelist())==sorted(m['files'])
 for k,v in m['files'].items():assert digest(z.read(k))==v
print('PASS masters, ZIP, contents',m['zip'])
old=read(ev.parent/'groom12/groom-result.json')
assert (root/'motion/motion11.log').read_text().count('61 poses 0 intersections')==4
assert (root/'motion/drift11.log').read_text().count('drift (mm) 0.0 ')==4
assert old['pck_sha256']!=m['files']['LIVS.pck']['sha256']
pids={old['pid']}
for s in ['groom','pinch','full','restore','bench']:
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
assert len([r for r in (ev.parent/'grip11/scan.txt').read_text().splitlines() if r.endswith('bad []')])==64
assert (ev.parent/'grip11/self.txt').read_text().count('41 poses 0 intersections')==4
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

pinch=frames("pinch")
assert len(pinch)==954
for r in pinch:
 assert r['contact'][1]==0
 p=r['pinch']
 if r['grip']==2:
  assert min(p['area_mm2'])>=6 and p['limit_n']>=p['required_n'] and p['mu']==.45
  assert max(map(abs,r['contact'][0][:2]))<.00005
 if r['grip']==5:assert p['mu']==.015 and p['limit_n']<p['required_n']
for person in range(2):
 cases=[r for r in pinch if r['config']['selected']==person]
 assert len(cases)==477
 for lod in range(2):
  subset=[r for r in cases if r['models'][person]['lod']==lod]
  for stage in ['lift','Hand-move','Digits-move','combined-move'] if not lod else ['lift']:
   rows=[r for r in subset if r['stage']==stage]
   assert len(rows)>=25 and all(r['grip']==2 for r in rows)
   assert math.dist(rows[-1]['piece'],(.193,1.165,.397))<1e-4
   assert math.dist(subset[subset.index(rows[-1])+26]['piece'],(.193,.018,.397))<1e-4
   print('contact mm2 min','MF'[person],lod,stage,[round(min(r['pinch']['area_mm2'][j] for r in rows),2) for j in range(2)])
  if not lod:
   for stage,opt in [('Hand',{'Hand':1}),('Digits',{'Digits':1}),('combined',{'Hand':.75,'Digits':-.75})]:
    assert next(r for r in subset if r['stage']==stage)['config']['models'][person]==opt
   denied=[r for r in subset if r['stage']=='denied']
   assert len(denied)==5 and all(r['grip']==5 and math.dist(r['piece'],(.255,1.07,.355))<1e-4 for r in denied)
   for r in denied:
    assert min(r['pinch']['area_mm2'])>=6 and max(map(abs,r['contact'][0][:2]))<.00005
print("PASS friction control with unchanged geometry, 954 frames")
import csv,collections,numpy as np
tests=root/'groom'
def table(p):
 with p.open(encoding='utf8',newline='') as fp:return list(csv.DictReader(fp))
g=frames('groom')
by_stage=collections.defaultdict(list)
for r in g:by_stage[r['stage']].append(r)
assert len(g)==1727 and len(by_stage['bare'])==2
for amount in (-1,0,1):
 for r in by_stage['brow-'+str(amount)]:
  for x in r['config']['models']:assert x.get('Brow',0)==x.get('Lid',0)==amount
assert (tests/'brow-fixed.log').read_text().count('54/54')==4
for name,n in [('after',432),('replay',2592)]:
 results=table(tests/(name+'.csv'))
 assert len(results)==n
 ids=set()
 for r in results:
  i='MF'.index(r['rig_lod'][0])
  lod=int(r['rig_lod'][1])
  opt=int(r['profile'])
  style=int(r['style'])
  j=int(r['frame'])
  ids.add((i,lod,opt,style,j))
  assert int(r['roots'])==[720,314][lod]
  assert float(r['max_root_mm'])<=1 and all(int(r[k])==0 for k in ['shaft_pairs','lining_pairs','roots_gt_1mm'])
  if name!='replay':continue
  block=by_stage[f'swing-{style}-{lod}-{opt}']
  assert len(block)==72
  q=block[j]
  assert q['config']['hair']==[style,style] and q['config']['pair']
  obs=q['models'][i]
  assert obs['lod']==lod and obs['visible']
  assert q['config']['models'][i].get('Skull',0)==q['config']['models'][i].get('Ear',0)==opt
  assert abs(float(r['yaw'])-q['turn'])<.00001
  assert abs(float(r['lag'])-obs['swing'])<.00001
  assert abs(float(r['blink'])-q['blink'])<.0001 and abs(float(r['jaw'])-q['pose']['74'])<.0001
  assert abs(math.sin(q['turn'])*(1+.05*opt)-obs['head'][0])<.00001
  if j==71:
   assert abs(obs['swing'])<.002 and q['turn']==0.
   assert max(abs(x['turn']) for x in block)>.6 and max(x['blink'] for x in block)>.97
 assert len(ids)==n
 print('PASS',name,n,'skin comparisons; worst root mm',max(float(r['max_root_mm']) for r in results),'binding interval excluded')
assert any(int(r['shaft_pairs']) for r in table(tests/'before.csv'))
for mode in range(3):
 with Image.open(ev/'coverage'/f'mode{mode}.png') as im:
  a=np.array(im)[:,:,:3].astype(float);h,w=a.shape[:2]
  means=[a[h//2-100:h//2+100,int(w*x)-80:int(w*x)+80].mean() for x in [.1,.3,.5,.7,.9]]
  ratios=(np.array(means)-means[0])/(means[-1]-means[0])
  expected=[0,0,1,1,1] if mode==0 else np.arange(5)*.25
  assert abs(ratios-expected).max()<.015 and means[-1]-means[0]>200
  print("PASS coverage test",mode,ratios.round(3).tolist())
assert len(table(ev/'optics.csv'))==18
raw={name:sha for sha,name in (r.split('  ') for r in (ev/'png.sha256').read_text().splitlines())}
assert len(raw)==306
for r in table(ev/'optics.csv'):
 stage='-'.join(r[k] for k in ['style','lod','mode'])
 a=by_stage['optic-'+stage]
 b=by_stage['reverse-'+stage]
 assert len(a)==16 and len(b)==2
 assert a[8]['config']==b[-1]['config']
 assert a[0]['n']==int(r['first']) and a[-1]['n']==int(r['last'])
 for q in [a[8],b[-1]]:
  fn='%04d.png'%q['n']
  assert raw[fn]==hashlib.sha256((ev/'frames'/fn).read_bytes()).hexdigest()
print('PASS 18 paired optical sequences, 36 lossless reference captures')
lookup={int(p.stem):p.name for p in ev.glob('*.jpg') if p.stem.isdigit()}
assert len(lookup)==8
for name,n in read(ev/'stills.json').items():
 assert f[n]['stage'].replace('/','-')==name
 lookup[n+len(pinch)]=name+'.jpg'
video=ev/'P2.13.mp4'
count=len(pinch)+len(f)+len(restart)
max_mae=0.
for p in ev.rglob('*'):
 if p.suffix in ('.jpg','.png'):
  with Image.open(p) as im:im.load()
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
video=ev/'hair.mp4'
count=len(g)
lookup={n:name+'.jpg' for name,n in read(ev/'hair-stills.json').items()}
max_mae=0.
for p in ev.rglob('*'):
 if p.suffix in ('.jpg','.png'):
  with Image.open(p) as im:im.load()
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
checked=0
for line in (ev/'media.sha256').read_text().splitlines():
 expected,name=line.split('  ',1)
 assert hashlib.sha256((ev/name).read_bytes()).hexdigest()==expected,name
 checked+=1
print('PASS checksums',checked)
