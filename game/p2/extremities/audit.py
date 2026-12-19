"""Recheck the submitted archives, Windows traces, telemetry and media. No UI."""
from pathlib import Path
from zipfile import ZipFile
import json,hashlib,math,sys,subprocess,statistics
from PIL import Image,ImageChops,ImageStat
if not __debug__:raise RuntimeError('assertions required')
root=Path(__file__).resolve().parents[1]
version='P2.32'
ev=root/'evidence/distal32'
dist=root/'dist'
def read(p):return json.loads(p.read_bytes())
def digest(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def get(s):
 events=[json.loads(l) for l in (ev/(s+'-run.jsonl')).read_bytes().splitlines()]
 assert events[-1]['event']=='escape'
 return events
m=read(dist/f'LIVS-{version}-Win64.json')
assert m['source']=='7ecb8da3f6a1f0e54581e5db70f8d2d724e2154f'
for f,r in m['masters'].items():assert digest((root/'master'/f).read_bytes())==r
p=dist/f'LIVS-{version}-Win64.zip'
assert digest(p.read_bytes())==m['zip']
with ZipFile(p) as z:
 assert not z.testzip() and sorted(z.namelist())==sorted(m['files'])
 for k,v in m['files'].items():assert digest(z.read(k))==v
print('PASS masters, ZIP, contents',m['zip'])
old=read(ev.parent/'coverage31/groom-result.json')
prior=read(dist/'LIVS-P2.31-Win64.json')
assert {k for k in m['baked'] if m['baked'][k]!=prior['baked'][k]}=={'M.bin','F.bin','MX.bin','FX.bin'}
assert {k for k in m['masters'] if m['masters'][k]!=prior['masters'][k]}=={'Adults.blend','Forearm.blend'}
assert old['exe_sha256']==m['files']['LIVS.exe']['sha256']
assert old['pck_sha256']!=m['files']['LIVS.pck']['sha256']
pids={old['pid']}
for s in ['extremities','reload','full','restore','bench']:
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
hand=['Hand','PalmDepth','Digits','FingerPad','Thenar']
foot=['FootWidth','Instep','Toes','ToePad','Heel']
for group in ['32df','32dv']:
 data=list(csv.DictReader((where/(group+'-samples.csv')).open()))
 surface=list(csv.DictReader((where/(group+'-intersections.csv')).open()))
 assert len(data)==len(surface)==2360
 assert all(int(r['hand_pairs'])==int(r['foot_pairs'])==0 for r in surface)
 rest={(r['actor'],r['case']):r for r in surface if r['stage']=='rest'}
 assert len(rest)==180
 for actor in set(t[0] for t in rest):
  for k in hand+foot:
   for n in ['-1','-0.5','0.5','1']:
    r=rest[actor,k+n]
    local,remote=('hand_mm','foot_mm') if k in hand else ('foot_mm','hand_mm')
    assert float(r[local])>(1 if n.endswith('1') else .5)
    assert float(r[remote])<=.05
    for key,mask in [('Digits','proximal_mm'),('Toes','heel_mm'),('ToePad','heel_mm'),('Heel','toe_mm')]:
     if k==key:assert float(r[mask])<=.05
 for r in data:
  assert max(float(r[k]) for k in ('wrist','ankle','other'))<=.05
  heights=[float(r[k]) for k in ('rheel','rball','lheel','lball')]
  assert abs(min(heights))<=2
  if r['stage'] in ('rest','squat'):assert max(heights)<=2
  if r['hits']:assert int(r['hits'])==0
  if r['stage'].startswith(('hold','carry')):
   assert int(r['unreachable'])==0 and float(r['limit'])>=.04*9.81
   assert min(float(r[k]) for k in ('pad0','pad1'))>=6
   assert max(abs(float(r[k])) for k in ('thumb_gap','index_gap'))<=2
 print('PASS',group,len(data),'samples, independent regions and signed pad clearances')
challenge=read(where/'held-out.json')
assert challenge['seed']=='c9969702d28a673a59214d799e87ef8f156cb61c'
for j in range(8):
 entropy=hashlib.sha256((challenge['seed']+'-'+str(j)).encode()).digest()
 assert challenge['cases']['blind'+str(j)]==dict(zip(hand+foot,[(d%9-4)*.25 for d in entropy[:10]]))
for prefix in ('32blind','32blindX'):
 trials=list(csv.DictReader((where/(prefix+'-samples.csv')).open()))
 checks=list(csv.DictReader((where/(prefix+'-intersections.csv')).open()))
 assert len(trials)==len(checks)==648
 assert {r['case'] for r in trials}==set(challenge['cases'])
 assert all(int(r['foot_pairs'])==int(r['hand_pairs'])==0 for r in checks)
 for r in trials:
  if r['hits']:assert int(r['hits'])==0
  if r['stage'].startswith(('hold','carry')):
   assert float(r['limit'])>=.3924 and int(r['unreachable'])==0
   assert min(float(r[k]) for k in ('pad0','pad1'))>=6
   assert max(abs(float(r[k])) for k in ('thumb_gap','index_gap'))<=2
  if r['stage'] in ('rest','squat'):assert max(abs(float(r[k])) for k in ('rheel','rball','lheel','lball'))<=2
 print('PASS',prefix,len(trials),'samples including neutral controls')
series=frames('extremities')
back=frames('reload')
shots=read(ev/'extremities-stills.json')
assert all('edit-'+series[n]['stage']==s for s,n in shots.items())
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
for tag in ['M0','M1','F0','F1']:
 reach=by_stage[tag+'-reach']
 carry=by_stage[tag+'-carry']
 release=by_stage[tag+'-release']
 assert reach[0]['grip']==1 and reach[-1]['grip']==2
 assert all(x['grip']==2 for x in carry)
 assert release[0]['grip']==3 and release[-1]['grip']==4
 assert math.dist(reach[-1]['piece'],(.255,1.07,.355))<1e-4
 assert math.dist(carry[-1]['piece'],(.193,1.165,.397))<1e-4
 assert abs(release[-1]['piece'][1]-.018)<1e-5
 assert all(x['contact'][1]==0 for x in reach+carry+release)
 held=[x for x in reach+carry if x['grip']==2]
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

lookup={n:title+'.jpg' for title,n in read(ev/'stills.json').items()}
assert all(f[n]['stage'].replace('/','-')+'.jpg'==title for n,title in lookup.items())
lookup[len(f)+17]='restore.jpg'
check_clip(ev/(version+'.mp4'),len(f)+len(restart),lookup)
lookup={n:title+'.jpg' for title,n in shots.items()}
lookup[len(series)+17]='reload.jpg'
check_clip(ev/'extremities.mp4',len(series)+len(back),lookup)
checked=0
for line in (ev/'media.sha256').read_text().splitlines():
 expected,name=line.split('  ',1)
 assert hashlib.sha256((ev/name).read_bytes()).hexdigest()==expected,name
 checked+=1
print('PASS checksums',checked)
