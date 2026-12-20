"""Recheck the submitted archives, Windows traces, telemetry and media. No UI."""
from pathlib import Path
from zipfile import ZipFile
import json,hashlib,math,sys,subprocess,statistics
from PIL import Image,ImageChops,ImageStat
if not __debug__:raise RuntimeError('assertions required')
root=Path(__file__).resolve().parents[1]
import csv
pelvis='--pelvis' in sys.argv
if pelvis:sys.argv.remove('--pelvis')
version='P2.47' if pelvis else 'P2.46'
folder='pelvis47' if pelvis else 'thigh46'
test=root/('pelvis' if pelvis else 'thigh')
ev=root/'evidence'/folder
dist=root/'dist'
def read(p):return json.loads(p.read_bytes())
def digest(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def get(s):
 events=[json.loads(l) for l in (ev/(s+'-run.jsonl')).read_bytes().splitlines()]
 assert events[-1]['event']=='escape'
 return events
m=read(dist/f'LIVS-{version}-Win64.json')
assert m['source']==('0d98d2ac509d989e99dc054daabbb9eef752ebcd' if pelvis else '52e34c9031b0fbc9cf3b27d6daa1016564692ab2')
for f,r in m['masters'].items():assert digest((root/'master'/f).read_bytes())==r
p=dist/f'LIVS-{version}-Win64.zip'
assert digest(p.read_bytes())==m['zip']
with ZipFile(p) as z:
 assert not z.testzip() and sorted(z.namelist())==sorted(m['files'])
 for k,v in m['files'].items():assert digest(z.read(k))==v
print('PASS masters, ZIP, contents',m['zip'])
old=read(ev.parent/('thigh46' if pelvis else 'drape45')/'full-result.json')
prior=read(dist/('LIVS-P2.46-Win64.json' if pelvis else 'LIVS-P2.45-Win64.json'))
assert {k for k in m['baked'] if m['baked'][k]!=prior['baked'][k]}=={'M.bin','F.bin'}
assert {k for k in m['masters'] if m['masters'][k]!=prior['masters'][k]}=={'Adults.blend'}
assert old['exe_sha256']==m['files']['LIVS.exe']['sha256']
assert old['pck_sha256']!=m['files']['LIVS.pck']['sha256']
pids={old['pid']}
for s in ['thigh','bench','full','restore']:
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
 assert last('forearm')['models'][i]['bones']==last('FRONT')['models'][i]['bones']-(18)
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




def rows(p):
 with p.open(newline='') as stream:return list(csv.DictReader(stream))
for label in ['before','after']:
 survey=rows(test/(label+'.csv'))
 count=7200 if pelvis else 720
 assert len(survey)==2*count
 for rig in 'MF':
  group=[q for q in survey if q['rig']==rig]
  assert len(group)==count and len({(q['leg'],q['position'],q['deg']) for q in group})==count
  excess=[float(q['muscle'])-float(q['skin']) for q in group if q['muscle']]
  outside=sum(v>.1 for v in excess)
  holes=sum(not q['support'] for q in group)
  print(label,rig,'outside / missing support / absent muscle / peak signed mm',outside,holes,len(group)-len(excess),round(max(excess),3))
  if label=='after':
   assert outside==holes==0
   if pelvis:assert len(excess)==count
   assert all(float(q['support'])<float(q['skin']) for q in group)
for case,n in [('controls',212 if pelvis else 152),('stride',384)]:
 table=rows(test/(case+'.csv'))
 assert len(table)==len({r['sample'] for r in table})==n
 assert not any(int(q[key]) for q in table for key in list(q)[4:-1])
assert sum(int(r['s_skin'])>0 for r in rows(root/'thigh/stride-before.csv'))==109
series=frames('thigh')
pics={r['stage']:r for r in series}
assert len(series)==len({r['n'] for r in series})
for lod,prefix in enumerate(['full-','low-']):
 def section(key):
  r=pics[prefix+key]
  assert all(q['lod']==lod for q in r['models'])
  return r['section']['areas_cm2']
 for side in 'LR':
  for i,val in enumerate([.32,.40,.5,.6,.7]):
   key=side+str(i)
   data=section(key)
   row=pics[prefix+key]['section']
   assert row['side']==side and abs(row['fraction']-val)<1.e-6 and len(data)==2
   for q in data:
    assert min(q.values())>0 and q['Skin']>q['Subcutis']>q['Deep']>q['Quad']
 assert section('only-M')[1]==section('base')[1] and section('only-M')[0]==section('high')[0]
 for i in range(2):
  batch=[section(k)[i] for k in ('low','base','mid','high')]
  for k in ['Quad','RF','VI','VL','VM','Skin']:
   assert all(a[k]<b[k] for a,b in zip(batch,batch[1:])),(prefix,i,k)
  for k in ['Femur','MedHam','LatHam','Add']:
   assert max(q[k] for q in batch)-min(q[k] for q in batch)<.001
  assert section('fat')[i]['Support']>section('transfer')[i]['Support']>section('base')[i]['Support']
  assert abs(section('fat')[i]['Quad']-section('base')[i]['Quad'])<.001
  print(prefix,'MF'[i],'quad cm2',*[round(q['Quad'],2) for q in batch],'support cm2',*[round(section(k)[i]['Support'],2) for k in ['base','fat','transfer']])
  assert len(section('mix'))==2
  assert not any(pics[prefix+'rest']['pose'].values())
measurements=[json.loads(x) for x in (ev/'models.jsonl').read_bytes().splitlines()]
table=rows(ev/'live.csv')
assert len(table)==len(measurements)==len({r['sample'] for r in table})
for q,r in zip(table,measurements):
 frame=series[r['step']]
 assert q['sample']==r['stem'] and q['sha256']==r['digest'] and q['profile']==frame['stage']
 assert r['parameters']==frame['config']['models']['MF'.index(r['rig'][0])]
assert {r['step'] for r in measurements}=={r['n'] for r in series if r['stage'].startswith('move-')}|{r['n'] for r in pics.values()}
assert all({'M','F'}=={r['rig'][0] for r in measurements if r['step']==n} for n in {r['step'] for r in measurements})
print('Captured',len(table),'models, intersections by category', {k:sum(int(row[k])>0 for row in table) for k in list(table[0])[4:-1]})
assert not any(int(q[k]) for q in table for k in list(q)[4:-1])
cuts=rows(ev/'areas.csv')
targets={(r['step'],r['rig']) for r in measurements if 'section' in series[r['step']]}
parts={'Skin','Support','Femur','RF','VI','VM','VL','Add','MedHam','LatHam'}
assert {(int(q['frame']),q['rig'],q['part']) for q in cuts}=={(n,tag,k) for n,tag in targets for k in parts}
assert len(cuts)==len(targets)*len(parts)
for q in cuts:
 frame=series[int(q['frame'])]
 who='MF'.index(q['rig'][0])
 section=frame['section']
 assert section['side']==q['side'] and abs(float(q['station'])-section['fraction'])<1.e-6
 actual=section['areas_cm2'][who][q['part']]
 assert abs(float(q['screen_cm2'])-actual)<1e-6 and abs(float(q['integral_cm2'])-actual)<.001
 if frame['stage'].split('-',1)[1] in ['only-M','low','mid','high']:
  assert int(q['outside_thigh'])==0
  freeze=who==1 and frame['stage'].endswith('only-M')
  assert (int(q['skin_changed'])==0)==freeze
  assert float(q['skin_peak_mm'])==0 if freeze else float(q['skin_peak_mm'])>5
print('PASS',len(cuts),'section areas, maximum difference cm2',max(float(q['abs_error_cm2']) for q in cuts))

if pelvis:
 folds=rows(ev/'folds.csv')
 assert {q['sample'] for q in folds}=={q['sample'] for q in table if q['profile'].endswith('-base') or q['profile'].startswith('move-')}
 for rig in ['M0','F0','M1','F1']:
  patch=[q for q in folds if q['rig']==rig]
  assert len({(q['edges'],q['faces'],q['adjacent']) for q in patch})==1
  assert min(float(q['min_area']) for q in patch)>0
  worst=max(patch,key=lambda q:float(q['max_dihedral']))
  print(rig,'hip patch | p05 min, p95 max, smallest area fraction, max dihedral and frame',
        min(float(q['p05_edge']) for q in patch),max(float(q['p95_edge']) for q in patch),
        min(float(q['min_area']) for q in patch),worst['max_dihedral'],worst['frame'])
 def bone_audit(file,table):
  bones=rows(file)
  assert [r['sample'] for r in bones]==[r['sample'] for r in table]
  assert all(int(r['pelvis_skin'])==int(r['outside_probes'])==0 for r in bones)
  assert min(float(r['min_clearance_mm']) for r in bones)>0
  assert min(float(r['strip_min_mm']) for r in bones)>0
  offsets=[float(r[k]) for r in bones for k in ['RF_L','RF_R','Add_L','Add_R']]
  assert min(offsets)>.119 and max(offsets)<.121
  print(file.name,len(bones),'bone intersections 0, min vertex distance mm',min(float(r['min_clearance_mm']) for r in bones),'max anchor offset mm',max(offsets))
  return bones
 assert sum(int(r['pelvis_skin'])>0 for r in rows(root/'pelvis/before-bone.csv'))==30
 assert sum(int(r['m_bone'])>0 for r in rows(root/'pelvis/before-contact.csv'))==10
 for k in ['controls','stride']:
  bone_audit(root/'pelvis'/(k+'-bone.csv'),rows(root/'pelvis'/(k+'.csv')))
 live=bone_audit(ev/'pelvic.csv',table)
 recorded=[x for x in series if 'hip' in x]
 assert {q['hip']['side'] for q in recorded}=={'L','R'}
 assert {q['hip']['angle'] for q in recorded}=={0,1,2}
 assert {'hip-front','hip-medial','hip-side','hip-right','hip-edited','move-hip-bend','move-hip-walk','move-hip-recover'}<=set(pics)
 assert all(q['layer']==2 and len(q['hip']['data'])==2 for q in recorded)
 for i in range(2):
  assert pics['move-hip-bend']['hip']['data'][i]['hip']>40.
  assert abs(pics['move-hip-recover']['hip']['data'][i]['hip'])<.01
  assert pics['hip-edited']['config']['models'][i]['Pelvis']==(.5 if i==0 else -.5)
  assert max(abs(r['hip']['data'][i]['hip']) for r in recorded if r['stage']=='move-hip-walk')>5
 comparisons=0
 for q in live:
  frame=series[int(q['step'])]
  if 'hip' not in frame:continue
  side=frame['hip']['side']
  rec=frame['hip']['data']['MF'.index(q['rig'][0])]
  for key in ['RF','Add']:
   assert abs(float(q[key+'_'+side])-rec[key]['gap'])<.001
   assert abs(float(q['span_'+key+'_'+side])-rec[key]['span'])<.005
   comparisons+=1
 print('PASS bone to skin, hip motion, attachment offset and span readbacks',comparisons)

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
shots=read(ev/'thigh-stills.json')
assert all(series[n]['stage']==k for k,n in shots.items())
lookup={n:title+'.jpg' for title,n in shots.items()}
if pelvis:
 for n in (230,234,573):
  assert series[n]['stage'].endswith('crouch')
  lookup[n]=f'flex-{n}.jpg'
check_clip(ev/'thigh.mp4',len(series),lookup)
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
