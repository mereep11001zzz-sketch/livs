"""Collect original Win64 screenshots and the saved profile."""
from pathlib import Path
import shutil,sys,json,itertools,subprocess,hashlib
root=Path(__file__).resolve().parents[1]
crease='--crease' in sys.argv
flex=crease or '--flex' in sys.argv
version='P2.40' if crease else 'P2.39' if flex else 'P2.38a'
out=root/'evidence'/('crease40' if crease else 'flex39' if flex else 'knee38')
runs=Path(sys.argv[1])
body=runs/'body'
suites={'knee':body/'knee','foot':runs/'leg/foot','reload':body/'restore','bench':runs/'perf/bench','full':runs/'full','restore':runs/'restore'}
for label,p in suites.items():
 for n in ['run.jsonl','result.json']:shutil.copyfile(p/n,out/(label+'-'+n))
shutil.copyfile(body/'p2-person.json',out/'edited.json')
shutil.copyfile(runs/'perf/bench/os.json',out/'os.json')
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
sys.path.insert(0,str(root/'framing'))
from edges import collect
for label,file in [('full','base')]:
 collect(suites[label],out/(file+'.csv'))
for r in frames:
 if r['stage']=='release':
  a=r['models'][r['config']['selected']]
  name=a['sex']+str(a['lod'])+'-release'
  stills[name]=r['n']
for title,n in stills.items():
 if title.endswith('-release'):shutil.copyfile(runs/'full'/f'{n:04d}.jpg',out/(title+'.jpg'))
(out/'stills.json').write_text(json.dumps(stills,indent=2)+'\n')
for label in ('restore','reload'):shutil.copyfile(suites[label]/'0017.jpg',out/(label+'.jpg'))
knees={}
for row in map(json.loads,(out/'knee-run.jsonl').read_bytes().splitlines()):
 if row['event']=='frame':knees['knee-'+row['stage']]=row['n']
for n in ((276,291,292,338,378,511) if flex else (276,291,292,338,511)):knees['motion-'+str(n)]=n
for key,n in knees.items():shutil.copyfile(body/'knee'/f'{n:04d}.jpg',out/(key+'.jpg'))
(out/'knee-stills.json').write_text(json.dumps(knees,indent=2)+'\n')
def encode(output,sets):
 cmd=[sys.argv[2],'-v','error','-n']
 for s in sets:cmd+=['-framerate','30','-i',str(suites[s]/'%04d.jpg')]
 filt=''.join('[%d:v]'%j for j in range(len(sets)))+'concat=n=%d:v=1:a=0[out]'%len(sets)
 subprocess.run(cmd+['-filter_complex',filt,'-map','[out]','-an','-pix_fmt','yuv420p','-c:v','libx264','-threads','4','-crf','19','-movflags','+faststart',str(out/output)],check=True)
encode('knee.mp4',['knee','reload'])
encode(version+'.mp4',['full','restore'])
(out/'media.sha256').write_text(''.join(f'{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(out).as_posix()}\n' for f in sorted(out.rglob('*')) if f.suffix in ['.jpg','.npz','.png','.mp4','.json','.jsonl','.txt','.csv']))
