"""Report the older supratibial patella proxies outside the toe test volume."""
from pathlib import Path
import csv,sys,numpy as np
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'src'),str(root/'foot')]
from inspect_foot import parts,tree,sculpt
from pinch import comps

def measure(stage,out):
 with out.open('w',newline='')as f:
  rows=csv.writer(f);rows.writerow(['subject','side','lod','start','end_inclusive','y_min','y_max','pairs'])
  for s in 'MF':
   meta,layers=parts(stage/(s+'.bin'))
   v,t,keys,ix,w=layers[2]
   for d in 'LR':
    j=[x[0]for x in meta['bones']].index('Shin'+d)
    cap,=[p for p in comps(ix[:,0]==j,t) if v[p,1].min()>400 and v[p,2].min()>40]
    bone=tree(v,t[np.isin(t,cap).all(1)])
    for lod in [0,1]:
     skin=tree(sculpt(layers[lod],{}),layers[lod][1])
     rows.writerow([s,d,lod,min(cap),max(cap),round(v[cap,1].min(),3),round(v[cap,1].max(),3),len(bone.overlap(skin))])
if __name__=='__main__':measure(*map(Path,sys.argv[-2:]))
