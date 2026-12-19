"""Triangle pairs by arm compartment and affected rings. Run with Blender."""
import sys,json,csv,numpy as np,collections
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'arm'))
from inspect_mesh import index,parts,mesh
def contact(vs,info,tag,shape,state):
 trees={k:mesh(vs[k],info[k][0])for k in [2,3,4]}
 def key(k,i):
  t,labels,_,base=info[k]
  ids=t[i]-base
  return (labels[i],int((min(ids)//16)%15) if k==3 else int((min(ids)//32)%30) if k==4 else -1)
 for i,j in [(3,2),(3,3),(3,4),(4,4),(2,2),(2,4)]:
  pairs=collections.Counter()
  for x,y in trees[i].overlap(trees[j]):
   if i==j and (x>=y or set(info[i][0][x])&set(info[j][0][y])):continue
   pairs[key(i,x)+key(j,y)]+=1
  for pair,count in sorted(pairs.items()):yield [tag,shape,state,*pair,count]
if __name__=='__main__':
 stage,src,dest=map(Path,sys.argv[-3:])
 records=list(map(json.loads,(src/'motion.jsonl').read_bytes().splitlines()))
 with dest.open('w',newline='')as d:
  out=csv.writer(d)
  out.writerow('sex profile pose first ring second ring2 count'.split())
  for tag in 'MF':
   meta,layers=parts(stage/(tag+'.bin'))
   info=index(meta,layers)
   with (src/(tag+'.pose')).open('rb') as f:
    for sex,lod,opts,state in records:
     if sex!=tag:continue
     vs=[None]*5
     for i in (lod,2,3,4):
      vs[i]=np.frombuffer(f.read(len(layers[i][0])*12),'<f').reshape(-1,3).astype(float)*1000
     if lod:continue
     out.writerows(contact(vs,info,tag,'max' if opts else 'rest',state))
    assert not f.read(1)
