"""Intersect skinned triangles for the arm groups after the final pose."""
import sys,csv,json,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from inspect_mesh import test,index,parts
stage,src=map(Path,sys.argv[-2:])
records=list(map(json.loads,(src/'motion.jsonl').read_bytes().splitlines()))
with (src/'motion.csv').open('w',newline='') as dst:
 out=csv.writer(dst)
 out.writerow(['tag','lod','shape','state','bone','muscle','support','bb','mm','ss','mb','sb','sm','worst'])
 for tag in 'MF':
  meta,layers=parts(stage/(tag+'.bin'))
  info=index(meta,layers)
  with (src/(tag+'.pose')).open('rb') as f:
   for sex,lod,opts,state in records:
    if sex!=tag:continue
    vs=[None]*5
    for i in (lod,2,3,4):
     vs[i]=np.frombuffer(f.read(len(layers[i][0])*12),'<f').reshape(-1,3).astype(float)*1000
    counts=test(vs,info,layers,lod)
    keys=[(2,0),(3,0),(4,0),(2,2),(3,3),(4,4),(3,2),(4,2),(4,3)]
    worst=max([(n,name) for k in keys[:3] for name,n in counts[k].items()],default=(0,''))
    out.writerow([sex,lod,'max' if opts else 'rest',state,*[sum(counts[k].values()) for k in keys],worst[1]])
   assert not f.read(1)
