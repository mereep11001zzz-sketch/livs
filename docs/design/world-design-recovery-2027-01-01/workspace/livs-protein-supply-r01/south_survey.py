from pathlib import Path
import numpy as np,csv,math
p=Path(__file__).resolve().parent;s=p.parent/'livs-minashiro-south-r02'
r=list(csv.DictReader(open(s/'island-drainage-design.tsv'),delimiter='\t'));w=np.load(p/'water-resource-survey-partition.npz')['marine_candidate'];names=sorted({x['island'] for x in r});H,W=w.shape;area=4*math.pi*1250**2/(H*W)
assigned=np.zeros_like(w,dtype=np.int8);front={}
for a in r:front[int(a['cell'])]=names.index(a['island'])+1
for step in range(8):
 nxt={}
 for u,i in sorted(front.items(),key=lambda v:(v[1],v[0])):
  y,x=divmod(u,W)
  for v in ((y-1)*W+x,(y+1)*W+x,y*W+(x+1)%W,y*W+(x-1)%W):
   if 0<=v<H*W and w.flat[v]==8 and not assigned.flat[v]:nxt.setdefault(v,i)
 for v,i in nxt.items():assigned.flat[v]=i
 front=nxt
out=[]
for i,n in enumerate(names,1):out.append(dict(island=n,assigned_shallow_survey_cells=int((assigned==i).sum()),area_km2=round(float((assigned==i).sum()*area),6),within_N08_water_survey=True,extra_catch_credited_kg=0,actual_reef_or_stock=False))
with open(p/'N08-south-local-water-survey.tsv','w') as f:
 q=csv.DictWriter(f,fieldnames=list(out[0]),delimiter='\t',lineterminator='\n');q.writeheader();q.writerows(out)
print(out)
