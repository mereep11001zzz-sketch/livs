"""Check independent world-space collisions and ground height on mixed body profiles."""
from pathlib import Path
import sys,csv,json,numpy as np
sys.path.insert(0,str(Path(__file__).parent))
from metrics import parts,intersections
stage,src,dest=map(Path,sys.argv[-3:])
events=list(map(json.loads,(src/'events.jsonl').read_bytes().splitlines()))
with dest.open('w',newline='') as out:
 writer=csv.writer(out)
 writer.writerow('sex lod profile step phase floor_mm sole0 sole1 pairs first_xyz hits held'.split())
 for sex in 'MF':
  _,layers=parts(stage/(sex+'.bin'))
  for lod in range(2):
   base,t,*_=layers[lod]
   with (src/(sex+str(lod)+'.raw')).open('rb') as f:
    for e in events:
     if e['sex']!=sex or e['lod']!=lod:continue
     p=np.frombuffer(f.read(12*len(base)),'<f').reshape(-1,3).astype(float)*1000
     writer.writerow([sex,lod,e['profile'],e['step'],e['phase'],round(float(p[:,1].min()),5),*[round(x*1000,5) for x in e['sole']],*intersections(p,t),e.get('hits',0),int(e.get('held',0))])
    assert not f.read(1)
   print(sex,lod)
   out.flush()
