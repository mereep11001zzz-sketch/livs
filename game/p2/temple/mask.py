"""TM3. Fixed windows remain measurable even when adjacent locks merge on screen."""
from pathlib import Path
import csv,json,sys,io
from PIL import Image
import numpy as np
if not __debug__:raise RuntimeError("enable assertions")
lower='--lower' in sys.argv
if lower:sys.argv.remove('--lower')
current='lower52' if lower else 'temple51'
prior='temple51' if lower else 'cranial50'
ev=Path(__file__).resolve().parents[1]/'evidence'
def capture(folder):
    path=ev/folder
    index=json.loads((path/'groom-stills.json').read_bytes())
    frames=[r for r in map(json.loads,(path/'groom-run.jsonl').read_bytes().splitlines()) if r['event']=='frame']
    for style in (2,3):
        for lod in range(2):
            tag=f'shape-{style}-{lod}-1.56'
            frame=frames[index[tag]]
            assert frame['stage']==tag and frame['config']['hair']==[style]*2
            assert all(m['lod']==lod for m in frame['models'])
            with Image.open(path/(tag+'.jpg')) as im:
                assert im.size==(1152,648)
                r,g,b=np.asarray(im.convert('RGB'),np.int16).transpose(2,0,1)
            mask=(r>b+5)&(r>g+3)&(r<165)&(g<126)&(b<112)
            for sex,x in [('M',200),('F',630)]:
                for y,z in [(280,360),(390,475)]:
                    window=mask[y:z,x:x+75]
                    yield (style,lod,sex,x,x+75,y,z),frame,window
result=io.StringIO()
writer=csv.writer(result,lineterminator='\n')
writer.writerow('style lod rig x0 x1 y0 y1 frame old_pct new_pct difference_pp'.split())
for old,new in zip(capture(prior),capture(current),strict=True):
    key,f,a=old
    k,g,b=new
    assert k==key and f['n']==g['n']
    for p in ('config','span','turn','pose','blink'):assert f[p]==g[p],p
    writer.writerow([*key,f['n'],*[round(float(v)*100,3) for v in (a.mean(),b.mean(),b.mean()-a.mean())]])
out=ev/current/'mask.csv'
if '--collect' in sys.argv:out.write_bytes(result.getvalue().encode())
assert out.read_text()==result.getvalue()
print(result.getvalue())
