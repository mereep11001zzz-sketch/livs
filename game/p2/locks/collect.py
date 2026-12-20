"""Collect original Win64 screenshots and the saved profile."""
from pathlib import Path
import shutil,sys,json,itertools,subprocess,hashlib
root=Path(__file__).resolve().parents[1]
drape='--drape' in sys.argv
if drape:sys.argv.remove('--drape')
strips=drape or '--strips' in sys.argv
if '--strips' in sys.argv:sys.argv.remove('--strips')
fibers=strips or '--fibers' in sys.argv
if '--fibers' in sys.argv:sys.argv.remove('--fibers')
current=fibers or '--coverage' in sys.argv
if '--coverage' in sys.argv:sys.argv.remove('--coverage')
version='P2.45' if drape else 'P2.44' if strips else 'P2.43' if fibers else 'P2.31' if current else 'P2.30'
folder='drape45' if drape else 'strip44' if strips else 'fibers43' if fibers else 'coverage31' if current else 'locks30'
out=root/'evidence'/folder
runs=Path(sys.argv[1])
body=runs/'body'
suites={'groom':body/'groom','bench':body/'bench','full':runs/'full','restore':runs/'restore'}
if drape:suites['drape']=body/'drape'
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
for row in map(json.loads,(out/'groom-run.jsonl').read_bytes().splitlines()):
 if row['event']!='frame':continue
 name=row['stage']
 if name.startswith(('crown-','shape-','tips-','brow-','matte-','luster-','fall-')) or name=='shoulder-check':
  shots[name]=row['n']
for name,n in shots.items():shutil.copyfile(body/'groom'/f'{n:04d}.jpg',out/(name+'.jpg'))
(out/'groom-stills.json').write_text(json.dumps(shots,indent=2)+'\n')
shutil.copyfile(suites['restore']/'0017.jpg',out/'restore.jpg')
def encode(output,sets):
 cmd=[sys.argv[2],'-v','error','-n']
 for s in sets:cmd+=['-framerate','30','-i',str(suites[s]/'%04d.jpg')]
 filt=''.join('[%d:v]'%j for j in range(len(sets)))+'concat=n=%d:v=1:a=0[out]'%len(sets)
 subprocess.run(cmd+['-filter_complex',filt,'-map','[out]','-an','-pix_fmt','yuv420p','-c:v','libx264','-threads','4','-crf','19','-movflags','+faststart',str(out/output)],check=True)
if drape:
 shots={}
 for row in map(json.loads,(out/'drape-run.jsonl').read_bytes().splitlines()):
  if row['event']=='frame' and row['local_frame'] in [0,19,28,71]:
   name=row['stage'].replace('fall-','drape-')+'-'+str(row['local_frame'])
   shots[name]=row['n']
   shutil.copyfile(body/'drape'/('%04d.jpg'%row['n']),out/(name+'.jpg'))
 (out/'drape-stills.json').write_text(json.dumps(shots,indent=2)+'\n')
 encode('drape.mp4',['drape'])
encode('groom.mp4',['groom'])
encode(version+'.mp4',['full','restore'])
(out/'media.sha256').write_text(''.join(f'{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(out).as_posix()}\n' for f in sorted(out.rglob('*')) if f.suffix in ['.jpg','.npz','.png','.mp4','.json','.jsonl','.txt','.csv']))
