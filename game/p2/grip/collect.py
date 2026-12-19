from pathlib import Path
import shutil,sys,json,itertools,subprocess,hashlib
root=Path(__file__).resolve().parents[1]
out=root/'evidence/face14'
runs=Path(sys.argv[1])
for s in ['face','groom','pinch','full','restore','bench']:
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
head=[r for r in map(json.loads,(out/'groom-run.jsonl').read_bytes().splitlines()) if r['event']=='frame']
g={}
for title,rows in itertools.groupby(head,key=lambda r:r['stage']):
 group=list(rows)
 if title.startswith(('optic-','reverse-')):continue
 if title.startswith('swing-'):
  if not title.startswith('swing-2-0-') and title[-1]!='0':continue
  selected=[group[n] for n in [9,18,28,41,71]]
 else:selected=[group[-1]]
 for r in selected:
  name='h%04d'%r['n']
  g[name]=r['n']
  shutil.copyfile(runs/'groom'/(name[1:]+'.jpg'),out/(name+'.jpg'))
(out/'hair-stills.json').write_text(json.dumps(g,indent=2)+'\n')
subprocess.run([sys.executable,str(root/'groom/optics.py'),str(runs/'groom'),str(out)],check=True)
fr=[r for r in map(json.loads,(out/'face-run.jsonl').read_bytes().splitlines()) if r['event']=='frame']
faces={}
for title,group in itertools.groupby(fr,key=lambda r:r['stage']):
 rows=list(group)
 if title.startswith('edit-'):continue
 if title.endswith('blink') or title.endswith('both'):
  selected=[rows[n]for n in (1,6,10,14)]
 elif title.endswith('angle'):
  selected=[rows[n]for n in (7,15)]
 else:selected=[rows[-1]]
 if title.startswith('face-') and not title.startswith('face-0-0-') and not title.endswith(('both','return','rest','open')):continue
 for r in selected:
  name='f%04d'%r['n']
  faces[name]=r['n']
  shutil.copyfile(runs/'face'/(name[1:]+'.jpg'),out/(name+'.jpg'))
(out/'face-stills.json').write_text(json.dumps(faces,indent=2)+'\n')
# Hair comparison and general regressions use independent zero-based frame numbers.
def encode(output,sets):
 cmd=[sys.argv[2],'-v','error','-n']
 for s in sets:cmd+=['-framerate','30','-i',str(runs/s/'%04d.jpg')]
 filt=''.join('[%d:v]'%j for j in range(len(sets)))+'concat=n=%d:v=1:a=0[out]'%len(sets)
 subprocess.run(cmd+['-filter_complex',filt,'-map','[out]','-an','-pix_fmt','yuv420p','-c:v','libx264','-threads','4','-crf','19','-movflags','+faststart',str(out/output)],check=True)
encode('face.mp4',['face'])
encode('hair.mp4',['groom'])
encode('P2.14.mp4',['pinch','full','restore'])
(out/'media.sha256').write_text(''.join(f'{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(out).as_posix()}\n' for f in sorted(out.rglob('*')) if f.suffix in ['.jpg','.png','.mp4','.json','.jsonl','.txt','.csv']))
