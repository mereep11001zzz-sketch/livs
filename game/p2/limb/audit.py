"""Recheck the submitted archives, Windows traces, telemetry and media. No UI."""
from pathlib import Path
from zipfile import ZipFile
import json,hashlib,math,sys,subprocess,statistics
from PIL import Image,ImageChops,ImageStat
if not __debug__:raise RuntimeError('assertions required')
root=Path(__file__).resolve().parents[1]
version='P2.33'
ev=root/'evidence/limb33'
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
old=read(ev.parent/'gait33/gait-result.json')
if len(sys.argv)>2:
 def bones(name):
  p=Path(sys.argv[2])/(name+'.bin')
  assert digest(p.read_bytes())==m['baked'][p.name]
  with p.open('rb') as f:
   meta=json.loads(f.read(int.from_bytes(f.read(4),'little')))
   return {b[0]:b[2] for b in meta['bones']}
 for sex in 'MF':
  base=bones(sex)
  alt=bones(sex+'X')
  missing={'HandR','RollR'}|{f'{name}{j}R' for name in ('Digit','Tip') for j in range(5)}
  assert len(base)==42 and set(base)-set(alt)==missing and len(alt)==30
  for name in ['HandL','Digit0L','Tip0L','Digit1L','Tip1L','FootL','FootR']:
   assert math.dist(base[name],alt[name])<=.00005
  print('PASS',sex,'right hand/roll absent, left landmarks and ankles retained')
ids=set()
for label in ['burst','initial','extremities','restore']:
 record=read(ev/(label+'-result.json'))
 data=get(label)
 assert record['pid']==data[0]['pid'] and record['exit']==0
 assert record['exe'].replace(chr(92),'/')==data[0]['path']
 for k in ['link_sha256','link_path','exe','exe_sha256','pck_sha256','build']:assert record[k]==old[k]
 for ext in ['exe','pck']:assert record[ext+'_sha256']==m['files']['LIVS.'+ext]['sha256']
 assert record['build']==data[0]['build']==m['build']
 ids.add(record['pid'])
 print('PASS',label,record['pid'],record['exe'],record['startup_ms'],'ms')
assert len(ids)==4
for name in ['before','after','before-retry','after-retry']:
 assert (ev/(name+'.png')).read_bytes()==(ev.parent/'before.png').read_bytes()

def frames(s):
 f=[x for x in get(s) if x['event']=='frame']
 assert [x['n'] for x in f]==list(range(len(f)))
 return f
import csv,itertools,numpy as np
first=read(ev/'first.json')
initial=frames('initial')
bad=frames('burst')
assert bad[0]['config']!=first==bad[-1]['config']
print('FIRST RUN input mismatch',bad[0]['keys'],'corrected by F11',bad[-1]['config']==first)
assert initial[0]['keys']==['X','Y','Tab','X','Y','Y','Tab','F5','F10','F12']
assert first==initial[0]['config']==initial[-1]['config']==get('extremities')[1]['config']
print('PASS paced input, matching first save and second process draw')
hand=['Hand','PalmDepth','Digits','FingerPad','Thenar']
foot=['FootWidth','Instep','Toes','ToePad','Heel']
series=frames('extremities')
back=frames('restore')
assert list(map(len,[initial,series,back]))==[41,808,41]
for r in initial+series+back:
 assert r['config']['special']==[True,True] and r['config']['hair']==[1,2]
 assert [a['sex'] for a in r['models']]==['MX','FX']
 assert all(a['bones']==30 for a in r['models'])
for r in series:
 for model in r['models']:
  if model['visible']:assert set(model['pivots'])=={'HandL','Digit0L','Digit1L','Tip0L','Tip1L','FootL'}
print('PASS 30 bones and left-hand landmarks, hair and special form retained')
by_stage={s:list(seq) for s,seq in itertools.groupby(series,key=lambda r:r['stage'])}
for key in hand+foot:
 for label,num in [('min',-1),('base',0),('max',1)]:
  shot=by_stage[key+'-'+label]
  assert len(shot)==7 and all(r['config']['models']==[{key:num}]*2 for r in shot)
  assert all(r['config']['view']==(5 if key in hand else 6) for r in shot)
print('PASS ten isolated min/base/max comparisons')

