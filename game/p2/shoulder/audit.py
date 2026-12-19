"""Recheck the submitted archives, Windows traces, telemetry and media. No UI."""
from pathlib import Path
from zipfile import ZipFile
import json,hashlib,math,sys,subprocess,statistics
from PIL import Image,ImageChops,ImageStat
if not __debug__:raise RuntimeError('assertions required')
root=Path(__file__).resolve().parents[1]
ev=root/'evidence/shoulder29'
dist=root/'dist'
def read(p):return json.loads(p.read_bytes())
def digest(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def get(s):
 events=[json.loads(l) for l in (ev/(s+'-run.jsonl')).read_bytes().splitlines()]
 assert events[-1]['event']=='escape'
 return events
m=read(dist/'LIVS-P2.29-Win64.json')
assert m['source']=='15f7bf01b7c7769e9674c3200074c4ac8f4fd062'
for f,r in m['masters'].items():assert digest((root/'master'/f).read_bytes())==r
p=dist/'LIVS-P2.29-Win64.zip'
assert digest(p.read_bytes())==m['zip']
with ZipFile(p) as z:
 assert not z.testzip() and sorted(z.namelist())==sorted(m['files'])
 for k,v in m['files'].items():assert digest(z.read(k))==v
print('PASS masters, ZIP, contents',m['zip'])
old=read(ev.parent/'joint25/joint-result.json')


prior=read(dist/'LIVS-P2.25-Win64.json')
assert {k for k in m['baked'] if m['baked'][k]!=prior['baked'][k]}=={'M.bin','F.bin','MX.bin','FX.bin'}
assert {k for k in m['masters'] if m['masters'][k]!=prior['masters'][k]}=={'Adults.blend'}
assert old['pck_sha256']!=m['files']['LIVS.pck']['sha256']
trial=read(root/'shoulder/trial26/shoulder-result.json')
assert trial['build']=='P2.26' and trial['pck_sha256']!=m['files']['LIVS.pck']['sha256']
assert all(trial[k]==old[k] for k in ['exe','exe_sha256','link_path','link_sha256'])
pids={old['pid'],trial['pid']}
for s in ['shoulder','full','restore','bench']:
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
series=frames('shoulder')
shots=read(ev/'shoulder-stills.json')
batch=dict(np.load(ev/'edges.npz'))
def read_lengths(v):return np.linalg.norm(v[:,1]-v[:,0],axis=1)
refs={}
for actor in ['M0','M1','F0','F1']:
 v=batch[actor+'rest'].astype(float)
 pivot=batch[actor[0]+'pivot']*1000
 t=batch[actor+'faces']
 e=np.stack([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]],axis=1).reshape(-1,2)
 left,right=e.T
 a,b=v[left],v[right]
 center=pivot-np.array([0,81,0])
 idx=(left<right)&(a[:,0]>=0)&(np.linalg.norm(a-b,axis=1)>=1.)&(np.linalg.norm((a+b)/2-center,axis=1)<80)
 refs[actor]=v[e[idx]]
assert len(series)==984 and len(shots)==60
for name,n in shots.items():
 assert series[n]['stage']==name
for i,r in enumerate(series):
 key,suffix=r['stage'].split('-')
 actor=r['models'][r['config']['selected']]
 assert actor['sex']==key[0] and actor['lod']==int(key[1]) and r['shoulder']
 v=batch[str(i)].astype(float)*1000
 delta=np.array(r['elbow'])-np.array(actor['arm'])
 degrees=np.degrees(np.arccos(np.clip(-delta[1]/np.linalg.norm(delta),-1,1)))
 assert abs(degrees-r['lift_deg'])<.001
 if suffix in ['bone','muscle','support','skin'] or suffix=='raised' and i==shots[r['stage']]:
  assert abs(degrees-90)<.001
 if suffix=='rest':assert np.max(abs(v-refs[key]))<.005
 ratios=np.sort(read_lengths(v)/read_lengths(refs[key]))
 n=len(ratios)
 points=[n,ratios[0],ratios[int(n*.05)],ratios[int(n*.95)],ratios[-1]]
 assert np.max(abs(np.array(points)-r['axilla']))<.0002,(i,points,r['axilla'])
 if suffix in ['carry','edges']:
  assert r['grip']==2 and r['contact'][1]==0 and max(map(abs,r['contact'][0][:2]))<.002
 if suffix=='edges':assert math.dist(r['piece'],(.193,1.165,.397))<.0001
