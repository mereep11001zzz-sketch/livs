from pathlib import Path
import shutil,sys,json,itertools,subprocess,hashlib
root=Path(__file__).resolve().parents[1]
allocation='--allocation' in sys.argv
if allocation:sys.argv.remove('--allocation')
dual='--origins' in sys.argv
if dual:sys.argv.remove('--origins')
split='--heads' in sys.argv
if split:sys.argv.remove('--heads')
loadpath='--load' in sys.argv
if loadpath:sys.argv.remove('--load')
insertion='--insertion' in sys.argv
if insertion:sys.argv.remove('--insertion')
insertion=insertion or loadpath
version='P2.57b' if allocation else 'P2.56c' if dual else 'P2.55d' if split else 'P2.54b' if loadpath else 'P2.53h' if insertion else 'P2.53d'
folder='allocation57' if allocation else 'humerus56' if dual else 'heads55' if split else 'load54' if loadpath else 'insertion53' if insertion else 'belly53'
out=root/'evidence'/folder
def checksums():
 (out/'media.sha256').write_text(''.join(f'{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(out).as_posix()}\n' for f in sorted(out.rglob('*')) if f.suffix in ['.jpg','.npz','.png','.mp4','.json','.jsonl','.txt','.csv']))
if '--hashes' in sys.argv:
 checksums()
 sys.exit(0)
runs=Path(sys.argv[1])
body=runs/'body'

suites={'bench':body/'bench','full':runs/'full','restore':runs/'restore','flexor':body/'flexor'}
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


events=[r for r in map(json.loads,(out/'flexor-run.jsonl').read_bytes().splitlines()) if r['event']=='frame']
shots={}
for stage,batch in itertools.groupby(events,key=lambda x:x['stage']):
    rig,profile,phase=stage.split('-')
    if profile=='0' or (profile in ['1','2','3','4','5','6'] and phase=='carry'):
        n=list(batch)[-1]['n']
        shots[stage]=n
        shutil.copyfile(suites['flexor']/(f'{n:04d}.jpg'),out/(stage+'.jpg'))
(out/'flexor-stills.json').write_text(json.dumps(shots,indent=2)+'\n')
encode('flexor.mp4',['flexor'])
encode(version+'.mp4',['full','restore'])
# Same order and speed as the full recording. Four complete baseline trials.
pieces=[]
with (out/'cuts.json').open('w') as stream:
    for rig in ['M0','M1','F0','F1']:
        ids=[r['n'] for r in events if r['stage'].startswith(rig+'-0-')]
        assert ids==list(range(ids[0],ids[-1]+1))
        pieces.append([ids[0],ids[-1]])
    json.dump(pieces,stream)
with subprocess.Popen([sys.argv[2],'-v','error','-n','-f','image2pipe','-framerate','30','-vcodec','mjpeg','-i','pipe:0','-an','-pix_fmt','yuv420p','-c:v','libx264','-crf','18','-threads','4','-movflags','+faststart',str(out/'short.mp4')],stdin=subprocess.PIPE) as proc:
    for lo,hi in pieces:
        for n in range(lo,hi+1):
            proc.stdin.write((suites['flexor']/f'{n:04d}.jpg').read_bytes())
    proc.stdin.close()
    if proc.wait():raise RuntimeError('clip encoder')
checksums()
