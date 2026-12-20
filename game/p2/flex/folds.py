"""Independent adjacent-face check on all headless knee samples (mm)."""
from pathlib import Path
import csv,json,sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from measure import Knee,normal

def topology(b,lod,side):
 ids,t=b.skin[lod]
 v=b.layers[lod][0][ids]-b.bind['Shin'+side]
 dist=np.linalg.norm(v[t].mean(1),axis=1)
 t=t[dist<140]
 d=np.linalg.norm(v[t].mean(1),axis=1)
 groups={}
 links=[]
 for j,(a,c,h)in enumerate(t):
  for u,w in ((a,c),(c,h),(h,a)):
   assert (u,w)not in groups
   if (w,u)in groups:links.append((groups[w,u],j,u,w))
   groups[u,w]=j
 i,j,u,w=np.array(links).T
 origin=0.5*(v[u]+v[w])
 return t,i,j,(d[i]<95)&(d[j]<95),ids[u],ids[w],origin

def scan(stage,folder,out):
 actors={s:Knee(stage,s)for s in ('M','F')}
 cache={}
 with out.open('w',newline='')as f:
  writer=csv.writer(f)
  writer.writerow('n subject side stage peak95 peak140 count90 id1 id2 x y z'.split())
  for e in map(json.loads,(folder/'steps.jsonl').read_bytes().splitlines()):
   tag=e['subject']
   b=actors[tag[0]]
   v,m=b.decode((folder/('%04d.bin'%e['n'])).read_bytes(),e['count'])
   for side in 'LR':
    if (tag,side)not in cache:cache[tag,side]=topology(b,int(tag[1]),side)
    t,i,j,core,u,w,origin=cache[tag,side]
    n=normal(v,t)
    norm=np.linalg.norm(n,axis=1)
    assert norm.min()>1.e-6 and core.sum()>100
    n/=norm[:,None]
    deg=np.degrees(np.arccos(np.clip((n[i]*n[j]).sum(1),-1.,1.)))
    worst=deg.argmax()
    writer.writerow([e['n'],tag,side,e['stage'],round(deg[core].max(),4),round(deg.max(),4),int((deg>90).sum()),u[worst],w[worst],*origin[worst].round(3)])
if __name__=='__main__':scan(*map(Path,sys.argv[-3:]))
