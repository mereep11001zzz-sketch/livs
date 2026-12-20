"""Recheck the submitted archives, Windows traces, telemetry and media. No UI."""
from pathlib import Path
from zipfile import ZipFile
import json,hashlib,math,sys,subprocess,statistics
from PIL import Image,ImageChops,ImageStat
if not __debug__:raise RuntimeError('assertions required')
root=Path(__file__).resolve().parents[1]
import csv
cranial='--cranial' in sys.argv
if cranial:sys.argv.remove('--cranial')
hip='--hip' in sys.argv
if hip:sys.argv.remove('--hip')
hip=hip or cranial
pelvis=hip or '--pelvis' in sys.argv
if '--pelvis' in sys.argv:sys.argv.remove('--pelvis')
version="P2.50f" if cranial else "P2.48a" if hip else 'P2.47' if pelvis else 'P2.46'
folder="cranial50" if cranial else "hip48a" if hip else 'pelvis47' if pelvis else 'thigh46'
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
assert m['source']==('c24c0e5eaf5622064be1fcf436f1397b0107ee79' if cranial else 'c1f566ea2a3c91008a3705f46938c7c6eebfed37' if hip else '0d98d2ac509d989e99dc054daabbb9eef752ebcd' if pelvis else '52e34c9031b0fbc9cf3b27d6daa1016564692ab2')
for f,r in m['masters'].items():assert digest((root/'master'/f).read_bytes())==r
p=dist/f'LIVS-{version}-Win64.zip'
assert digest(p.read_bytes())==m['zip']
with ZipFile(p) as z:
 assert not z.testzip() and sorted(z.namelist())==sorted(m['files'])
 for k,v in m['files'].items():assert digest(z.read(k))==v
print('PASS masters, ZIP, contents',m['zip'])
old=read(ev.parent/('hip48a' if cranial else 'pelvis47' if hip else 'thigh46' if pelvis else 'drape45')/'full-result.json')
prior=read(dist/('LIVS-P2.48a-Win64.json' if cranial else 'LIVS-P2.47-Win64.json' if hip else 'LIVS-P2.46-Win64.json' if pelvis else 'LIVS-P2.45-Win64.json'))
assert {k for k in m['baked'] if m['baked'][k]!=prior['baked'][k]}==({'M.bin','F.bin','FX.bin','M1.bin','M2.bin','M3.bin','F1.bin','F2.bin','F3.bin'} if cranial else {'M.bin','F.bin','MX.bin','FX.bin'} if hip else {'M.bin','F.bin'})
assert {k for k in m['masters'] if m['masters'][k]!=prior['masters'][k]}==(set() if hip and not cranial else {'Adults.blend'})
assert old['exe_sha256']==m['files']['LIVS.exe']['sha256']
assert old['pck_sha256']!=m['files']['LIVS.pck']['sha256']
if hip and not cranial:
 initial=root/'hip/initial'
 prior48=read(initial/'LIVS-P2.48-Win64.json')
 result=read(initial/'result.json')
 assert prior48['source']=='cbd3e5e71a738208555b7b1cafd9dfad3b6ce4cf'
 for key in ['baked','masters']:assert prior48[key]==m[key]
 for key in ['link_sha256','link_path','exe','exe_sha256']:assert result[key]==old[key]
 assert result['build']==prior48['build'] and result['exit']==0
 assert prior48['files']['LIVS.exe']==m['files']['LIVS.exe']
 assert prior48['files']['LIVS.pck']['sha256']==result['pck_sha256']!=m['files']['LIVS.pck']['sha256']
 init={r['name']:r for r in map(json.loads,(initial/'run.jsonl').read_bytes().splitlines()) if r['event']=='bench'}
 assert len(init)==18 and set(memrow['name'] for memrow in get('bench') if memrow['event']=='bench')==set(init)|{'toLow','toFull'}
 print('Initial over 50ms',[(k,v['max']) for k,v in init.items() if v['max']>50])
pids={old['pid']}
for s in ['thigh','bench','full','restore']+(['skull','face','groom','drape'] if cranial else []):
 record=read(ev/(s+'-result.json'))
 for k in ['link_sha256','link_path','exe']:assert record[k]==old[k]
 assert record['exe'].startswith('D:') and record['build']==m['build'] and record['exit']==0 and record['last_event']=='escape'
 for ext in ['exe','pck']:assert record[ext+'_sha256']==m['files']['LIVS.'+ext]['sha256']
 e=get(s)[0]
 assert e['pid']==record['pid'] and e['build']==m['build'] and e['path']==record['exe'].replace(chr(92),'/')
 pids.add(record['pid'])
 print('PASS',s,e['pid'],e['path'],record['startup_ms'],'ms')
