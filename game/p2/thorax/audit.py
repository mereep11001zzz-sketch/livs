"""Recheck the submitted archives, Windows traces, telemetry and media. No UI."""
from pathlib import Path
from zipfile import ZipFile
import json,hashlib,math,sys,subprocess,statistics
from PIL import Image,ImageChops,ImageStat
if not __debug__:raise RuntimeError('assertions required')
root=Path(__file__).resolve().parents[1]
ev=root/'evidence/thorax19'
dist=root/'dist'
def read(p):return json.loads(p.read_bytes())
def digest(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def get(s):
 events=[json.loads(l) for l in (ev/(s+'-run.jsonl')).read_bytes().splitlines()]
 assert events[-1]['event']=='escape'
 return events
m=read(dist/'LIVS-P2.19-Win64.json')
assert m['source']=='87415dc92053ae25205430e2f9798b893774c6d7'
for f,r in m['masters'].items():assert digest((root/'master'/f).read_bytes())==r
p=dist/'LIVS-P2.19-Win64.zip'
assert digest(p.read_bytes())==m['zip']
with ZipFile(p) as z:
 assert not z.testzip() and sorted(z.namelist())==sorted(m['files'])
 for k,v in m['files'].items():assert digest(z.read(k))==v
print('PASS masters, ZIP, contents',m['zip'])
old=read(ev.parent/'thorax18/thorax-result.json')


assert old['pck_sha256']!=m['files']['LIVS.pck']['sha256']
pids={old['pid']}
for s in ['thorax','reload','full','restore','bench']:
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
from surface import samples,restore
from sweep import keys
def table(name):
 with (root/'thorax'/name).open() as file:return list(csv.DictReader(file))
pre=table('fold.csv')
final=table('corners.csv')
assert len(pre)==len(final)==2130
assert [list(x.values())[:12] for x in pre]==[list(x.values())[:12] for x in final]
assert sum(int(x['support_self'])>0 for x in pre)==8
assert all(not any(map(int,list(x.values())[12:21])) for x in final)
for sex in 'MF':
 assert len({tuple(x[k] for k in keys) for x in final if x['tag']==sex and x['test']=='corner'})==1024
r=table('regional.csv')
assert len(r)==1512 and all(int(x['pairs'])==0 and float(x['residual_mm'])==0 and float(x['error_ml'])<1 for x in r)
assert (root/'thorax/motion.log').read_text().count('61 poses 0 intersections')==4
raised=table('raise-after.csv')
prior=table('raise-before.csv')
assert len(raised)==len(prior)==88 and sum(int(x['fan_skin'])>0 for x in prior)==56
assert all(not any(map(int,list(x.values())[4:])) for x in raised)
assert [list(x.values())[:4] for x in raised]==[list(x.values())[:4] for x in prior]
print('PASS 88 arm lift samples including attachment fan vs bone, skin, support')
print('PASS 2130 anterior and skin cases, 1512 regional tests and 244 baseline full-body poses')
series=frames('thorax')
back=frames('reload')
shots=read(ev/'body-stills.json')
vsave=read(ev/'body-saved.json')
assert vsave==series[-1]['config']==back[0]['config']==back[-1]['config']
assert not any(back[0]['pose'].values()) and not back[0]['blink'] and not back[0]['grip'] and vsave['view']==10
assert [p['ChestHeight'] for p in vsave['models']]==[-.75,.25]
s=samples()
for i in range(2):
 assert s['save']['models'][i]['parts'][0]==back[17]['models'][i]['surface_sha']==back[-1]['models'][i]['surface_sha']
 assert (s['mixed']['models'][i]['parts']==s['isolated']['models'][i]['parts'])==(i==1)
 assert s['mixed']['models'][i]['parts']==s['mixed-cut']['models'][i]['parts']
 assert all(s[k]['models'][i]['parts']==s['mixed']['models'][i]['parts'] for k in ['ribs','fan','fascia'])
 # Match endpoints relative to their own actor origin so framing does not count as motion.
 def points(k):
  person=s[k]['models'][i]
  return np.array(person['attachments'])-person['pos']
 assert np.linalg.norm(points('raise')[1::2]-points('down')[1::2],axis=1).min()>.01
 assert np.linalg.norm(points('down')-points('save'),axis=1).max()<.00001
 print('PASS',i,'attachment excursion mm',np.round(np.linalg.norm(points('raise')[1::2]-points('down')[1::2],axis=1)*1000,2))
assert [s[k]['layer'] for k in ['mixed','ribs','fan','fascia']]==[0,1,2,3]
print('PASS paired skin buffers after separate process restore and isolation')
for k in keys:
 for setting in [-4,2,4]:
  row=s[k+str(setting)]
  for person in row['config']['models']:
   assert person[k]==setting/4 and not any(v for key,v in person.items() if key!=k)
 assert s[k+'-cut']['chart'] and not s[k+'4']['chart']
 assert all(p['lod']==1 for p in s[k+'-far']['models'])
with np.load(ev/'layers.npz',allow_pickle=False) as file:
 unique=set()
 for name,row in s.items():
  for m0 in row['models']:
   unique.update(m0['parts'])
   list(restore(file,m0))
 for i in range(2):
  base=s['rest']['models'][i]['parts']
  for k in keys:
   test=s[k+'4']['models'][i]['parts']
   delta=[j for j in range(4) if base[j]!=test[j]]
   expected=[0,1,2,3] if k.startswith('Rib') else [0,3] if k.startswith('Chest') else [0,2,3]
   assert delta==expected,(i,k,delta)
   assert s[k+'-cut']['models'][i]['parts']==test
   assert s[k+'-far']['models'][i]['parts'][1:]==test[1:]
   v=list(restore(file,s[k+'4']['models'][i]))[0][0]
   orig=list(restore(file,s['rest']['models'][i]))[0][0]
   off=(orig[:,1]<830)|(orig[:,1]>1490)|(abs(orig[:,0])>205)
   assert np.array_equal(v[off],orig[off]),(i,k)
 print('PASS',len(unique),'recovered buffers; 10 controls with layer-specific changes')
for filename,count in [('hair-base',432),('hair-large',432),('hair-replay',2592),('hair-win',2592)]:
 hair=table(filename+'.csv')
 assert len(hair)==count
 assert all(not any(int(x[k]) for k in ['shaft_pairs','lining_pairs','roots_gt_1mm']) for x in hair)
 print('PASS',filename,count,'excluding root segment; max attachment distance mm',max(float(x['max_root_mm']) for x in hair))
 assert max(float(x['max_root_mm']) for x in hair)<=1
assert any(int(x['shaft_pairs']) for x in table('hair-failure.csv'))
assert [int(x['frame']) for x in table('hair-earlier.csv') if int(x['shaft_pairs'])]==[13,14]
batches=[[e for e in series if e['stage'].startswith('long'+str(lod))] for lod in range(2)]
for lod,batch in enumerate(batches):
 assert len(batch)==72 and max(abs(row['turn']) for row in batch)>.60 and abs(batch[-1]['turn'])<1e-5
 assert all(x['config']['hair']==[2,2] and min(x['clearance'])>.1 for x in batch)
 for r in hair:
  if int(r['rig_lod'][1])!=lod or r['profile']!='-1' or r['style']!='2':continue
  row=batch[int(r['frame'])]
  assert abs(float(r['yaw'])-row['turn'])<.00001 and abs(float(r['blink'])-row['blink'])<.0001
  assert abs(float(r['lag'])-row['models']['MF'.index(r['rig_lod'][0])]['swing'])<.00001
print('PASS long-hair movement linked to both LOD records')

sections=table('sections.csv')
assert len(sections)==2*len(shots)
assert all(not any(int(x[k]) for k in ['bone_fan','fan_pad','fan_skin','pad_skin','pad_self']) for x in sections)
checks=['depth_skin','ribwidth','depth_pec','depth_skin','supportwidth','supporty','supportx','front_bias','belly','waist']
for sex in 'MF':
 q={x['stage']:x for x in sections if x['model']==sex}
 assert len(q)==len(shots)
 for name in q:
  row=q[name]
  assert int(row['lod'])==s[name]['models']['MF'.index(sex)]['lod']
  a,b,c=[float(row[k]) for k in ['depth_pec','depth_support','depth_skin']]
  assert 0<a<b<c,(sex,name,a,b,c)
 for key,metric in zip(keys,checks):
  frames4=[q[r] for r in (key+'-4','rest',key+'2',key+'4')]
  values=[float(row[metric]) for row in frames4]
  assert all(y>x for x,y in zip(values,values[1:])),(sex,key,metric,values)
  print(sex,key,metric,'-1 0 +0.5 +1 mm',*values)
print('PASS all Win64 stages, anterior material order and direction of ten controls')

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
check_clip(ev/'P2.19.mp4',len(f)+len(restart),lookup)
lookup={n:title+'.jpg' for title,n in shots.items()}
lookup[len(series)+17]='reload.jpg'
check_clip(ev/'thorax.mp4',len(series)+len(back),lookup)
checked=0
for line in (ev/'media.sha256').read_text().splitlines():
 expected,name=line.split('  ',1)
 assert hashlib.sha256((ev/name).read_bytes()).hexdigest()==expected,name
 checked+=1
print('PASS checksums',checked)
