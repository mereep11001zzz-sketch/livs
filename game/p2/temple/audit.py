"""Recheck the submitted archives, Windows traces, telemetry and media. No UI."""
from pathlib import Path
from zipfile import ZipFile
import json,hashlib,math,sys,subprocess,statistics
from PIL import Image,ImageChops,ImageStat
if not __debug__:raise RuntimeError('assertions required')
root=Path(__file__).resolve().parents[1]
import csv
lower='--lower' in sys.argv
if lower:sys.argv.remove('--lower')
version='P2.52d' if lower else 'P2.51d'
folder='lower52' if lower else 'temple51'
ev=root/'evidence'/folder
dist=root/'dist'
def read(p):return json.loads(p.read_bytes())
def digest(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def get(s):
 events=[json.loads(l) for l in (ev/(s+'-run.jsonl')).read_bytes().splitlines()]
 assert events[-1]['event']=='escape'
 return events
m=read(dist/f'LIVS-{version}-Win64.json')
assert m['source']==('b6af17c0bf451006ce5495de572753f5ba545408' if lower else 'fdc22826a3e32940af42871a61f3c67a0cc2c24c')
for f,r in m['masters'].items():assert digest((root/'master'/f).read_bytes())==r
p=dist/f'LIVS-{version}-Win64.zip'
assert digest(p.read_bytes())==m['zip']
with ZipFile(p) as z:
 assert not z.testzip() and sorted(z.namelist())==sorted(m['files'])
 for k,v in m['files'].items():assert digest(z.read(k))==v
print('PASS masters, ZIP, contents',m['zip'])
old=read(ev.parent/('temple51' if lower else 'cranial50')/'full-result.json')
prior=read(dist/('LIVS-P2.51d-Win64.json' if lower else 'LIVS-P2.50f-Win64.json'))
assert {k for k,v in m['baked'].items() if prior['baked'][k]!=v}==({'M2.bin','F2.bin'} if lower else {'M2.bin','F2.bin','M3.bin','F3.bin'})
assert {k for k,v in m['masters'].items() if prior['masters'][k]!=v}=={'Hair.blend'}
assert old['exe_sha256']==m['files']['LIVS.exe']['sha256']
assert old['pck_sha256']==prior['files']['LIVS.pck']['sha256']!=m['files']['LIVS.pck']['sha256']
pids={old['pid']}
for s in ['bench','full','restore','groom','drape']:
 record=read(ev/(s+'-result.json'))
 for k in ['link_sha256','link_path','exe']:assert record[k]==old[k]
 assert record['exe'].startswith('D:') and record['build']==m['build'] and record['exit']==0 and record['last_event']=='escape'
 for ext in ['exe','pck']:assert record[ext+'_sha256']==m['files']['LIVS.'+ext]['sha256']
 e=get(s)[0]
 assert e['pid']==record['pid'] and e['build']==m['build'] and e['path']==record['exe'].replace(chr(92),'/')
 pids.add(record['pid'])
 print('PASS',s,e['pid'],e['path'],record['startup_ms'],'ms')
assert len(pids)==6
assert all((ev/name).read_bytes()==(ev.parent/'before.png').read_bytes() for name in ['before.png','after.png','hair-before.png','hair-after.png'])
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
assert len(mem)==20
print('Budget exceptions', [r['name'] for r in get('bench') if r['event']=='bench' and (r['median']>16.67 or r['p95']>25 or r['max']>50 or mem[r['name']]['ram']>1536*2**20 or mem[r['name']]['gpu']>1024*2**20)])
for r in f:
 if r['stage'] in ['squat-side','motion-C','motion-R','motion-T','carry'] and 'strain' in r['models'][r['config']['selected']]:
  stats=r['models'][r['config']['selected']]['strain']
  print('region p05/p95',r['n'],{k:[round(x,3) for x in p[2:4]] for k,p in stats.items()})
# Motion, shape and bounded contact regressions in the final records.
for i in range(2):
 assert last('forearm')['models'][i]['bones']==last('FRONT')['models'][i]['bones']-19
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
for name in ('groom','drape'):
 data=frames(name)
 ids=read(ev/f'{name}-stills.json')
 check_clip(ev/f'{name}.mp4',len(data),{n:k+'.jpg' for k,n in ids.items()})
cuts=list(csv.DictReader((ev/'short.csv').open()))
assert len(cuts)==4
for i,c in enumerate(cuts):
 batch=[q['n'] for q in frames(c['suite']) if q['stage']==c['stage']]
 assert batch==list(range(int(c['first']),int(c['last'])+1)) and len(batch)==72 and int(c['output_start'])==72*i
check_clip(ev/'short.mp4',288,{72*i+19:f'clip-{i}.jpg' for i in range(4)})
checked=0
for line in (ev/'media.sha256').read_text().splitlines():
 expected,name=line.split('  ',1)
 assert hashlib.sha256((ev/name).read_bytes()).hexdigest()==expected,name
 checked+=1
print('PASS checksums',checked)

bake=(ev/'rebuild.log').read_text().splitlines()
assert bake[0]==m['source'] and len(bake)==len(m['baked'])+1
assert {r.split()[2]:r.split()[1].lower() for r in bake[1:]}=={k:v['sha256'] for k,v in m['baked'].items()}
print('PASS source and regenerated binary hashes',len(bake)-1)
for script,params in [('cranial/hair.py',['--temple']),('filaments/compare.py',[ev]),('cranial/side.py',[ev]),('temple/mask.py',[])]:
 if lower and script in ['cranial/hair.py','temple/mask.py']:params.append('--lower')
 subprocess.run([sys.executable,'-B',root/script,*params],check=True)

if lower:
 def load_rows(p):
  with p.open(newline='') as f:return list(csv.DictReader(f))
 def fingerprint(rows):
  index={(r['rig'],r['video_frame']):r['skin_sha256'] for r in rows}
  assert len(rows)==len(index)==2304
  return index
 tips=load_rows(ev/'tips.csv')
 assert fingerprint(tips)==fingerprint(load_rows(ev/'drape.csv'))==fingerprint(load_rows(ev.parent/'temple51'/'drape.csv'))
 for q in tips:
  assert int(q['count'])==(104 if q['rig'][1]=='0' else 52)
  assert int(q['video_frame'])==(int(q['rig'][1])*8+int(q['profile']))*72+int(q['step'])
  for name in ('old','new'):
   vals=[float(q[name+'_'+key]) for key in ('min','p10','median','p90')]
   assert all(math.isfinite(v) and v>=0 for v in vals) and vals==sorted(vals)
 for rig in ('M0','F0','M1','F1'):
  data=[q for q in tips if q['rig']==rig]
  print('TM5',rig,'mm: median of frame medians, old and new',*[round(statistics.median(float(q[name+'_median']) for q in data),3) for name in ('old','new')], 'minimum',min(float(q['new_min']) for q in data))
