"""Collect Win64 right forearm controls without duplicating the shipped archive."""
from pathlib import Path
import shutil,sys,json,subprocess,hashlib
root=Path(__file__).resolve().parents[1]
out=root/'evidence/limb33'
runs=Path(sys.argv[1])
suites={'initial':Path(sys.argv[3]),'extremities':runs/'extremities','restore':runs/'restore'}
for label,p in suites.items():
 for n in ['run.jsonl','result.json']:shutil.copyfile(p/n,out/(label+'-'+n))
shutil.copyfile(suites['initial']/'initial.json',out/'first.json')
shutil.copyfile(runs/'p2-person.json',out/'edited.json')
assert (runs/'initial/initial.json').read_bytes()==(out/'first.json').read_bytes()
for f in ['run.jsonl','result.json','0017.jpg','0040.jpg']:
 shutil.copyfile(runs/'initial'/f,out/('burst-'+f))
shots={}
offset=0
for label,p in suites.items():
 frames=[r for r in map(json.loads,(p/'run.jsonl').read_bytes().splitlines()) if r['event']=='frame']
 for r in frames:
  name=label+'-'+r['stage']
  if label!='extremities' or name.startswith(('extremities-MX','extremities-FX','extremities-lod')) or r['stage'] in ['saved','Digits-min','Digits-max','web']:shots[name]=r['n']+offset
 for name,n in shots.items():
  if n>=offset:shutil.copyfile(p/f'{n-offset:04d}.jpg',out/(name+'.jpg'))
 offset+=len(frames)
(out/'stills.json').write_text(json.dumps(shots,indent=2)+'\n')
def encode(output,sets):
 cmd=[sys.argv[2],'-v','error','-n']
 for s in sets:cmd+=['-framerate','30','-i',str(suites[s]/'%04d.jpg')]
 filt=''.join('[%d:v]'%j for j in range(len(sets)))+'concat=n=%d:v=1:a=0[out]'%len(sets)
 subprocess.run(cmd+['-filter_complex',filt,'-map','[out]','-an','-pix_fmt','yuv420p','-c:v','libx264','-threads','4','-crf','19','-movflags','+faststart',str(out/output)],check=True)
encode('limb.mp4',list(suites))
(out/'media.sha256').write_text(''.join(f'{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(out).as_posix()}\n' for f in sorted(out.rglob('*')) if f.suffix in ['.jpg','.npz','.png','.mp4','.json','.jsonl','.txt','.csv']))