for actor in refs:
 by=lambda name:series[shots[actor+'-'+name]]
 assert by('release')['grip']==4 and abs(by('release')['piece'][1]-.018)<.0001
 assert by('raised')['edges'] and by('edges')['edges']
 assert [by(name)['layer'] for name in ['bone','muscle','support','skin']]==[1,2,3,0]
 assert by('raised')['pose']['82']>.999 and by('down')['pose']['82']==0
 a=[r['axilla'] for r in series if r['stage'].startswith(actor)]
 print(actor,len(a),'frames',len(refs[actor]),'edges, p05 min',round(min(p[2]for p in a),4),'p95 max',round(max(p[3]for p in a),4),'peak',round(max(p[4]for p in a),4))
 print('off-target frames',[(r['stage'],r['n'])for r in series if r['stage'].startswith(actor)and (r['axilla'][2]<.75 or r['axilla'][3]>1.50)][:12])
previous=list(csv.DictReader((root/'shoulder/trial26/record.csv').open()))
assert len(previous)==len(series)
for r,p in zip(series,previous):
 assert r['stage']==p['stage'] and int(p['frame'])==r['n']
 assert abs(float(p['gait'])-r['gait'])<1e-6 and abs(float(p['stroke'])-r.get('pinch',{}).get('stroke',0))<1e-6
print('Out of band before, after',sum(float(p['p95'])>1.5 or float(p['p05'])<.75 for p in previous),sum(r['axilla'][2]<.75 or r['axilla'][3]>1.5 for r in series))
print('PASS every recorded edge ratio and frame, full pose transitions and grip')
for name,count in [('report',208),('motion',72),('retract',832),('raised',88)]:
 rows=list(csv.DictReader((root/'shoulder'/(name+'.csv')).open()))
 assert len(rows)==count
 print(name,count,'cases with overlaps',{k:sum(int(r[k])>0 for r in rows) for k in 'bone muscle support bb mm ss mb sb sm self'.split()if k in rows[0]})
 assert all(all(int(r[k])==0 for k in 'bone muscle support bb mm ss mb sb sm self'.split()if k in r)for r in rows)
 if name in ['raised','retract']:print('edge range',min(float(r['p05'])for r in rows),max(float(r['p95'])for r in rows))
final=[r for r in csv.DictReader((root/'shoulder/retract.csv').open())if not r['state'].startswith('raise')]+list(csv.DictReader((root/'shoulder/raised.csv').open()))
assert len({(r['tag'],r['lod'],r['state'],r['shape']) for r in final})==832
assert all(.75<=float(r['p05'])<=float(r['p95'])<=1.5 for r in final)
for r in csv.DictReader((root/'shoulder/elevation.csv').open()):
 if r['state'] in ['raise','both']:assert abs(float(r['angle_deg'])-90.)<.001
print('PASS 832 distinct samples including 88 rechecked lift positions and 90 degrees on both arms')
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
check_clip(ev/'P2.29.mp4',len(f)+len(restart),lookup)
lookup={n:title+'.jpg' for title,n in shots.items()}
check_clip(ev/'shoulder.mp4',len(series),lookup)
checked=0
for line in (ev/'media.sha256').read_text().splitlines():
 expected,name=line.split('  ',1)
 assert hashlib.sha256((ev/name).read_bytes()).hexdigest()==expected,name
 checked+=1
print('PASS checksums',checked)