edited=read(ev/'edited.json')
assert edited==by_stage['saved'][-1]['config']==back[0]['config']==back[-1]['config']
assert all(set(model)==set(hand+foot) for model in edited['models'])
assert by_stage['saved'][0]['grip']==2 and by_stage['saved'][-1]['blink']>.5
assert back[0]['grip']==0 and not back[0]['blink'] and not any(back[0]['pose'].values())
print('PASS edited hand and foot values survived independent restart without grip or blink')
soles=[]
for tag in ['MX0','MX1','FX0','FX1']:
 reach=by_stage[tag+'-reach']
 carry=by_stage[tag+'-carry']
 release=by_stage[tag+'-release']
 assert (reach[0]['models'][reach[0]['config']['selected']]['sex']==tag[:2])
 assert reach[0]['grip']==1 and reach[-1]['grip']==2
 assert all(x['grip']==2 for x in carry)
 assert release[0]['grip']==3 and release[-1]['grip']==4
 assert math.dist(reach[-1]['piece'],(.255,1.07,.355))<1e-4
 assert math.dist(carry[-1]['piece'],(.193,1.165,.397))<1e-4
 assert abs(release[-1]['piece'][1]-.018)<1e-5
 assert all(x['contact'][1]==0 for x in reach+carry+release)
 active=reach[0]['config']['selected']
 assert all(math.dist(x['piece'],(.255,1.07,.355))<1e-4 for x in reach)
 assert math.dist(release[-1]['piece'],release[-1]['models'][active]['wrist'])>.5
 assert all(math.dist(x['piece'][::2],carry[-1]['piece'][::2])<1e-4 for x in release)
 held=[x for x in reach+carry if x['grip']==2]
 if tag=='FX1':held+=by_stage['saved']
 assert all(x['grip']==2 and x['models'][active]['lod']==int(tag[-1]) for x in held)
 print('video',tag,held[0]['n']+41,held[-1]['n']+41,release[-1]['n']+41,'min force N',round(min(x['pinch']['limit_n'] for x in held),5))
 assert all(x['pinch']['limit_n']>=.3924 and min(x['pinch']['area_mm2'])>=6 for x in held)
 gap=max(abs(v)*1000 for x in held for v in x['contact'][0][:2])
 assert gap<=2
 print('PASS',tag,'hold',held[0]['n'],'through',held[-1]['n'],'released',release[-1]['n'],'max abs gap mm',round(gap,5),'min areas mm2',*[round(min(x['pinch']['area_mm2'][j] for x in held),3) for j in range(2)])
for r in series:
 if r['config']['view']!=6:continue
 for model in r['models']:
  if not model['visible']:continue
  heights=model['support_mm']
  assert abs(min(heights))<=2
  if 'walk' not in r['stage'] and 'stop' not in r['stage']:
   soles.extend(heights)
assert soles and max(map(abs,soles))<=2
print('PASS rear and forefoot support, peak static and squat height mm',round(max(soles),5))
geo=list(csv.DictReader((ev/'live.csv').open()))
expected={(r['n'],model['sex']+str(model['lod'])) for r in series for model in r['models'] if model['visible']}
assert len(expected)==len(geo) and expected=={(int(r['frame']),r['actor']) for r in geo}
for r in geo:
 x=series[int(r['frame'])]
 assert r['stage']==x['stage']
 assert all(int(r[k])==0 for k in ['foot_pairs','hand_pairs','inside']),r
 if x['config']['view']==6:assert abs(float(r['foot_y_mm']))<=2
with np.load(ev/'poses.npz') as poses:
 assert set(poses.files)=={x['surface_sha256'] for x in series}
 for sha in poses.files:assert hashlib.sha256(poses[sha].tobytes()).hexdigest()==sha
 print('PASS',len(poses.files),'distinct surface captures,',len(geo),'visible actor frames')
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

combined=[(label,x) for label,records in [('initial',initial),('extremities',series),('restore',back)] for x in records]
lookup={n:title+'.jpg' for title,n in read(ev/'stills.json').items()}
for n,path in lookup.items():
 label,row=combined[n]
 assert path==label+'-'+row['stage']+'.jpg'
check_clip(ev/'limb.mp4',len(combined),lookup)
checked=0
for line in (ev/'media.sha256').read_text().splitlines():
 expected,name=line.split('  ',1)
 assert hashlib.sha256((ev/name).read_bytes()).hexdigest()==expected,name
 checked+=1
print('PASS checksums',checked)
