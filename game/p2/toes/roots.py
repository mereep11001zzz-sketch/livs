"""Quantify attachment changes against a verified P2.36 bake."""
import csv,json,hashlib,sys
import numpy as np
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def read(base,version,name):
 buf=(base/name).read_bytes()
 info=json.loads((root/'dist'/('LIVS-P2.'+version+'-Win64.json')).read_bytes())['baked'][name]
 assert len(buf)==info['bytes'] and hashlib.sha256(buf).hexdigest()==info['sha256']
 return np.frombuffer(buf,'<f').reshape(-1,3)
def compare(old,new,out):
 with out.open('w',newline='')as f:
  rows=csv.writer(f)
  rows.writerow(['style','near_max','far_changed','far_max','far_p95'])
  for s in 'MF':
   for i in '123':
    n=s+i+'.bin'
    d=np.linalg.norm(read(new,'37',n)-read(old,'36',n),axis=1)*1000
    assert len(d)==720*18
    near,far=d[:-720],d[-720:]
    assert near.max()==0
    rows.writerow([n,near.max(),int((far>0).sum()),round(float(far.max()),6),round(float(np.percentile(far,95)),6)])
if __name__=='__main__':compare(*map(Path,sys.argv[-3:]))
