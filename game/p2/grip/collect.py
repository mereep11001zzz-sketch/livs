"""Select actual JPEGs from the four Win64 processes and encode a silent frame-accurate clip."""
from pathlib import Path
import shutil,sys,json,itertools,subprocess,hashlib
root=Path(__file__).resolve().parents[1]
out=root/'evidence/grip11'
runs=Path(sys.argv[1])
for s in ['pinch','full','restore','bench']:
 for n in ['run.jsonl','result.json']:shutil.copyfile(runs/s/n,out/(s+'-'+n))
shutil.copyfile(runs/'bench/os.json',out/'os.json')
shutil.copyfile(runs/'p2-person.json',out/'saved.json')
for n in [38,73,142,236,515,550,619,713]:
 shutil.copyfile(runs/'pinch'/f'{n:04d}.jpg',out/f'{n:04d}.jpg')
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
subprocess.run([sys.argv[2],'-v','error','-n','-framerate','30','-i',str(runs/'pinch/%04d.jpg'),'-framerate','30','-i',str(runs/'full/%04d.jpg'),'-framerate','30','-i',str(runs/'restore/%04d.jpg'),'-filter_complex','[0:v][1:v][2:v]concat=n=3:v=1:a=0[out]','-map','[out]','-an','-pix_fmt','yuv420p','-c:v','libx264','-threads','4','-crf','16','-movflags','+faststart',str(out/'P2.11.mp4')],check=True)
(out/'media.sha256').write_text(''.join(f'{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.name}\n' for f in sorted(out.iterdir()) if f.suffix in ['.jpg','.png','.mp4','.json','.jsonl','.txt']))
