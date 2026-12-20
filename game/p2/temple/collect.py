from pathlib import Path
import shutil,sys,json,itertools,subprocess,hashlib
root=Path(__file__).resolve().parents[1]
lower='--lower' in sys.argv
if lower:sys.argv.remove('--lower')
version='P2.52d' if lower else 'P2.51d'
folder='lower52' if lower else 'temple51'


out=root/'evidence'/folder
def checksums():
 (out/'media.sha256').write_text(''.join(f'{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(out).as_posix()}\n' for f in sorted(out.rglob('*')) if f.suffix in ['.jpg','.npz','.png','.mp4','.json','.jsonl','.txt','.csv']))
if '--hashes' in sys.argv:
 checksums()
 sys.exit(0)
runs=Path(sys.argv[1])
body=runs/'body'

suites={'bench':body/'bench','full':runs/'full','restore':runs/'restore','groom':body/'groom','drape':body/'drape'}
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

shutil.copyfile(suites['restore']/'0017.jpg',out/'restore.jpg')
def encode(output,sets):
 cmd=[sys.argv[2],'-v','error','-n']
 for s in sets:cmd+=['-framerate','30','-i',str(suites[s]/'%04d.jpg')]
 filt=''.join('[%d:v]'%j for j in range(len(sets)))+'concat=n=%d:v=1:a=0[out]'%len(sets)
 subprocess.run(cmd+['-filter_complex',filt,'-map','[out]','-an','-pix_fmt','yuv420p','-c:v','libx264','-threads','4','-crf','19','-movflags','+faststart',str(out/output)],check=True)

def stills_for_hair():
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

stills_for_hair()
for name in ('drape','groom'):encode(name+'.mp4',[name])
encode(version+'.mp4',['full','restore'])
checksums()
