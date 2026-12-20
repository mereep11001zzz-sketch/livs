"""Collect original Win64 screenshots and the saved profile."""
from pathlib import Path
import shutil,sys,json,itertools,subprocess,hashlib
root=Path(__file__).resolve().parents[1]
cranial='--cranial' in sys.argv
if cranial:sys.argv.remove('--cranial')
hip="--hip" in sys.argv
if hip:sys.argv.remove("--hip")
hip=hip or cranial
pelvis=hip or "--pelvis" in sys.argv
if '--pelvis' in sys.argv:sys.argv.remove("--pelvis")
version="P2.50f" if cranial else "P2.48a" if hip else "P2.47" if pelvis else "P2.46"
folder="cranial50" if cranial else "hip48a" if hip else "pelvis47" if pelvis else "thigh46"
# Optional staged collection while hair capture and pose reconstruction run.
part='all'
if '--part' in sys.argv:
 assert cranial
 i=sys.argv.index('--part')
 part=sys.argv[i+1]
 del sys.argv[i:i+2]
 assert part in ['body','hair','hashes']
out=root/'evidence'/folder
def checksums():
 (out/'media.sha256').write_text(''.join(f'{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(out).as_posix()}\n' for f in sorted(out.rglob('*')) if f.suffix in ['.jpg','.npz','.png','.mp4','.json','.jsonl','.txt','.csv']))
if part=='hashes':
 checksums()
 sys.exit(0)
runs=Path(sys.argv[1])
body=runs/'body'
suites={'thigh':body/'thigh','bench':body/'bench','full':runs/'full','restore':runs/'restore'}
if cranial:
 suites.update(skull=body/'cranial',face=body/'face')
 if part!='body':suites.update(drape=body/'drape',groom=body/'groom')
 shutil.copyfile(body/'cranial/models.jsonl',out/'skull-models.jsonl')
shutil.copyfile(body/'thigh/models.jsonl',out/'models.jsonl')
for label,p in suites.items():
 for n in ['run.jsonl','result.json']:shutil.copyfile(p/n,out/(label+'-'+n))
shutil.copyfile(body/'bench/os.json',out/'os.json')
shutil.copyfile(runs/'p2-person.json',out/'full-saved.json')
frames=[r for r in map(json.loads,(out/'full-run.jsonl').read_bytes().splitlines()) if r['event']=='frame']
stills={}
for name,rows in itertools.groupby(frames,key=lambda r:r['stage']):
 if name in ['FRONT','PROFILE','BACK','3/4','Bone','Muscle','Support','Surface','FACE','EAR','HAND','FEET','bare','hair-1','hair-2','hair-3','saved','close','open','squat-side','rise-side','jaw','blink','motion-T','motion-W','motion-R','turn','settle','simplified','detailed']:
  if name in stills:continue
  name=name.replace('/','-')
  group=list(rows)
  n=(max(group,key=lambda r:r['blink']) if name=='blink' else group[-1])['n']
  stills[name]=n
  shutil.copyfile(runs/'full'/f'{n:04d}.jpg',out/(name+'.jpg'))
(out/'stills.json').write_text(json.dumps(stills,indent=2)+'\n')
shots={}
for row in map(json.loads,(out/'thigh-run.jsonl').read_bytes().splitlines()):
 if row['event']!='frame':continue
 name=row['stage']
 if hip and (name.startswith('skin-') or name.endswith('-compression')):shots[name]=row['n']
 if pelvis and (name.startswith('hip-') or name=='move-hip-bend'):shots[name]=row['n']
 if name.startswith(('full-','low-')):shots[name]=row['n']
 if name.startswith('move-') and name.endswith('crouch'):shots[name]=row['n']
for name,n in shots.items():shutil.copyfile(body/'thigh'/f'{n:04d}.jpg',out/(name+'.jpg'))
(out/'thigh-stills.json').write_text(json.dumps(shots,indent=2)+'\n')
shutil.copyfile(suites['restore']/'0017.jpg',out/'restore.jpg')
def encode(output,sets):
 cmd=[sys.argv[2],'-v','error','-n']
 for s in sets:cmd+=['-framerate','30','-i',str(suites[s]/'%04d.jpg')]
 filt=''.join('[%d:v]'%j for j in range(len(sets)))+'concat=n=%d:v=1:a=0[out]'%len(sets)
 subprocess.run(cmd+['-filter_complex',filt,'-map','[out]','-an','-pix_fmt','yuv420p','-c:v','libx264','-threads','4','-crf','19','-movflags','+faststart',str(out/output)],check=True)
if pelvis:
 for n in (230,234,573):
  shutil.copyfile(body/'thigh'/f'{n:04d}.jpg',out/f'flex-{n}.jpg')
if cranial and part!='hair':
 for s in ['skull','face']:
  data=[r for r in map(json.loads,(out/(s+'-run.jsonl')).read_bytes().splitlines()) if r['event']=='frame']
  ids={}
  for name,group in itertools.groupby(data,key=lambda r:r['stage']):
   if s=='face' and not name.startswith(('face-0-0-','face-2-1-','turn-','special-')):continue
   chunk=list(group)
   item=max(chunk,key=lambda r:r['blink']) if 'blink' in name or 'both' in name else chunk[-1]
   ids[name]=item['n']
  if s=='skull':
   for name in ['motion-yaw','motion-turn-low']:
    items=[r for r in data if r['stage']==name]
    for suffix,fn in [('left',min),('right',max)]:
     ids[name+'-'+suffix]=fn(items,key=lambda r:r['cranial']['readings'][0]['turn'][0])['n']
  for key,n in ids.items():shutil.copyfile(suites[s]/f'{n:04d}.jpg',out/f'{s}-{key}.jpg')
  (out/f'{s}-stills.json').write_text(json.dumps(ids,indent=2)+'\n')
  encode(s+'.mp4',[s])
if cranial and part!='body':
 shots={}
 for row in map(json.loads,(out/'groom-run.jsonl').read_bytes().splitlines()):
  if row['event']!='frame':continue
  name=row['stage']
  if name.startswith(('crown-','shape-','tips-','brow-','matte-','luster-','fall-')) or name=='shoulder-check':
   shots[name]=row['n']
 for name,n in shots.items():shutil.copyfile(body/'groom'/f'{n:04d}.jpg',out/(name+'.jpg'))
 (out/'groom-stills.json').write_text(json.dumps(shots,indent=2)+'\n')
 shots={}
 for row in map(json.loads,(out/'drape-run.jsonl').read_bytes().splitlines()):
   if row['event']=='frame' and row['local_frame'] in [0,19,28,71]:
    name=row['stage'].replace('fall-','drape-')+'-'+str(row['local_frame'])
    shots[name]=row['n']
    shutil.copyfile(body/'drape'/('%04d.jpg'%row['n']),out/(name+'.jpg'))
 (out/'drape-stills.json').write_text(json.dumps(shots,indent=2)+'\n')
 encode('drape.mp4',['drape'])
 encode('groom.mp4',['groom'])
if part!='hair':
 encode('thigh.mp4',['thigh'])
 encode(version+'.mp4',['full','restore'])
if part!='body':checksums()
