"""Collect original Win64 screenshots and per-stage deformed surface records."""
from pathlib import Path
import shutil,sys,json,itertools,subprocess,hashlib,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'thorax'))
from layers import parts
root=Path(__file__).resolve().parents[1]
out=root/'evidence/joint25'
runs=Path(sys.argv[1])
body=runs/'body'
bake=Path(sys.argv[3])
suites={'joint':body/'joint','bench':body/'bench','full':runs/'full','restore':runs/'restore'}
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
manifest=json.loads((root/'dist/LIVS-P2.25-Win64.json').read_bytes())
batch={}
shots={}
for sex in 'MF':
 f=bake/(sex+'.bin')
 assert hashlib.sha256(f.read_bytes()).hexdigest()==manifest['baked'][f.name]['sha256']
 meta,layers=parts(f)
 paths=meta['arm_paths']['Structure'][:3]
 start=paths[0][3]
 end=paths[-1][4]
 t=layers[2][1]
 batch[sex+'faces']=t[(t[:,0]>=start)&(t[:,0]<end)]-start
 batch[sex+'ranges']=np.array([[g[3]-start,g[4]-start] for g in paths])
joints=[]
for r in map(json.loads,(out/'joint-run.jsonl').read_bytes().splitlines()):
 if r['event']!='frame':continue
 n=r['n']
 assert len(joints)==n
 v=np.fromfile(body/'joint'/f'{n:04d}.joint','<f').reshape(-1,3)
 joints.append(v)
 shots[r['stage']]=n
batch['positions']=np.stack(joints)
np.savez_compressed(out/'joints.npz',**batch)
for name,n in shots.items():shutil.copyfile(body/'joint'/f'{n:04d}.jpg',out/(name+'.jpg'))
(out/'joint-stills.json').write_text(json.dumps(shots,indent=2)+'\n')
shutil.copyfile(suites['restore']/'0017.jpg',out/'restore.jpg')
def encode(output,sets):
 cmd=[sys.argv[2],'-v','error','-n']
 for s in sets:cmd+=['-framerate','30','-i',str(suites[s]/'%04d.jpg')]
 filt=''.join('[%d:v]'%j for j in range(len(sets)))+'concat=n=%d:v=1:a=0[out]'%len(sets)
 subprocess.run(cmd+['-filter_complex',filt,'-map','[out]','-an','-pix_fmt','yuv420p','-c:v','libx264','-threads','4','-crf','19','-movflags','+faststart',str(out/output)],check=True)
encode('joint.mp4',['joint'])
encode('P2.25.mp4',['full','restore'])
(out/'media.sha256').write_text(''.join(f'{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(out).as_posix()}\n' for f in sorted(out.rglob('*')) if f.suffix in ['.jpg','.npz','.png','.mp4','.json','.jsonl','.txt','.csv']))
