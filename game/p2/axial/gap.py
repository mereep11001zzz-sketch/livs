"""Minimum sampled clearance from C1 vertices to the skull triangle surface."""
import sys,json,csv,bpy,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'thigh'))
from intersections import load,topo,surface
root,out=map(Path,sys.argv[sys.argv.index('--')+1:])
cache={}
with out.open('w',newline='') as f:
 w=csv.writer(f)
 w.writerow('sample c1_vertex nearest_head_face gap_mm crossings'.split())
 for row in map(json.loads,(root/'models.jsonl').read_bytes().splitlines()):
  tag=row['rig']
  if tag not in cache:
   layout=json.loads(bpy.data.objects['Structure'+tag[0]]['axial'])
   lo,hi=layout['C1']
   t=topo(root,tag)[1]
   cache[tag]=lo,hi,t[t[:,0]<1946],t[(t[:,0]>=lo)&(t[:,0]<hi)]
  lo,hi,head,atlas=cache[tag]
  b=load(root,row['stem'])[1][1]
  skull=surface(b,head)
  gap,v,ix=min((dist*1000,j,i) for j in range(lo,hi) for _,_,i,dist in [skull.find_nearest(b[j].tolist())])
  w.writerow([row['stem'],v,ix,round(gap,5),len(skull.overlap(surface(b,atlas)))])
