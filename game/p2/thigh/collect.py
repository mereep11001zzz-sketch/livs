"""Collect original Win64 screenshots and the saved profile."""
from pathlib import Path
import shutil,sys,json,itertools,subprocess,hashlib
root=Path(__file__).resolve().parents[1]
hip="--hip" in sys.argv
if hip:sys.argv.remove("--hip")
pelvis=hip or "--pelvis" in sys.argv
if '--pelvis' in sys.argv:sys.argv.remove("--pelvis")
version="P2.48a" if hip else "P2.47" if pelvis else "P2.46"
folder="hip48a" if hip else "pelvis47" if pelvis else "thigh46"
out=root/'evidence'/folder
runs=Path(sys.argv[1])
body=runs/'body'
suites={'thigh':body/'thigh','bench':body/'bench','full':runs/'full','restore':runs/'restore'}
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
encode('thigh.mp4',['thigh'])
encode(version+'.mp4',['full','restore'])
(out/'media.sha256').write_text(''.join(f'{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(out).as_posix()}\n' for f in sorted(out.rglob('*')) if f.suffix in ['.jpg','.npz','.png','.mp4','.json','.jsonl','.txt','.csv']))
