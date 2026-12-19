"""Recheck the submitted archives, Windows traces, telemetry and media. No UI."""
from pathlib import Path
from zipfile import ZipFile
import json,hashlib,math,sys,subprocess,statistics
from PIL import Image,ImageChops,ImageStat
if not __debug__:raise RuntimeError('assertions required')
root=Path(__file__).resolve().parents[1]
version='P2.36'
ev=root/'evidence/foot36'
dist=root/'dist'
def read(p):return json.loads(p.read_bytes())
def digest(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def get(s):
 events=[json.loads(l) for l in (ev/(s+'-run.jsonl')).read_bytes().splitlines()]
 assert events[-1]['event']=='escape'
 return events
m=read(dist/f'LIVS-{version}-Win64.json')
assert m['source']=='ab0bb645a65f18ba836f1c99efc80866543bce03'
for f,r in m['masters'].items():assert digest((root/'master'/f).read_bytes())==r
p=dist/f'LIVS-{version}-Win64.zip'
assert digest(p.read_bytes())==m['zip']
with ZipFile(p) as z:
 assert not z.testzip() and sorted(z.namelist())==sorted(m['files'])
 for k,v in m['files'].items():assert digest(z.read(k))==v
print('PASS masters, ZIP, contents',m['zip'])
old=read(ev.parent/'digits35/full-result.json')
prior=read(dist/'LIVS-P2.35-Win64.json')
assert {k for k in m['baked'] if m['baked'][k]!=prior['baked'][k]}=={'M.bin','F.bin'}
assert {k for k in m['masters'] if m['masters'][k]!=prior['masters'][k]}=={'Adults.blend'}
assert old['exe_sha256']==m['files']['LIVS.exe']['sha256']
assert old['pck_sha256']!=m['files']['LIVS.pck']['sha256']
pids={old['pid']}
for s in ['foot','reload','full','restore','bench']:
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
 assert last('forearm')['models'][i]['bones']==last('FRONT')['models'][i]['bones']-18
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
sys.path.insert(0,str(root/"framing"))
from edges import edges
def rows(path):return list(csv.DictReader(path.open()))
groups={'foot':{}}
group=rows(ev/'base.csv')
assert len(group)==120
assert all(min(int(x[k]) for k in ['left','top','right','bottom'])>=24 for x in group)
groups['base']={int(x['frame']):x for x in group}
foot=frames('foot')
reloaded=frames('reload')
assert len(foot)==521 and len(reloaded)==41
traces={name:list(chunk) for name,chunk in itertools.groupby(foot,key=lambda r:r['stage'])}
for i,angle in enumerate(('medial','sole','dorsal')):
 selected=[traces[angle+'-'+layer][-1] for layer in ('skin','bones','flexors','pads')]
 assert all(x['camera']==i and x['layer']==j for j,x in enumerate(selected))
 assert all(x['config']==selected[0]['config'] and x['span']==selected[0]['span'] for x in selected)
 assert len({x['surface_sha256'] for x in selected[:3]})==1
assert traces['orbit'][-1]['config']['zoom']<1
for lod,name in enumerate(('near','far')):
 assert all(x['lod']==lod for x in traces[name+'-squat'][-1]['models'])
 assert traces[name+'-squat'][-1]['pose']['67']==1 and not traces[name+'-recover'][-1]['pose']['67']
 assert traces[name+'-walk'][-1]['step']['state']==2 and not traces[name+'-stand'][-1]['step']['state']
 assert traces[name+'-pads'][-1]['layer']==3 and traces[name+'-pads'][-1]['config']==traces[name+'-edit'][-1]['config']
save=read(ev/'edited.json')
assert save==traces['saved'][-1]['config']==reloaded[0]['config']==reloaded[-1]['config']
assert traces['saved'][0]['pose']['67']>.99 and not any(reloaded[0]['pose'].values())
assert all(len(edits)==6 for edits in save['models']) and save['models'][0]!=save['models'][1]
print('PASS layer toggles, squat, walking, edits, restart and pose reset')
for name,count in [('static',728),('new',128)]:
 trials=rows(ev/(name+'.csv'))
 assert len(trials)==count and len(set((x['sex'],x['side'],x['lod'],x['case']) for x in trials))==count
 assert all(x['internal']==x['skin']==x['outside']=='0' and float(x['minwall_mm'])>0 for x in trials)
 print('PASS',name,count,'foot samples. Minimum internal vertex distance to skin mm',min(float(x['minwall_mm']) for x in trials))
stress=rows(ev/'sweep.csv')
assert len(stress)==428 and all(int(r['poses'])==147 and int(r['crossed'])==0 for r in stress)
print('PASS shin/talus transferred poses',sum(int(x['poses']) for x in stress),'min vertex gap',min(float(r['min_vertex_gap']) for r in stress))
arch=rows(ev/'arch.csv')
assert len(arch)==64
for key,chunk in itertools.groupby(arch,key=lambda r:(r['sex'],r['side'],r['lod'])):
 a={x['column']:x for x in chunk}
 for k in ['sole','bone_floor']:assert float(a['inner'][k])>float(a['outer'][k])
 pads=[float(a['Ball'+str(i)]['pad_height'])for i in range(1,6)]
 assert min(pads[1:3])>max(pads[0],*pads[3:])
 print('PASS arches',key,a['inner']['sole'],a['outer']['sole'],'supports',pads)
with np.load(ev/'foot.npz',allow_pickle=False) as ar:
 assert set(ar.files)=={e['surface_sha256'] for e in foot}
 for sha in ar.files:assert hashlib.sha256(ar[sha].tobytes()).hexdigest()==sha
geo=rows(ev/'live.csv')
assert [(int(r['frame']),r['stage'],r['sex'],r['side'],int(r['lod'])) for r in geo]==[(x['n'],x['stage'],a['sex'],side,a['lod']) for x in foot for a in x['models'] for side in 'LR']
assert all(x['skin']==x['shin']==x['fold']=='0' for x in geo)
assert all(float(x['rig_error'])<.001 for x in geo if x['rig_error'])
assert all(bool(x['rig_error'])==(foot[int(x['frame'])]['layer']==3) for x in geo)
assert all(float(x[k])>=-.001 for x in geo for k in ('heel','ball'))
for tag in 'MF':
 for lod in '01':
  items=[x for x in geo if x['sex']==tag and x['lod']==lod]
  for state in ['1','0']:
   sample=[x for x in items if x['support']==state]
   peak=[max(abs(float(x[k]))for x in sample)for k in ('heel','ball')]
   assert max(peak)<2 if state=='1' else min(peak)>50
   print('PASS',tag,lod,'stance' if state=='1' else 'swing',len(sample),'heel, ball mm',peak)
print('PASS',len(geo),'feet, dynamic skin and shin. Bone and pad array error mm',max(float(x['rig_error']) for x in geo if x['rig_error']))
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
lookup={n:title+'.jpg' for title,n in read(ev/'foot-stills.json').items()}
assert all('foot-'+foot[n]['stage']+'.jpg'==title for n,title in lookup.items())
lookup[len(foot)+17]='reload.jpg'
check_clip(ev/'foot.mp4',len(foot)+len(reloaded),lookup,'foot',0)
checked=0
for line in (ev/'media.sha256').read_text().splitlines():
 expected,name=line.split('  ',1)
 assert hashlib.sha256((ev/name).read_bytes()).hexdigest()==expected,name
 checked+=1
print('PASS checksums',checked)
