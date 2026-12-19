from pathlib import Path
import json,hashlib,shutil,itertools,subprocess,sys,csv
runs,out=map(Path,sys.argv[1:3])
ff=sys.argv[3]
out.mkdir(exist_ok=True)
views=out/'views';views.mkdir(exist_ok=True)
def events(s):return [json.loads(line) for line in (runs/s/'run.jsonl').read_bytes().splitlines()]
def shots(s):return [x for x in events(s) if x['event']=='frame']
frames=shots('full');restart=shots('restore')
stills={}
for s in ['full','restore','bench']:
 for n in ['run.jsonl','result.json']:shutil.copyfile(runs/s/n,out/(s+'-'+n))
shutil.copyfile(runs/'p2-person.json',out/'saved.json')
shutil.copyfile(runs/'bench/os.json',out/'os.json')
for v in sorted((runs/'bench').glob('*.jpg')):shutil.copyfile(v,views/('bench-'+v.name))
def still(name,r,s='full'):
 n=r['n']
 stills[name]=n+(len(frames) if s=='restore' else 0)
 shutil.copyfile(runs/s/f'{n:04d}.jpg',views/(name+'.jpg'))
for stage,rr in itertools.groupby(frames,key=lambda r:r['stage']):
 a=list(rr)
 if stage.startswith('motion-'):
  stage+='-'+str(a[-1]['n'])
 if stage in ('reach','carry','release'):
  cfg=a[-1]['config'];k=cfg['selected']
  stage='MF'[k]+str(a[-1]['models'][k]['lod'])+'-'+stage
 if stage in ['Ear','Jaw']:stage='shape-'+stage
 if stage=='blink':
  still('closing-eye',a[2]);still('opening-eye',a[10]);still(stage,max(a,key=lambda r:r['blink']))
 elif stage=='saved':still(stage,a[0])
 elif stage=='turn':still(stage,a[len(a)//2])
 else:still(stage.replace('/','-'),a[-1])
for n,name in [(146,'walking'),(187,'crouch'),(241,'twist'),(1102,'braking')]:
 still(name,frames[n])
still('restored',restart[5],'restore')
with (out/'grasp.csv').open('w',newline='') as f:
 w=csv.writer(f)
 w.writerow(['frame','model','lod','phase','state','thumb_mm','other_mm','palm_mm','crossing_triangles','prop_x','prop_y','prop_z'])
 for r in frames:
  if not r['contact']:continue
  i=r['config']['selected'];g,c=r['contact']
  w.writerow([r['n'],'MF'[i],r['models'][i]['lod'],r['stage'],r['grip'],*[round(x*1000,5) if x<1 else '' for x in g],c,*r['piece']])
movie=out/'P2.mp4'
args=[ff,'-loglevel','error','-n']
for s in ['full','restore']:args+=['-framerate','30','-i',str(runs/s/'%04d.jpg')]
subprocess.run(args+['-filter_complex','[0:v][1:v]concat=n=2:v=1:a=0[out]','-map','[out]','-an','-pix_fmt','yuv420p','-c:v','libx264','-threads','4','-crf','16','-movflags','+faststart',str(movie)],check=True)
(out/'frames.json').write_text(json.dumps(dict(full=len(frames),restart=len(restart),stills=stills),indent=2))
print('frames',len(frames),len(restart),'images',len(stills),'video',movie.stat().st_size,hashlib.sha256(movie.read_bytes()).hexdigest())