assert len(pids)==(9 if cranial else 5)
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
assert len(mem)==(20 if hip else 18)
print('Budget exceptions', [r['name'] for r in get('bench') if r['event']=='bench' and (r['median']>16.67 or r['p95']>25 or r['max']>50 or mem[r['name']]['ram']>1536*2**20 or mem[r['name']]['gpu']>1024*2**20)])
for r in f:
 if r['stage'] in ['squat-side','motion-C','motion-R','motion-T','carry'] and 'strain' in r['models'][r['config']['selected']]:
  stats=r['models'][r['config']['selected']]['strain']
  print('region p05/p95',r['n'],{k:[round(x,3) for x in p[2:4]] for k,p in stats.items()})
# Motion, shape and bounded contact regressions in the final records.
for i in range(2):
 assert last('forearm')['models'][i]['bones']==last('FRONT')['models'][i]['bones']-(19 if cranial else 18)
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
test=root/'hip' if hip else test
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
  bone_audit(test/(k+'-bone.csv'),rows(test/(k+'.csv')))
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

if hip:
 def by_name(items):
  d={r['sample']:r for r in items}
  assert len(d)==len(items)
  return d
 shots=by_name(rows(ev/'surface.csv'))
 old_surface=by_name(rows(root/'hip/previous.csv'))
 baseline=by_name(rows(root/'hip/variants-before.csv'))
 changed=by_name(rows(root/'hip/variants-after.csv'))
 assert len(baseline)==len(changed)==624 and baseline.keys()==changed.keys()
 for tag in ('M0','M1','F0','F1','A0','A1','B0','B1'):
  def floor(data):return min(float(q['min_area']) for q in data.values() if q['rig']==tag)
  assert floor(changed)>floor(baseline)
  print(tag,'held-out minimum area',floor(baseline),'->',floor(changed),'new >90 samples',sum(int(r['new_over90'])>0 for r in changed.values() if r['rig']==tag))
 assert not any(int(r['skin_pairs']) for r in changed.values())
 assert len(old_surface)==644 and old_surface.keys()<=shots.keys()
 assert set(shots)=={q['sample'] for q in table if q['profile'].endswith('-base') or q['profile'].startswith(('move-','skin-'))}
 assert all(shots[k]['stage']==prev['stage'] and shots[k]['faces']==prev['faces'] for k,prev in old_surface.items())
 live_index=by_name(table)
 shown=0
 for key,row in shots.items():
  assert row['sha256']==live_index[key]['sha256']
  frame=series[int(row['frame'])]
  assert frame['stage']==row['stage']
  if 'skin' not in frame:continue
  shown+=1
  reading=frame['skin']['samples']['MF'.index(row['rig'][0])]
  assert reading['lod']==int(row['rig'][1])
  for k in ['faces','over90']:assert reading[k]==int(row[k]),(key,k,reading[k],row[k])
  for k in ['min_area','max_area','max_angle']:
   assert abs(reading[k]-float(row[k]))<(.02 if k=='max_angle' else .0002),(key,k,reading[k],row[k])
 for label in ['full','low']:
  painted=pics['skin-'+label+'-fold']
  bare=pics['skin-'+label+'-plain']
  assert painted['skin']['map'] and not bare['skin']['map']
  assert painted['skin']['samples']==bare['skin']['samples'] and painted['skin']['angle']==bare['skin']['angle']
 assert shown>400
 print('PASS mesh, screen and video frame correspondence',shown,'surface readings')
 for tag in ['M0','M1','F0','F1']:
  keys=[key for key in old_surface if key.startswith(tag) and old_surface[key]['stage'].endswith('crouch')]
  assert len(keys)==16
  for data in (old_surface,shots):
   print(tag,'prior' if data is old_surface else 'current','squat minimum',min(float(data[k]['min_area']) for k in keys),
       'new folds peak',max(int(data[k]['new_over90']) for k in keys),
       'anterior p95 peak',max(float(data[k]['anterior_p95']) for k in keys))
  assert min(float(shots[k]['min_area']) for k in keys)>min(float(old_surface[k]['min_area']) for k in keys)
 assert all(int(row['skin_pairs'])==0 for row in shots.values())
 print('New >90 area samples',sum(int(q['new_over90'])>0 for q in shots.values()))
 axial=by_name(rows(ev/'axial.csv'))
 assert set(axial)=={k for k,r in live_index.items() if r['profile'].endswith(('-base','-crouch','-walk'))}
 assert all(axial[k]['sha256']==live_index[k]['sha256'] for k in axial)
 for k in ('Root','Spine','Ribs','Neck','Head','other'):
  print('Bone / skin intersections',k,'affected captures',sum(int(q[k])>0 for q in axial.values()),'of',len(axial))

 depth=rows(ev/'depth.csv')
 assert {r['rig'] for r in depth}=={'M0','M1','F0','F1'}
 for r in depth:
  assert r['sample'] in axial and axial[r['sample']]['stage'].endswith('-base')
  assert abs(float(r['process_y_mm'])-float(r['back_y_mm'])-float(r['over_back_mm']))<.0002
  assert abs(float(r['nearest_z_mm'])-float(r['z_mm']))<6
 print('Posterior depth probes',len(depth),'max binned offset mm',max(float(r['over_back_mm']) for r in depth))
 if cranial:
  assert all(sum(int(q[k]) for q in axial.values())==0 for k in ('Root','Spine','Ribs','Neck','Head','Cervical','other'))
  print('Current rest patch sizes',sorted({(r['rig'],int(r['faces'])) for r in shots.values()}))
