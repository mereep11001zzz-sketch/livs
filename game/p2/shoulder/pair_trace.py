"""Line up the 25 approach/transport/release samples per adult and LOD."""
from pathlib import Path
import sys,csv,json
old,new,dest=map(Path,sys.argv[-3:])
def read(path):
 return {tuple(x[:4]):x[-1] for x in map(json.loads,path.read_bytes().splitlines())}
a,b=read(old),read(new)
assert a.keys()==b.keys() and len(a)==300
with dest.open('w',newline='') as out:
 w=csv.writer(out)
 w.writerow('tag lod phase step edges old_p05 old_p95 new_p05 new_p95'.split())
 for k in a:
  assert a[k][0]==b[k][0]
  w.writerow([*k,b[k][0],*a[k][2:4],*b[k][2:4]])
