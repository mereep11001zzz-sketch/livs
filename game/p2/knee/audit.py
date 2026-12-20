"""Recheck the submitted archives, Windows traces, telemetry and media. No UI."""
from pathlib import Path
from zipfile import ZipFile
import json,hashlib,math,sys,subprocess,statistics
from PIL import Image,ImageChops,ImageStat
if not __debug__:raise RuntimeError('assertions required')
root=Path(__file__).resolve().parents[1]
crease='--crease' in sys.argv
flex=crease or '--flex' in sys.argv
version='P2.40' if crease else 'P2.39' if flex else 'P2.38a'
ev=root/'evidence'/('crease40' if crease else 'flex39' if flex else 'knee38')
dist=root/'dist'
def read(p):return json.loads(p.read_bytes())
def digest(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def get(s):
 events=[json.loads(l) for l in (ev/(s+'-run.jsonl')).read_bytes().splitlines()]
 assert events[-1]['event']=='escape'
 return events
m=read(dist/f'LIVS-{version}-Win64.json')
assert m['source']==('8e00c4dc6efce5761ebc311b17d10024249b652e' if crease else '29e3f8610707d13a4b9c0d0789ef2aecaa39d4aa' if flex else '18392eaa7ecb13e39196ca47973dcb7d44944870')
for f,r in m['masters'].items():assert digest((root/'master'/f).read_bytes())==r
p=dist/f'LIVS-{version}-Win64.zip'
assert digest(p.read_bytes())==m['zip']
with ZipFile(p) as z:
 assert not z.testzip() and sorted(z.namelist())==sorted(m['files'])
 for k,v in m['files'].items():assert digest(z.read(k))==v
print('PASS masters, ZIP, contents',m['zip'])
trial=read(root/'knee/trial/full-frame.json')
assert trial['n']==735 and trial['models'][0]['strain']['knee'][2]<.75
attempt=read(root/'knee/trial/result.json')
assert attempt['pck_sha256']==read(root/'knee/trial/LIVS-P2.38-Win64.json')['files']['LIVS.pck']['sha256']!=m['files']['LIVS.pck']['sha256']
old=read(ev.parent/('flex39' if crease else 'knee38' if flex else 'toes37')/'full-result.json')
prior=read(dist/('LIVS-P2.39-Win64.json' if crease else 'LIVS-P2.38a-Win64.json' if flex else 'LIVS-P2.37-Win64.json'))
assert {k for k in m['baked'] if m['baked'][k]!=prior['baked'][k]}==({'M.bin','MX.bin'} if crease else {'M.bin','F.bin','MX.bin','FX.bin'})
assert {k for k in m['masters'] if m['masters'][k]!=prior['masters'][k]}==(set() if flex else {'Adults.blend','Forearm.blend'})
assert old['exe_sha256']==m['files']['LIVS.exe']['sha256']
assert old['pck_sha256']!=m['files']['LIVS.pck']['sha256']
assert attempt['link_sha256']==old['link_sha256'] and attempt['exe']==old['exe']
pids={old['pid']}
for s in ['knee','foot','reload','full','restore','bench']:
 record=read(ev/(s+'-result.json'))
 for k in ['link_sha256','link_path','exe']:assert record[k]==old[k]
 assert record['exe'].startswith('D:') and record['build']==m['build'] and record['exit']==0 and record['last_event']=='escape'
 for ext in ['exe','pck']:assert record[ext+'_sha256']==m['files']['LIVS.'+ext]['sha256']
 e=get(s)[0]
 assert e['pid']==record['pid'] and e['build']==m['build'] and e['path']==record['exe'].replace(chr(92),'/')
 pids.add(record['pid'])
 print('PASS',s,e['pid'],e['path'],record['startup_ms'],'ms')
assert len(pids)==7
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
groups={'knee':{}}
group=rows(ev/'base.csv')
assert len(group)==120
assert all(min(int(x[k]) for k in ['left','top','right','bottom'])>=24 for x in group)
groups['base']={int(x['frame']):x for x in group}
foot=frames('foot')
reloaded=frames('reload')
assert len(foot)==836 and len(reloaded)==41
traces={name:list(chunk) for name,chunk in itertools.groupby(foot,key=lambda r:r['stage'])}
keys=[key for r in foot for key in r['keys']]
assert all(k in keys for k in ('Up','Down','Right','W','5','6','L','N','T','F10'))
for base in ('lift','curl','frozen'):
 selected=[traces[base+suffix][-1] for suffix in (('-skin' if base=='frozen' else ''),'-bone','-flexor','-pad')]
 assert all(x['layer']==j and x['config']==selected[0]['config'] and x['step']==selected[0]['step'] for j,x in enumerate(selected))
 assert len({x['surface_sha256']for x in selected[:3]})==1
assert all(x['cadence']==2 for x in traces['frozen-skin'])
assert all(x['cadence']==1 for x in traces['slow-walk'])
assert all(a['bones']==86 for r in foot for a in r['models'])
assert all(a['bones']==68 for a in last('forearm')['models'])
for lod,name in enumerate(('near','far')):
 assert all(x['lod']==lod for x in traces[name+'-walk'][-1]['models'])
 assert traces[name+'-walk'][-1]['step']['state']==2 and not traces[name+'-stop'][-1]['step']['state']
 assert traces[name+'-pads'][-1]['layer']==3 and traces[name+'-pads'][-1]['config']==traces[name+'-edit'][-1]['config']
def peak(records,key):return max(abs(float(x[key]))for x in records if x[key])
knees=frames('knee')
assert len(knees)==623
kt={name:list(chunk)for name,chunk in itertools.groupby(knees,key=lambda e:e['stage'])}
assert set(['7','Period','Comma','C','T','W','6','Space','L','N','Tab','F10'])<={k for e in knees for k in e['keys']}
assert all(a['bones']==86 for r in knees for a in r['models'])
for name in ['mid','rest','deep','oblique','front','near','far','frozen']:
 block=[e for layer in ['skin','bone','tendon']for e in kt[name+'-'+layer]]
 assert [e['layer']for e in block]==[j//9 for j in range(27)]
 assert len({e['surface_sha256'] for e in block})==1
 assert all(e['config']==block[0]['config'] for e in block)
assert all(e['speed']==2 for e in kt['frozen-skin']) and all(e['speed']==1 for e in kt['slow'])
assert [kt[k+'-bone'][0]['view_id'] for k in ['deep','oblique','front']]==[0,1,2]
for j,label in enumerate(['near','far']):
 assert all(a['lod']==j for x in kt[label+'-walk']for a in x['models'])
 assert kt[label+'-walk'][-1]['travel']>kt[label+'-walk'][0]['travel']+.1
for name in ['rest-skin','mid-skin','deep-skin','release']:
 print('POSE',name,[a['left'] for a in kt[name][-1]['knees']])
save=read(ev/'edited.json')
assert save==kt['saved'][-1]['config']==reloaded[0]['config']==reloaded[-1]['config']
assert all(a['left'][0]>80 for a in kt['saved'][-1]['knees'])
assert all(abs(leg[i])<.01 for r in reloaded for a in r['models'] for leg in a['angles'] for i in (0,1))
assert all(len(edits)==5 for edits in save['models']) and save['models'][0]!=save['models'][1]
print('PASS same poses, opposed edits, restart without squat')
with np.load(ev/'knee.npz',allow_pickle=False) as ar:
 assert set(ar.files)=={e['surface_sha256'] for e in knees}
 for sha in ar.files:assert hashlib.sha256(ar[sha].tobytes()).hexdigest()==sha
suites=[('pose',664),('edge',1496),('extra',480)]
if flex:suites.append(('combined',1536))
for name,total in suites+[('live',2492)]:
 g=rows(ev/(name+'.csv'))
 assert len(g)==total and all(not r['issue'] and r['inside']=='1' and r['internal']==r['skin']==r['fold']=='0' for r in g)
 assert peak(g,'attachment_mm')<.25 and peak(g,'joint_error')<.001 and peak(g,'tether_error')<.001
 assert min(float(r['cap_vertex_gap'])for r in g)>2
 assert peak(g,'rotation_error')<.0001
 print('Maximum sagittal projection difference in degrees',max(abs(float(r['cap_deg'])-.66*float(r['knee_deg']))for r in g))
 if crease and name!='live':
  panel=rows(ev/(name+'-folds.csv'))
  assert [(r['n'],r['stage'],r['subject'],r['side'])for r in panel]==[(r['n'],r['stage'],r['subject'],r['side'])for r in g]
  assert all(float(r['peak95'])<=float(r['peak140'])<90 and r['count90']=='0' for r in panel)
  print('PASS adjacent faces',name,len(panel),peak(panel,'peak140'))
 if name=='combined':
  assert len({r['stage'] for r in g})==12*16
  assert 'sole vertices 667200, maximum error (m) 0.0' in (ev/'combined.log').read_text()
 if name=='live':
  assert [(int(r['n']),r['stage'],r['subject'],r['side'])for r in g]==[(x['n'],x['stage'],a['subject'],side)for x in knees for a in x['knees']for side in 'LR']
  for r in g:
   leg=knees[int(r['n'])]['knees']['MF'.index(r['subject'][0])]['left' if r['side']=='L' else 'right']
   assert math.dist(leg,[float(r[k])for k in ['knee_deg','cap_deg','tether_mm']])<.001
 print('PASS knee',name,total,'minimum vertex clearance',min(float(r['cap_vertex_gap'])for r in g),'max attachment error',peak(g,'attachment_mm'))

material=rows(ev/'strain.csv')
assert [(r['frame'],r['subject'],r['side'],r['stage'])for r in material]==[(r['n'],r['subject'],r['side'],r['stage'])for r in g]
for i,s in enumerate('MF'):
 pose=next(r for r in material if r['subject']==s+'0' and r['side']=='L' and r['stage']=='deep-skin')
 assert abs(float(pose['p05'])-last('squat-side')['models'][i]['strain']['knee'][2])<.0001
print('Knee p05 at full squat', [item['strain']['knee'][2]for item in last('squat-side')['models']])
if flex:
 details=rows(ev/'area.csv')
 before=rows(root/'flex/before.csv')
 previous=rows(ev.parent/'knee38/strain.csv')
 assert len(details)==len(before)==len(material)==len(previous)==2492
 older=[r for r in map(json.loads,(ev.parent/'knee38/knee-run.jsonl').read_bytes().splitlines()) if r['event']=='frame']
 assert len(older)==len(knees)
 for oldrow,new in zip(older,knees):
  for col in ('stage','config','layer','speed','view_id','span'):assert oldrow[col]==new[col],(new['n'],col)
  assert oldrow['keys']==[k for k in new['keys'] if k!='8']
  for oldleg,leg in zip(oldrow['knees'],new['knees']):
   for side in ('left','right'):assert math.dist(leg[side],oldleg[side])<.001
 for d,b,r,p in zip(details,before,material,previous):
  assert d['n']==b['n']==r['frame']==p['frame']
  assert d['side']==b['side']==r['side']==p['side']
  assert d['subject']==b['subject']==r['subject']==p['subject']
  assert float(r['p05'])>.75 and float(r['min'])>=.5 and float(r['max'])<=1.5
  if float(d['angle'])>40:assert float(d['front'])>1.02 and float(d['back'])<.98
  assert bool(int(d['visible']))==(knees[int(d['n'])]['show_leg']==d['side'])
 for n,side in [(276,'L'),(291,'R'),(292,'R')]:
  i=4*n+int(side=='R')
  assert knees[n]['show_leg']==side and float(previous[i]['p05'])<=.75
  print('Recovered',n,side,previous[i]['p05'],material[i]['p05'])
 assert peak(details,'residual_mm')<.001 and peak(details,'panel_error')<.00001
 print('PASS flexion. Min edge, min p05, max p95, max edge',min(float(r['min'])for r in material),min(float(r['p05'])for r in material),peak(material,'p95'),peak(material,'max'))
 print('PASS skin from recorded weights, mm',peak(details,'residual_mm'),'area panel error',peak(details,'panel_error'))
 if crease:
  oldframes=[r for r in map(json.loads,(ev.parent/'flex39/knee-run.jsonl').read_bytes().splitlines())if r['event']=='frame']
  assert len(oldframes)==len(knees)
  for prev,now in zip(oldframes,knees):
   for key in ['stage','config','layer','speed','view_id','span','keys','show_leg']:
    assert prev[key]==now[key]
   for pa,pb in zip(prev['knees'],now['knees']):
    for side in ['left','right','weights']:assert math.dist(pa[side],pb[side])<1e-5
  prior_angles=rows(ev.parent/'flex39/area.csv')
  assert sum(int(d['over90'])>0 for d in prior_angles)==614
  assert len(prior_angles)==len(details) and all(int(d['over90'])==0 and float(d['sharp'])<90 for d in details)
  for x,y in zip(prior_angles,details):
   assert all(x[k]==y[k]for k in ('subject','n','side','stage','visible'))
   if x['subject'][0]=='F':assert x==y
  print('PASS dihedral. Old/new peak',peak(prior_angles,'sharp'),peak(details,'sharp'))
  old_edges,new_edges=[rows(ev/file)for file in ('prior-cuts.csv','cuts.csv')]
  assert len(old_edges)==len(new_edges)==1732
  assert all(x['missing']=='0' and x['probes']=='41' for x in new_edges+old_edges)
  for a,b in zip(old_edges,new_edges):
   assert all(a[k]==b[k] for k in ('frame','stage','body','leg','end'))
  assert peak(new_edges,'max_px')<peak(old_edges,'max_px')
  print('PASS section lines. Old/new maximum pixel deviation',peak(old_edges,'max_px'),peak(new_edges,'max_px'))
 else:
  for sequence in [before,details]:
   print('OPEN peak dihedral and knees above 90 degrees',peak(sequence,'sharp'),sum(int(d['over90'])>0 for d in sequence))
else:
 print('OPEN p05 <= .75 across the sequence',[(r['frame'],r['subject'],r['side'],r['p05'])for r in material if float(r['p05'])<=.75])
 print('OPEN edge min and max',min(float(r['min'])for r in material),peak(material,'max'))
for name,count in [('base',948),('bend',316),('bounds',632),('variant',474),('timing',1964)]:
 records=rows(ev/('stride-'+name+'.csv'))
 assert len(records)==count*2 and all(int(x['pairs'])==0 for x in records)
 assert peak(records,'length')<.1 and min(float(x['min_y']) for x in records)>-.01
 assert all(peak(records,col)<2 for col in ['drift','step','all_step'])
 assert all(abs(float(x['min_y']))<2 for x in records if x['contact']=='1')
 if name=='timing':assert set(float(x['hz'])for x in records)=={24,60,120}
 print('PASS gait',name,count,'frames. Ground dt, drift, length mm',*[peak(records,col) for col in ('all_step','drift','length')])
with np.load(ev/'foot.npz',allow_pickle=False) as ar:
 assert set(ar.files)=={e['surface_sha256'] for e in foot}
 for sha in ar.files:assert hashlib.sha256(ar[sha].tobytes()).hexdigest()==sha
geo=rows(ev/'foot.csv')
assert [(int(r['frame']),r['stage'],r['sex'],r['side'],int(r['lod'])) for r in geo]==[(x['n'],x['stage'],a['sex'],side,a['lod']) for x in foot for a in x['models'] for side in 'LR']
assert all(x['skin']==x['internal']==x['fold']=='0' for x in geo)
assert peak(geo,'rig_error')<.001 and peak(geo,'pivot_error')<.01
assert all(bool(x['rig_error'])==(foot[int(x['frame'])]['layer']==3) for x in geo)
assert all(float(x[k])>=-.001 for x in geo for k in ('heel','ball'))
assert all(peak(geo,k)<2 for k in ('step','drift','gap'))
print('PASS',len(geo),'foot frames. Geometry, pivots and stance mm', {k:peak(geo,k)for k in ('rig_error','pivot_error','step','drift','gap')})
for digit in range(1,6):
 for pose in ['lift','curl']:
  frame=traces[pose+'-'+str(digit)][-1]['n']
  a=[x for x in geo if int(x['frame'])==frame]
  assert len(a)==4
  assert all(int(x['toe'])==digit and abs(float(x['angle'])-(17 if pose=='lift' else 13))<.05 for x in a)
  assert all(abs(float(x['dip'])-(0 if pose=='lift' else (23 if digit==1 else 14.03)))<.05 for x in a)
  if digit>1:assert all(abs(float(x['pip'])-(0 if pose=='lift' else 23))<.05 for x in a)
  assert all(float(x['tip'+str(digit)])>2 and float(x['tendon'])>1 for x in a)
  cross=max(peak(a,'tip'+str(k))for k in range(1,6) if k!=digit)
  assert cross<.01
  print('PASS digit',digit,pose,frame,'min tip motion, max other tip motion mm',min(float(x['tip'+str(digit)])for x in a),cross)
for s in 'MF':
 for side in 'LR':
  for lod in '01':
   batch=[x for x in geo if x['sex']==s and x['side']==side and x['lod']==lod and x['stage'] in ('near-walk','far-walk')]
   take=[x for x in batch if x['support']=='1' and float(x['roll'])>27]
   assert take and all(float(x['heel'])>20 and float(x['ball'])<2 and abs(float(x['angle'])-float(x['roll']))<.05 for x in take)
   assert peak(batch,'ball')>50
   print('PASS push off',s,side,lod,'frame',take[0]['frame'],'heel',take[0]['heel'],'forefoot',take[0]['ball'])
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
lookup={n:title+'.jpg' for title,n in read(ev/'knee-stills.json').items()}
assert all(('knee-'+knees[n]['stage']+'.jpg'==title or title==f'motion-{n}.jpg') for n,title in lookup.items())
lookup[len(knees)+17]='reload.jpg'
check_clip(ev/'knee.mp4',len(knees)+len(reloaded),lookup,'knee',0)
checked=0
for line in (ev/'media.sha256').read_text().splitlines():
 expected,name=line.split('  ',1)
 assert hashlib.sha256((ev/name).read_bytes()).hexdigest()==expected,name
 checked+=1
print('PASS checksums',checked)
