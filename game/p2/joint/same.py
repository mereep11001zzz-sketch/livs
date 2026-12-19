"""Invariance of the serialized skin, bone pivots and grip across elbow edits."""
from pathlib import Path
import json,hashlib,sys,struct
def surface(f):
 with f.open("rb") as stream:
  def read():return stream.read(struct.unpack("<I",stream.read(4))[0])
  meta=json.loads(read())
  items=[]
  for i in range(2):
   digest=hashlib.sha256()
   for _ in range(5):digest.update(read())
   keys=read();digest.update(keys)
   for name in json.loads(keys):
    digest.update(read());digest.update(read())
   items.append(digest.hexdigest())
  return meta,items
for tag in 'MF':
 x,y=[surface(Path(p)/(tag+'.bin')) for p in sys.argv[-2:]]
 assert x==y
 print(tag,'matched metadata, near and far skin arrays',*x[1])
