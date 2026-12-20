"""Recheck the submitted archives, Windows traces, telemetry and media. No UI."""
from pathlib import Path
from zipfile import ZipFile
import json,hashlib,math,sys,subprocess,statistics
from PIL import Image,ImageChops,ImageStat
if not __debug__:raise RuntimeError('assertions required')
root=Path(__file__).resolve().parents[1]
import csv
allocation='--allocation' in sys.argv
if allocation:sys.argv.remove('--allocation')
dual='--origins' in sys.argv
if dual:sys.argv.remove('--origins')
split=dual or '--heads' in sys.argv
if '--heads' in sys.argv:sys.argv.remove('--heads')
loadpath='--load' in sys.argv
if loadpath:sys.argv.remove('--load')
insertion='--insertion' in sys.argv
if insertion:sys.argv.remove('--insertion')
insertion=insertion or loadpath or split
version='P2.57b' if allocation else 'P2.56c' if dual else 'P2.55d' if split else 'P2.54b' if loadpath else 'P2.53h' if insertion else 'P2.53d'
folder='allocation57' if allocation else 'humerus56' if dual else 'heads55' if split else 'load54' if loadpath else 'insertion53' if insertion else 'belly53'
ev=root/'evidence'/folder
dist=root/'dist'
def read(p):return json.loads(p.read_bytes())
def digest(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def get(s):
 events=[json.loads(l) for l in (ev/(s+'-run.jsonl')).read_bytes().splitlines()]
 assert events[-1]['event']=='escape'
 return events
m=read(dist/f'LIVS-{version}-Win64.json')
assert m['source']==('5bbeb55219598df434a037271502bc5457807b73' if allocation else 'da61f639a2e911a8326c8745ead43fee853ff5e8' if dual else '2ae129d319a9a031c06a1bba7ccfee0e8288f59d' if split else '491b5341d6c9fe03c833623c53ccd43d0bf1eed5' if loadpath else '95d65baaae5ad2b2068ff41055422fb88575e92b' if insertion else '634772b6ac89dde6a6bd6b617b6b675b8541962f')
for f,r in m['masters'].items():assert digest((root/'master'/f).read_bytes())==r
p=dist/f'LIVS-{version}-Win64.zip'
assert digest(p.read_bytes())==m['zip']
with ZipFile(p) as z:
 assert not z.testzip() and sorted(z.namelist())==sorted(m['files'])
 for k,v in m['files'].items():assert digest(z.read(k))==v
print('PASS masters, ZIP, contents',m['zip'])
old=read(ev.parent/('humerus56' if allocation else 'heads55' if dual else 'load54' if split else 'insertion53' if loadpath else 'belly53' if insertion else 'lower52')/'full-result.json')
prior=read(dist/('LIVS-P2.56c-Win64.json' if allocation else 'LIVS-P2.55d-Win64.json' if dual else 'LIVS-P2.54b-Win64.json' if split else 'LIVS-P2.53h-Win64.json' if loadpath else 'LIVS-P2.53d-Win64.json' if insertion else 'LIVS-P2.52d-Win64.json'))
assert {k for k,v in m['baked'].items() if prior['baked'][k]!=v}=={'M.bin','F.bin'}
assert {k for k,v in m['masters'].items() if prior['masters'][k]!=v}=={'Adults.blend'}
assert old['exe_sha256']==m['files']['LIVS.exe']['sha256']
assert old['pck_sha256']==prior['files']['LIVS.pck']['sha256']!=m['files']['LIVS.pck']['sha256']
pids={old['pid']}
for s in ['bench','full','restore','flexor']+(['repeat'] if split else []):
 record=read(ev/(s+'-result.json'))
 for k in ['link_sha256','link_path','exe']:assert record[k]==old[k]
 assert record['exe'].startswith('D:') and record['build']==m['build'] and record['exit']==0 and record['last_event']=='escape'
 for ext in ['exe','pck']:assert record[ext+'_sha256']==m['files']['LIVS.'+ext]['sha256']
 e=get(s)[0]
 assert e['pid']==record['pid'] and e['build']==m['build'] and e['path']==record['exe'].replace(chr(92),'/')
 pids.add(record['pid'])
 print('PASS',s,e['pid'],e['path'],record['startup_ms'],'ms')
assert len(pids)==(6 if split else 5)
assert all((ev/name).read_bytes()==(ev.parent/'before.png').read_bytes() for name in ['before.png','after.png','flex-before.png','flex-after.png']+(['repeat-before.png','repeat-after.png'] if split else []))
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
for suite in (['bench','repeat'] if split else ['bench']):
 print(suite)
 mem=read(ev/('os.json' if suite=='bench' else 'repeat-os.json'))
 print('scenario     median   p95    max   edit    RAM MiB  GPU MiB')
 for row in get(suite):
  if row['event']!='bench':continue
  k=row['name'];a=row['samples'];v=mem[k]
  assert row['size'][:2]==[1152,648] and len(a)==140
  assert abs(statistics.median(a)-row['median'])<1e-5 and sorted(a)[132]==row['p95'] and max(a)==row['max']
  assert v['matches']>0 and v['gpu']>0
  print(f"{k:11s}",*[f"{row[j]:6.2f}" for j in ['median','p95','max','edit']],*[f"{v[j]/2**20:8.2f}" for j in ['ram','gpu']])
 assert len(mem)==20
 print('Budget exceptions', [r['name'] for r in get(suite) if r['event']=='bench' and (r['median']>16.67 or r['p95']>25 or r['max']>50 or mem[r['name']]['ram']>1536*2**20 or mem[r['name']]['gpu']>1024*2**20)])
 assert {r['name'] for r in get(suite) if r['event']=='bench'}==set(mem)
 if suite=='repeat':
  series=lambda s:[(r['name'],r['count'],r['offscreen'],r['size']) for r in get(s) if r['event']=='bench']
  assert series(suite)==series('bench')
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
from collections import defaultdict
flex=frames("flexor")
stages=defaultdict(list)
by_id={}
for r in flex:
    stages[r['stage']].append(r)
    if 'hash' in r['flexor']:by_id[r['n']]=r
with (ev/'geometry.csv').open(newline='') as stream:data=list(csv.DictReader(stream))
assert len(data)==len(by_id)>650 and {int(q['n']) for q in data}==set(by_id)
for q in data:
    r=by_id[int(q['n'])]
    x=r['flexor']
    assert q['stage']==r['stage'] and q['sha256']==x['hash']
    assert abs(x['peak']-float(q['skin_peak']))<.001
    assert abs(x['factor']-float(q['factor']))<1e-5
    assert abs(float(q['angle'])-x['angle'])<1e-5
    assert abs(x['depth']-float(q['skin_front']))<.002,(r['n'],x['depth'],q['skin_front'])
print('PASS',len(data),'frame hashes,', '68%' if allocation else '53%', 'skin slice and peak displacement')
for item in ('skin','bone','mantle','neighbor','skin_mantle','self','skin_self'):
    hits=[sum(int(q[mode+'_'+item])>0 for q in data) for mode in ('ref','run')]
    print(item,'control and driven rows with triangle pairs',hits)
    if insertion or item!='bone':assert hits==[0,0]
    else:
        failed=[(q['stage'],int(q['n']),int(q['ref_bone']),int(q['run_bone'])) for q in data if int(q['ref_bone']) or int(q['run_bone'])]
        assert failed==[('M0-6-release',669,6,6),('M1-6-release',1354,6,6)]
        print("UNRESOLVED upper arm bone crossings",failed)
for field in ['long_mid','long_dist','short_mid','short_dist','deep_mid','deep_dist','long_ml','short_ml','deep_ml']:
    vals=[float(q['run_'+field])/float(q['ref_'+field]) for q in data if float(q['factor'])>.9]
    print(field,'ratio min,median,max',*(round(x,5) for x in (min(vals),statistics.median(vals),max(vals))))
profiles=[{},{"Biceps":-1},{"Biceps":.5},{"Biceps":1},{"Fat":1,"ArmShare":1},{"Biceps":1,"Triceps":.75,"Fat":1,"ArmShare":1},{"Biceps":.75,"Triceps":-.25,"Fat":.25,"ArmShare":-.5,"UpperArm":.25,"Forearm":-.25}]
if split:
    assert all(int(q[k])==0 for q in data for k in (('both_radius',) if dual else ('both_humerus','both_radius')))
    subprocess.run([sys.executable,'-B',root/'contraction/check_heads.py']+(['--origins','--allocation'] if allocation else ['--origins'] if dual else []),check=True)
elif insertion:
    for q in data:
        assert all(int(q[key])==0 for key in ('deep_humerus','deep_ulna','deep_radius')),q
        assert 0<float(q['ulna_mm'])<1,q
    for sex in 'MF':
        vals=[float(q['ulna_mm']) for q in data if q['stage'].startswith(sex)]
        print('BF5 Win64',sex,len(vals),'distal ring to ulna mm',min(vals),max(vals))
    for version,expected in [('d',69),('h',0)]:
        with (root/'contraction/trials'/('arm-'+version+'.csv')).open(newline='') as fh:
            table=list(csv.DictReader(fh))
        assert len(table)==2948 and len({(q['rig'],q['profile'],q['frame']) for q in table})==2948
        assert sum(int(q['humerus'])>0 for q in table)==expected
        assert all(int(q[k])==0 for q in table for k in ('radius','ulna','biceps','internal'))
        if version=='h':assert all(0<float(q['ulna_mm'])<1 for q in table)
    print('BF5 headless 2 x 2948 samples, humerus hits 69 -> 0')
peaks=[]
for tag in ('M0','M1','F0','F1'):
    idx=int(tag[0]=='F')
    lod=int(tag[1])
    peer=set()
    rest=[]
    for k,profile in enumerate(profiles):
        def group(phase):return stages[f'{tag}-{k}-{phase}']
        def end(phase):return group(phase)[-1]
        assert group('approach')[0]['keys'][-2:]==['G','4']
        assert group('control')[0]['keys']==['M'] and group('carrybase')[0]['keys']==['M']
        assert group('move')[0]['keys'][-1]=='K' and group('release')[0]['keys'][-2:]==['M','G']
        layers={'bone':1,'muscle':2,'support':3,'skin':0} if k in (0,5) else {}
        for name,ix in layers.items():
            assert group(name)[0]['keys'][-1]=='L' and end(name)['layer']==ix
        for phase in ['approach','hold','control',*layers,'move','carry','carrybase','release']:
            sequence=group(phase)
            assert sequence
            peer.add(sequence[-1]['flexor']['peer'])
            for j,r in enumerate(sequence):
                cfg=r['config']
                x=r['flexor']
                assert x['visible'] and x['local']==j and cfg['selected']==idx and cfg['models'][idx]==profile
                assert cfg['models'][1-idx]=={} and cfg['view']==8 and not cfg['pair']
                assert r['models'][idx]['lod']==lod and r['models'][idx]['visible']
                assert x['enabled']==(phase not in ('control','carrybase'))
                drive=min(1,max(0,(x['angle']-.04)/1.32))
                expected=drive*drive*(3-2*drive) if x['enabled'] else 0.
                assert abs(x['factor']-expected)<1e-5
                assert [i for i,v in x['rendered']]==[[lod],[],[3],[3,4]][r['layer']]
                for i,w in x['rendered']:assert abs(w-x['weights'][i])<1e-6
                if r['grip']==2:
                    assert r['contact'][1]==0 and max(map(abs,r['contact'][0][:2]))<.002 and r['contact'][0][2]>0
                if phase not in ['approach','release']:assert r['grip']==2
            assert sequence[-1]['flexor']['peer_drive']==0.
        for name,against,target in [('hold','control',(.255,1.07,.355)),('carry','carrybase',(.193,1.165,.397))]:
            on,off=end(name),end(against)
            assert math.dist(on['piece'],target)<.0001
            assert on['piece']==off['piece'] and on['contact']==off['contact'] and on['config']==off['config']
            for field in ('axis','angle','held','rest'):assert on['flexor'][field]==off['flexor'][field]
            assert on['flexor']['peak']>0.5 and off['flexor']['peak']==off['flexor']['depth']==0.
            peaks.append(on['flexor']['depth'])
        assert end('release')['grip']==4 and abs(end('release')['piece'][1]-.018)<1e-5
        assert abs(end('release')['flexor']['factor'])<1e-6
        if k<6:rest.append(end('hold')['flexor']['rest'])
    assert len(peer)==1 and all(x==rest[0] for x in rest)
    r=stages[tag+'-0-carry'][-1]
    print(tag,'7 profiles, held and released, peer stable. Carry front and peak mm',round(r['flexor']['depth'],4),round(r['flexor']['peak'],4))
print('PASS 28 matched trajectories, elbow input, mesh weights, support, controls and contacts',len(flex),'frames')
print('Front travel range mm',min(peaks),max(peaks))
stills=read(ev/'flexor-stills.json')
assert len(stills)==68 and all(flex[n]['stage']==key for key,n in stills.items())
check_clip(ev/'flexor.mp4',len(flex),{v:k+'.jpg' for k,v in stills.items()})
cuts=read(ev/'cuts.json')
assert len(cuts)==4
ids=[]
for tag,(start,stop) in zip(('M0','M1','F0','F1'),cuts):
    q=list(range(start,stop+1))
    assert q==[r['n'] for r in flex if r['stage'].startswith(tag+'-0-')]
    ids.extend(q)
check_clip(ev/'short.mp4',len(ids),{ids.index(n):k+'.jpg' for k,n in stills.items() if n in ids})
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

if loadpath:
    subprocess.run([sys.executable,'-B',root/'contraction/check_lengths.py'],check=True)
elif insertion and not split:
    subprocess.run([sys.executable,'-B',root/'contraction/paired.py'],check=True)
    with (ev/'prior-ordered.csv').open(newline='') as f:prior_rows=list(csv.DictReader(f))
    with (ev.parent/'belly53/geometry.csv').open(newline='') as f:original=list(csv.DictReader(f))
    diffs=[]
    assert len(prior_rows)==len(original)==736
    for r,s in zip(prior_rows,original):
        for key in r:
            if r[key]!=s[key]:
                assert key.endswith(('_dist','_mid'))
                diffs.append(abs(float(r[key])-float(s[key])))
    assert max(diffs)<.0004
    for label,rows in [('belly53',prior_rows),('insertion53',data)]:
        with (ev/(label+'.flex')).open('rb') as fp:
            sha=hashlib.sha256()
            for _ in range(16):
                size=int.from_bytes(fp.read(4),'little')
                assert size>0
                x=fp.read(size)
                assert len(x)==size
                sha.update(x)
            assert not fp.read(1)
        assert sha.hexdigest()==next(r['sha256'] for r in rows if r['n']=='669')
    with Image.open(ev/'section.png') as im:
        assert im.size==(2640,1464)
        im.verify()
    print('PASS frame 669 buffers, paired motion, ordering difference mm',max(diffs))
