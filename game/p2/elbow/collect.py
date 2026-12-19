"""Collect original Win64 screenshots and per-stage deformed surface records."""
from pathlib import Path
import shutil,sys,json,itertools,subprocess,hashlib,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'thorax'))
from layers import parts
root=Path(__file__).resolve().parents[1]
out=root/'evidence/elbow23'
runs=Path(sys.argv[1])
body=runs/'body'
bake=Path(sys.argv[3])
suites={'wrist':body/'wrist','bench':body/'bench','full':runs/'full','restore':runs/'restore'}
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
index={}
patch={}
manifest=json.loads((root/'dist/LIVS-P2.23-Win64.json').read_bytes())
for sex in 'MF':
 f=bake/(sex+'.bin')
 assert hashlib.sha256(f.read_bytes()).hexdigest()==manifest['baked'][f.name]['sha256']
 meta,layers=parts(f)
 for i,(v,t,sh,b,w) in enumerate(layers[:2]):
  patch[sex+str(i)+'tri']=t
  patch[sex+str(i)+'rest']=v
  patch[sex+str(i)+'ids']=b
 patch[sex+'meta']=np.array(json.dumps(meta['bones']))
for row in map(json.loads,(out/'wrist-run.jsonl').read_bytes().splitlines()):
 if 'markers' not in row:continue
 n=row['n']
 index[row['stage']]=n
 shutil.copyfile(suites['wrist']/f'{n:04d}.jpg',out/(row['stage']+'.jpg'))
 m=row['models'][row['config']['selected']]
 sha=m['world_sha']
 raw=(suites['wrist']/(sha+'.raw')).read_bytes()
 assert hashlib.sha256(raw).hexdigest()==sha
 patch[sha]=np.frombuffer(raw,'<f').reshape(-1,3)
np.savez_compressed(out/'world.npz',**patch)
(out/'wrist-stills.json').write_text(json.dumps(index,indent=2)+'\n')
shutil.copyfile(suites['restore']/'0017.jpg',out/'restore.jpg')
def encode(output,sets):
 cmd=[sys.argv[2],'-v','error','-n']
 for s in sets:cmd+=['-framerate','30','-i',str(suites[s]/'%04d.jpg')]
 filt=''.join('[%d:v]'%j for j in range(len(sets)))+'concat=n=%d:v=1:a=0[out]'%len(sets)
 subprocess.run(cmd+['-filter_complex',filt,'-map','[out]','-an','-pix_fmt','yuv420p','-c:v','libx264','-threads','4','-crf','19','-movflags','+faststart',str(out/output)],check=True)
encode('wrist.mp4',['wrist'])
encode('P2.23.mp4',['full','restore'])
(out/'media.sha256').write_text(''.join(f'{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(out).as_posix()}\n' for f in sorted(out.rglob('*')) if f.suffix in ['.jpg','.npz','.png','.mp4','.json','.jsonl','.txt','.csv']))
