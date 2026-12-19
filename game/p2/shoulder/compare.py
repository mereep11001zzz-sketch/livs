"""Compare calibration-frame skin edge lengths before and after shoulder fitting."""
import json,sys,csv
from pathlib import Path
def samples(p):
 return {(tag,lod,state):metrics for tag,lod,state,mat,x,y,metrics in map(json.loads,p.read_bytes().splitlines())}
old,new,dst=map(Path,sys.argv[-3:])
a,b=samples(old),samples(new)
assert a.keys()==b.keys()
with dst.open('w',newline='')as f:
 out=csv.writer(f)
 out.writerow('sex lod pose edges before_min before_p05 before_p95 before_max after_min after_p05 after_p95 after_max'.split())
 for k in a:
  assert a[k][0]==b[k][0]
  out.writerow([*k,a[k][0],*[round(z,6)for z in a[k][1:]+b[k][1:]]])
