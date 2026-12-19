"""Independent world skin tests on sampled reach, carry and rejected grips."""
import sys,csv,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'measure'))
from metrics import parts,intersections
stage,src,dest=map(Path,sys.argv[-3:])
steps=sorted(set(range(0,75,5))|{16,18,19,21,22,23,24,43,48,49,74})
with dest.open('w',newline='') as out:
 writer=csv.writer(out)
 writer.writerow('model lod profile step floor_mm pairs first_xyz'.split())
 for tag in 'MF':
  _,layers=parts(stage/(tag+'.bin'))
  for lod in range(2):
   base,t,*_=layers[lod]
   for profile in range(9):
    with (src/(tag+str(lod)+'-'+str(profile)+'.raw')).open('rb') as f:
     for step in steps:
      v=np.frombuffer(f.read(12*len(base)),'<f').reshape(-1,3).astype(float)*1000
      writer.writerow([tag,lod,profile,step,round(float(v[:,1].min()),6),*intersections(v,t)])
     assert not f.read(1)
   print(tag,lod)
   out.flush()