if hip and not cranial:
 eq=(ev/'equivalence.log').read_text().splitlines()
 assert len(eq)==3 and eq[2]=='mismatches 0 []'
 assert eq[0].split()[1:]==eq[1].split()[1:]
 assert eq[1].split()[2]==digest((ev/'models.jsonl').read_bytes())['sha256']
 assert int(eq[1].split()[4])==len(measurements)
 print('Paired runtime sample digest',eq[1].split()[-1])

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
if cranial:
 import importlib.util
 def module(file):
  spec=importlib.util.spec_from_file_location(file.parent.name+'_verify',file)
  mod=importlib.util.module_from_spec(spec)
  spec.loader.exec_module(mod)
  return mod
 for k in ['hair-before.png','hair-after.png']:assert (ev/k).read_bytes()==(ev/'before.png').read_bytes()
 module(root/'cranial/hair.py')
 subprocess.run([sys.executable,root/'cranial/side.py',ev],check=True)
 subprocess.run([sys.executable,root/'filaments/compare.py',ev],check=True)
 for name in ['drape','groom']:
  clip=frames(name)
  ids=read(ev/(name+'-stills.json'))
  check_clip(ev/(name+'.mp4'),len(clip),{n:k+'.jpg' for k,n in ids.items()})
 checks=module(root/'cranial/verify.py')
 checks.controls()
 face=module(root/'face/verify.py').verify(root,ev,root/'cranial/oral.csv')
 cr=frames('skull')
 def batch(name):return [r for r in cr if r['stage']==name]
 assert len(cr)>300
 for stage_name,keys in [('skin',['Home','L']),('front',['L']),('side',['T']),('motion-open',['J']),('motion-yaw',['Q']),('atlas',['M']),('narrow',['N']),('exit',['Home'])]:
  assert set(keys)<=set(batch(stage_name)[0]['keys']),(stage_name,batch(stage_name)[0]['keys'])
 assert all('cranial' not in r for r in batch('exit'))
 assert all(r['layer']==0 for r in batch('skin')+batch('narrow')+batch('exit'))
 assert all(r['layer']==1 for r in batch('front')+batch('side')+batch('atlas'))
 assert batch('narrow')[-1]['config']['models']==[{'NeckWidth':-1,'Jaw':-1}]*2
 for i in range(2):
  def sample(r):return r['cranial']['readings'][i]
  for name in ('atlas','atlas-low'):
   x=batch(name)[-1]
   assert x['cranial']['detail'] and sample(x)['lod']==int(name=='atlas-low')
  for name in ('motion-yaw','motion-turn-low'):
   angles=[sample(r)['turn'][0] for r in batch(name)]
   assert min(angles)<-30 and max(angles)>30
  assert max(sample(r)['jaw'] for r in batch('motion-open'))>9
  assert abs(sample(batch('motion-shut')[-1])['jaw'])<.001
  assert max(r['blink'] for r in batch('motion-blink'))>.98
  for r in cr:
   if 'cranial' not in r:continue
   x=sample(r)
   assert x['sex']=='MF'[i] and x['lod']==r['models'][i]['lod']
   assert abs(x['turn'][1]-x['turn'][0]*.4)<.001
   assert abs(x['jaw']-math.degrees((.158 if i==0 else .17)*r['pose']['74']))<.001
 table=rows(ev/'contact.csv')
 trace=list(map(json.loads,(ev/'skull-models.jsonl').read_bytes().splitlines()))
 assert len(trace)==len(table)>300
 checked=set()
 errors=[]
 for q,r in zip(table,trace):
  assert q['sample']==r['stem'] and q['sample_sha256']==r['digest']
  x=cr[r['step']]
  assert x['stage']==q['profile']==r['profile']
  i='MF'.index(r['rig'][0])
  assert r['parameters']==x['config']['models'][i]
  data=x['cranial']['readings'][i]
  assert r['rig']==data['sex']+str(data['lod'])
  for j,k in enumerate(['left_mm','right_mm']):errors.append(abs(data['gap_mm'][j]-float(q[k])))
  checked.add((r['step'],i))
 assert len(checked)==len(trace)
 assert all((r['n'],i) in checked for i in range(2) for r in cr if r['stage'].startswith('motion-'))
 assert max(errors)<.002
 checks.fit(table)
 print('PASS skull HUD, C1-C2 yaw and jaw motion',len(trace),'paired readings, max deviation (mm)',max(errors))
 for name,data in [('face',face),('skull',cr)]:
  ids=read(ev/f'{name}-stills.json')
  for label,n in ids.items():assert data[n]['stage']==label or data[n]['stage']+'-left'==label or data[n]['stage']+'-right'==label
  check_clip(ev/f'{name}.mp4',len(data),{n:f'{name}-{key}.jpg' for key,n in ids.items()})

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
