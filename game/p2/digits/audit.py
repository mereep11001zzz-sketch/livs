"""Recheck the submitted archives, Windows traces, telemetry and media. No UI."""
from pathlib import Path
from zipfile import ZipFile
import json,hashlib,math,sys,subprocess,statistics
from PIL import Image,ImageChops,ImageStat
if not __debug__:raise RuntimeError('assertions required')
root=Path(__file__).resolve().parents[1]
axis='--axis' in sys.argv
thumb=axis or '--thumb' in sys.argv
version='P2.42' if axis else 'P2.41' if thumb else 'P2.35'
ev=root/'evidence'/('axis42' if axis else 'thumb41' if thumb else 'digits35')
dist=root/'dist'
def read(p):return json.loads(p.read_bytes())
def digest(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def get(s):
 events=[json.loads(l) for l in (ev/(s+'-run.jsonl')).read_bytes().splitlines()]
 assert events[-1]['event']=='escape'
 return events
m=read(dist/f'LIVS-{version}-Win64.json')
assert m['source']==('db4f9af2299faac7330d2be911ebcb7660e887d6' if axis else '1124f0e9aee03b1c21a6b6de2a10ecbb190f7788' if thumb else '2d052d3f297f5d0e5622bae4b473a295d81a352d')
for f,r in m['masters'].items():assert digest((root/'master'/f).read_bytes())==r
p=dist/f'LIVS-{version}-Win64.zip'
assert digest(p.read_bytes())==m['zip']
with ZipFile(p) as z:
 assert not z.testzip() and sorted(z.namelist())==sorted(m['files'])
 for k,v in m['files'].items():assert digest(z.read(k))==v
print('PASS masters, ZIP, contents',m['zip'])
old=read(ev.parent/('thumb41/full-result.json' if axis else 'crease40/full-result.json' if thumb else 'frame34/full-result.json'))
prior=read(dist/('LIVS-P2.41-Win64.json' if axis else 'LIVS-P2.40-Win64.json' if thumb else 'LIVS-P2.34-Win64.json'))
assert {k for k in m['baked'] if m['baked'][k]!=prior['baked'][k]}==(set() if thumb and not axis else {'M.bin','F.bin','MX.bin','FX.bin'})
assert {k for k in m['masters'] if m['masters'][k]!=prior['masters'][k]}==(set() if thumb and not axis else {'Adults.blend','Forearm.blend'})
assert old['exe_sha256']==m['files']['LIVS.exe']['sha256']
assert old['pck_sha256']!=m['files']['LIVS.pck']['sha256']
pids={old['pid']}
for s in ['digits','initial','extremities','again','reload','full','restore','bench']:
 record=read(ev/(s+'-result.json'))
 for k in ['link_sha256','link_path','exe']:assert record[k]==old[k]
 assert record['exe'].startswith('D:') and record['build']==m['build'] and record['exit']==0 and record['last_event']=='escape'
 for ext in ['exe','pck']:assert record[ext+'_sha256']==m['files']['LIVS.'+ext]['sha256']
 e=get(s)[0]
 assert e['pid']==record['pid'] and e['build']==m['build'] and e['path']==record['exe'].replace(chr(92),'/')
 pids.add(record['pid'])
 print('PASS',s,e['pid'],e['path'],record['startup_ms'],'ms')
assert len(pids)==9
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
series=frames('extremities')
back=frames('again')
initial=frames('initial')
assert len(initial)==len(back)==41
assert initial[0]['config']==read(ev/'initial.json')==initial[-1]['config']==get('extremities')[1]['config']
assert initial[0]['keys']==['X','Y','Tab','X','Y','Y','Tab','F5','F10','F12']
assert all(x['config']['special']==[True,True] and x['config']['hair']==[1,2] for x in initial+series+back)
assert all([a['bones'] for a in r['models']]==([68,68] if thumb else [36,36]) for r in initial+series+back)
save=read(ev/'limb-saved.json')
assert save==back[0]['config']==back[-1]['config']==next(r['config'] for r in series if r['stage']=='saved')
assert back[0]['grip']==0 and back[0]['blink']==0 and not any(back[0]['pose'].values())
print('PASS dedicated forearm pair, hair, hand and foot edits after restart')
limb=rows(ev/'surfaces.csv')
assert [(int(r['frame']),r['stage'],r['actor']) for r in limb]==[(x['n'],x['stage'],a['sex']+str(a['lod'])) for x in series for a in x['models'] if a['visible']]
assert all(int(r['hand_pairs'])==int(r['foot_pairs'])==int(r['inside'])==0 for r in limb)
with np.load(ev/'poses.npz') as ar:
 assert set(ar.files)=={r['surface_sha256'] for r in series}
 for sha in ar.files:assert hashlib.sha256(ar[sha].tobytes()).hexdigest()==sha
print('PASS',len(limb),'special form samples, hand, foot and prop')
groups={'digits':{}}
for label in ('base','limb'):
 group=rows(ev/(label+'.csv'))
 assert len(group)==120
 assert all(min(int(x[k]) for k in ['left','top','right','bottom'])>=24 for x in group)
 groups[label]={int(x['frame']):x for x in group}
for tag in ['MX0','MX1','FX0','FX1']:
 reach,carry,release=[[r for r in series if r['stage']==tag+'-'+phase] for phase in ('reach','carry','release')]
 assert reach[0]['grip']==1 and reach[-1]['grip']==2 and all(x['grip']==2 for x in carry)
 assert release[0]['grip']==3 and release[-1]['grip']==4 and abs(release[-1]['piece'][1]-.018)<1e-5
 assert all(x['contact'][1]==0 for x in reach+carry+release)
 assert all(x['pinch']['limit_n']>=.3924 and min(x['pinch']['area_mm2'])>=6 and max(map(abs,x['contact'][0][:2]))<=.002 for x in carry)
here=root/'axis' if axis else root/'thumb' if thumb else Path(__file__).resolve().parent
for label,count in ([('prev0',972),('prev1',972)] if axis else [])+([('grid',1404)] if thumb else [])+[('all',3980),('var',3980),('blind',972),('next',972),('nextX',972)]:
 trials=rows(here/(label+'-samples.csv'))
 surface=rows(here/(label+'-intersections.csv'))
 assert len(trials)==len(surface)==count
 assert all(int(r['foot_pairs'])==int(r['hand_pairs'])==0 for r in surface)
 for x in trials:
  if x['hits']:assert int(x['hits'])==0
  if x['stage'].startswith(('hold','carry')):
   assert not int(x['unreachable']) and float(x['limit'])>=.3924
   assert max(abs(float(x[k])) for k in ('thumb_gap','index_gap'))<=2
   assert min(float(x[k]) for k in ('pad0','pad1'))>=6
 if label not in ('var','nextX'):
  tissue=rows(here/(label+'-enclosure.csv'))
  assert len(tissue)=={'grid':1144,'all':3080}.get(label,792)
  assert all(int(r['skin_pairs'])==int(r['internal_pairs'])==0 for r in tissue)
  print('PASS',label,len(tissue),'hands, bone/skin and bone/bone triangle tests')
 print('PASS',label,count,'actor poses, region self-intersections and grip limits')
for label,key in [('blind','bcfb1699590c44f895c627a2778df015e7eeb6fb' if axis else '95621ddebbda42b94d7f8dc834668eb99ec2ca80' if thumb else '3c145cbf34175b87422a154f16fadf38e3f0ea05'),('next',m['source'])]:
 data=read(here/('held-out.json' if label=='blind' else 'post-source.json'))
 assert key==data['seed']
 for j in range(8):
  entropy=hashlib.sha256((key+'-'+str(j)).encode()).digest()
  assert data['cases']['blind'+str(j)]==dict(zip(['Hand','PalmDepth','Digits','FingerPad','Thenar','FootWidth','Instep','Toes','ToePad','Heel'],[(d%9-4)*.25 for d in entropy[:10]]))
hand=frames('digits')
reloaded=frames('reload')
assert len(hand)==(588 if axis else 448) and len(reloaded)==41
traces={name:list(chunk) for name,chunk in itertools.groupby(hand,key=lambda r:r['stage'])}
for j in range(1,11):
 close=traces[f'curl-{j}']
 opened=traces[f'unfold-{j}']
 assert all(abs(r['pose']['72']-.1*j)<1e-5 for r in close)
 assert all(abs(r['pose']['72']-(1.-.1*j))<1e-5 for r in opened)
for key in ['5','10']:
 sk=traces['skin-'+key][-1];bn=traces['structure-'+key][-1]
 assert sk['config']==bn['config'] and sk['surface_sha256']==bn['surface_sha256'] and sk['fk_sha256']==bn['fk_sha256']
 assert sk['layer']==0 and bn['layer']==1
print('PASS frozen closure, same camera and vertices under skin/bone toggle')
assert traces['open'][-1]['surface_sha256']==traces['unfold-10'][-1]['surface_sha256']
assert all(abs(r['pose']['72'])<1e-5 for r in traces['reopen'][-2:])
assert all(a['bones']==(86 if thumb else 54) for r in hand for a in r['models'])
save=read(ev/'edited.json')
assert save==traces['saved'][-1]['config']==reloaded[0]['config']==reloaded[-1]['config']
assert traces['saved'][0]['pose']['72']>.4 and not any(reloaded[0]['pose'].values())
for tag in 'MF':
 reach,carry,release=(traces[tag+'-'+x] for x in ['reach','carry','drop'])
 assert reach[0]['grip']==1 and reach[-1]['grip']==2 and all(x['grip']==2 for x in carry)
 assert release[0]['grip']==3 and release[-1]['grip']==4
 assert math.dist(reach[-1]['piece'],(.255,1.07,.355))<1e-4
 assert math.dist(carry[-1]['piece'],(.193,1.165,.397))<1e-4
 assert abs(release[-1]['piece'][1]-.018)<1e-5
 held=[r for r in reach+carry if r['grip']==2]
 assert all(not r['contact'][1] and min(r['pinch']['area_mm2'])>=6 and r['pinch']['limit_n']>=.3924 for r in held)
 peak=max(abs(v)*1000 for r in held for v in r['contact'][0][:2])
 assert peak<=2
 print('PASS',tag,'grip',held[0]['n'],held[-1]['n'],'release',release[-1]['n'],'max signed magnitude mm',round(peak,5))
with np.load(ev/'hands.npz') as archive:
 assert set(archive.files)=={r[k] for r in hand for k in ['surface_sha256','fk_sha256']}
 for sha in archive.files:assert hashlib.sha256(archive[sha].tobytes()).hexdigest()==sha
geo=rows(ev/'live.csv')
assert len(geo)==(864 if axis else 724)
assert [(int(x['frame']),x['stage'],x['actor']) for x in geo]==[(r['n'],r['stage'],a['sex']+str(a['lod'])) for r in hand for a in r['models'] if a['visible']]
assert all(all(int(r[k])==0 for k in ['skin_pairs','bone_skin','bone_bone','hit_skin','hit_bone']) for r in geo)
for key,limit in [('length_error_mm',.1),('readout_error_deg',.15)]:
 peak=max(float(r[key]) for r in geo)
 assert peak<limit
 print('PASS',key,peak)
for tag in ['M0','F0']:
 for side in 'LR':
  marks=[next(r for r in geo if r['actor']==tag and r['stage']=='curl-'+str(j)) for j in range(1,11)]
  for i in range(1,5):
   angles=np.array([[float(r[side+str(i)+'_'+str(k)]) for k in range(3)] for r in marks])
   assert np.diff(angles,axis=0).min()>-.1
   assert angles[0,1]>angles[0,2]+.5 and angles[-1,0]>angles[-2,0]+.5
   assert max(abs(angles[-1,1:]-angles[-2,1:]))<.3
   assert abs(angles[-1,2]/angles[-1,1]-[.77,.75,.75,.57][i-1])<.002
if thumb:
 assert max(float(r['bend_error']) for r in geo)<.15
 for tag in ['M0','F0']:
  def rel(row,side='L'):return float(row[side+'_rest'])-float(row[side+'_bend'])
  for side in 'LR':
   curve=[rel(next(r for r in geo if r['actor']==tag and r['stage']=='curl-'+str(k)),side) for k in range(1,11)]
   assert min(np.diff(curve))>-.001 and abs(curve[-1]-12.)<.01
  approach=[r for r in geo if r['actor']==tag and r['stage']==tag[0]+'-reach']
  assert abs(max(map(rel,approach))-5.)<.01 and abs(rel(approach[-1])-1.)<.01
  print('PASS thumb',tag,'reach / hold extension',max(map(rel,approach)),rel(approach[-1]))
 probe=rows(here/'result.csv')
 assert len(probe)==1056
 for r in probe:
  bend=float(r['rest_bend'])-float(r['bend'])
  if r['stage']=='curl1.0':assert abs(bend-12.)<.01
  if r['stage']=='reach0.73':assert abs(bend-5.)<.01
  if r['stage'] in ('carry','reach1.0'):
   assert abs(bend-1.)<.01 and int(r['hits'])==0
   for part in ('thumb','index'):
    assert abs(float(r[part+'_gap_mm']))<=2 and float(r[part+'_area'])>=6
    assert float(r[part+'_normal_deg'])<90
 print('PASS',len(probe),'thumb poses, panel agreement, bilateral bend and opposing pads')
if axis:
 sys.path.insert(0,str(here))
 from inspect_pinch import validate
 validate(ev,hand,traces,probe)
print('PASS',len(geo),'actor frames, finger timing and rigid bone and skin checks')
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
shots=read(ev/'extremities-stills.json')
assert all(name=='edit-'+series[n]['stage'] for name,n in shots.items())
lookup={len(initial)+n:title+'.jpg' for title,n in shots.items()}
lookup[len(initial)-1]='initial.jpg'
lookup[len(initial)+len(series)+17]='again.jpg'
check_clip(ev/'extremities.mp4',len(initial)+len(series)+len(back),lookup,'limb',len(initial))
lookup={n:title+'.jpg' for title,n in read(ev/'digits-stills.json').items()}
assert all('digits-'+hand[n]['stage']+'.jpg'==title for n,title in lookup.items())
lookup[len(hand)+17]='reload.jpg'
check_clip(ev/'digits.mp4',len(hand)+len(reloaded),lookup,'digits',0)
checked=0
for line in (ev/'media.sha256').read_text().splitlines():
 expected,name=line.split('  ',1)
 assert hashlib.sha256((ev/name).read_bytes()).hexdigest()==expected,name
 checked+=1
print('PASS checksums',checked)
