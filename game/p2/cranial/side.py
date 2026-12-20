"""Screen-space diagnostic for the opening between front and rear locks.
This mask may also include brows or deep skin shadow. Not a collision test.
"""
from pathlib import Path
import csv,json,sys
import numpy as np
from PIL import Image
ev=Path(sys.argv[1])
runs={q['stage']:q for q in map(json.loads,(ev/'groom-run.jsonl').read_bytes().splitlines()) if q['event']=='frame'}
def runs_at(row):
 d=np.diff(np.r_[0,row.astype(int),0])
 return [(i,j) for i,j in zip(np.where(d==1)[0],np.where(d==-1)[0]) if j-i>=4]
def stats(mask,start,end):
 gaps=[]
 for row in mask[start:end]:
  blocks=runs_at(row)
  if len(blocks)<2:continue
  gaps.append(max(b-c for (_,c),(b,_) in zip(blocks,blocks[1:])))
 return [len(gaps),round(float(np.median(gaps)),2) if gaps else '',max(gaps) if gaps else '']
rows=[]
for style in (2,3):
 for lod in (0,1):
  name=f'shape-{style}-{lod}-1.56'
  frame=runs[name]
  assert abs(frame['config']['orbit']-1.48)<1e-6 and all(m['lod']==lod for m in frame['models'])
  assert frame['config']['hair']==[style,style] and frame['config']['models']==[{},{}]
  with Image.open(ev/(name+'.jpg')) as image:
   assert image.size==(1152,648)
   r,g,b=np.asarray(image.convert('RGB'),np.int16).transpose(2,0,1)
  mask=(r>b+5)&(r>g+3)&(r<165)&(g<126)&(b<112)
  for side,x in [('M',96),('F',526)]:
   for lo,hi in [(280,360),(390,475)]:
    rows.append([style,lod,side,frame['n'],x,x+280,lo,hi,*stats(mask[:,x:x+280],lo,hi)])
p=ev/'side.csv'
if '--collect' in sys.argv:
 with p.open('w',newline='') as f:
  w=csv.writer(f)
  w.writerow('style lod rig frame x0 x1 y0 y1 rows_with_pair median_gap_px max_gap_px'.split())
  w.writerows(rows)
assert list(csv.reader(p.open()))[1:]==[[str(v) for v in row] for row in rows]
for r in rows:print(*r)
