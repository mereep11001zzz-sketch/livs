from pathlib import Path
import struct,json,numpy as np
def blob(f):return f.read(int.from_bytes(f.read(4),'little'))
def data(g,lod):
 with open(g,'rb') as f:
  meta=json.loads(blob(f))
  for _ in range(lod+1):
   p=np.frombuffer(blob(f),'<f').reshape(-1,3)
   for j in range(4):b=blob(f)
   t=np.frombuffer(b,'<i').reshape(-1,3)
   keys=json.loads(blob(f))
   for j in range(2*len(keys)):blob(f)
 return p,t

import sys,hashlib
def below(p,t):
 ids=np.cumsum(p[:,1]<1.37)-1
 q=p[p[:,1]<1.37]
 r=ids[t[(p[t,1]<1.37).all(1)]]
 return q,r
for s in ['M','F','MX','FX']:
 for lod in [0,1]:
  (a,t),(b,u)=(below(*data(Path(path)/(s+'.bin'),lod)) for path in sys.argv[1:])
  assert a.shape==b.shape and np.array_equal(t,u)
  diff=np.linalg.norm((a-b)*1000,axis=1)
  print(s,lod,'vertices',len(a),'triangles',len(t),'changed',sum(diff>0),'max mm',float(diff.max()))
  assert diff.max()<.001
