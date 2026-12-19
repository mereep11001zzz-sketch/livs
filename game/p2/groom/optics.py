"""Measure within-shot shimmer and coverage proxies on lossless Win64 frames."""
from pathlib import Path
from PIL import Image
import itertools,json,numpy as np,sys,csv,hashlib
root=Path(sys.argv[1])
out=Path(sys.argv[2])
frames=[r for r in map(json.loads,(root/'run.jsonl').read_bytes().splitlines()) if r['event']=='frame']
reversed_frames={r['stage'].replace('reverse-','optic-'):r for r in frames if r['stage'].startswith('reverse-')}
series={}
sha=[]
for title,g in itertools.groupby(frames,key=lambda r:r['stage']):
 if not title.startswith('optic-'):continue
 _,style,lod,mode=title.split('-')
 a=list(g)
 assert len(a)==16 and all(abs(r['config']['orbit']+.024-.003*j)<.00001 for j,r in enumerate(a))
 assert all(r['config']['alpha']==int(mode) and r['config']['hair']==[int(style)]*2 and r['config']['models']==[{},{}] for r in a)
 series[style,lod,mode]=a
modes=sorted({k[2] for k in series})
assert len(series)==6*len(modes) and modes[:3]==list("012")
(out/'frames').mkdir(exist_ok=True)
def extract(series):
 y=[];warm=[]
 for frame in series:
  file=root/('%04d.png'%frame['n'])
  sha.append(hashlib.sha256(file.read_bytes()).hexdigest()+'  '+file.name)
  with Image.open(file) as im:
   assert im.size==(1152,648)
   rgb=np.asarray(im)[:,:,:3].astype(np.int16)[62:628,8:876]
  r,g,b=rgb.transpose(2,0,1)
  warm.append((r>b+5)&(r>g+3)&(r<165)&(g<126)&(b<112))
  y.append((54*r+183*g.astype(np.int32)+19*b)>>8)
 return np.array(y,np.int16),np.array(warm)
with (out/'optics.csv').open('w',newline='') as f:
 w=csv.writer(f)
 w.writerow('style,lod,mode,first,last,avg_warm_pixels,mean_abs_d2,pct_over_24,vs_union_missing_pct,tip_band_pixels,reversed_mae,reversed_pct_over_12,absent_pct'.split(','))
 for style,lod in itertools.product('123','01'):
  group=[extract(series[style,lod,i]) for i in modes]
  region=np.logical_or.reduce([warm for y,warm in group[:3]])
  for mode,(y,warm) in enumerate(group):
   import shutil
   for sample in [8]:
    n=series[style,lod,str(mode)][sample]['n']
    shutil.copyfile(root/f'{n:04d}.png',out/'frames'/f'{n:04d}.png')
   # Absolute second temporal difference, sampled along the same subpixel yaw sweep.
   d2=np.abs(np.diff(y,n=2,axis=0))[region[1:-1]]
   count=len(d2)
   r=series[style,lod,str(mode)]
   other=reversed_frames[r[8]['stage']]
   assert other['config']==r[8]['config'] and abs(other['models'][0]['swing']-r[8]['models'][0]['swing'])<.0001
   other_y,other_warm=extract([other])
   shutil.copyfile(root/('%04d.png'%other['n']),out/'frames'/('%04d.png'%other['n']))
   err=np.abs(y[8]-other_y[0])[region[8]|other_warm[0]]
   w.writerow([style,lod,mode,r[0]['n'],r[-1]['n'],round(warm.sum()/16,1),round(d2.mean(),4),round(100*np.sum(d2>24)/count,4),round(100*(1-warm.sum()/region.sum()),4),round(warm[:,366:].sum()/16,2),round(err.mean(),4),round(100*np.mean(err>12),4),round(100*np.sum(region & ~warm)/region.sum(),4)])
(out/'png.sha256').write_text('\n'.join(sha)+'\n')
