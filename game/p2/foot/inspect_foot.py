"""Static inclusion and separation, in millimetres. Run inside Blender."""
from pathlib import Path
import sys,csv,itertools
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from baseline import tree,parts,frame

def sculpt(data,edits):
 v,t,sh,ix,w=data
 v=v.copy()
 for k,amount in {'HeelSeat':1,**edits}.items():
  if k in sh:
   ids,d=sh[k];v[ids]+=d*amount
 return v

def elements(meta,layers,edits,side):
 for i,layer in enumerate(['Structure','Muscle','Support'],2):
  data=layers[i];t=data[1]
  v=sculpt(data,edits)
  for name,d,lo,hi in meta['foot_paths'][layer]:
   if d==side:
    faces=t[(t[:,0]>=lo)&(t[:,0]<hi)]-lo
    assert 0<=faces.min() and faces.max()<hi-lo
    yield name,v[lo:hi],faces

def within(surface,point):
 # For closed surfaces, a ray from an interior point exits an odd number
 # of times. Vote across directions to avoid ambiguous edge hits.
 odd=0
 for axis in [(0.09,-1.,.07),(-.2,-1.,-.13),(.13,-1.,-.04)]:
  p=point
  count=0
  for _ in range(30):
   x,_,_,_=surface.ray_cast(p,axis)
   if x is None:break
   p=np.array(x)+.0001*np.array(axis)
   count+=1
  odd+=count%2
 return odd>=2

def internal(items):
 verts=[];tri=[];labels=[];count=0
 for name,v,t in items:
  verts.extend(v);tri.extend(t+count);labels.extend([name]*len(t));count+=len(v)
 t=np.array(tri);b=tree(np.array(verts),t)
 pairs=[(labels[i],labels[j]) for i,j in b.overlap(b) if i<j and not set(t[i])&set(t[j])]
 return b,labels,pairs

def cases(seed=None):
 keys=['FootWidth','Instep','Toes','ToePad','Heel','Ankle']
 if seed:
  rng=np.random.default_rng(int(seed[:12],16))
  for i in range(16):
   yield 'new%02d'%i,dict(zip(keys,rng.uniform(-1,1,len(keys))))
  return
 yield 'rest',{}
 for k in keys:
  for x in [-1,-.5,.5,1]:yield k+str(x),{k:x}
 for n,v in enumerate(itertools.product([-1,1],repeat=len(keys))):
  yield 'edge%02d'%n,dict(zip(keys,v))
 yield 'mix',dict(zip(keys,[.5,.75,.25,-.75,-.75,.5]))
 yield 'variant',dict(zip(keys,[-.25,-.75,.5,.25,.75,-.5]))

def inspect(stage,out,seed=None):
 with open(out,'w',newline='')as file:
  rows=csv.writer(file)
  rows.writerow(['sex','side','lod','case','internal','skin','outside','minwall_mm','limiting','issue'])
  for s in 'MF':
   meta,layers=parts(stage/(s+'.bin'))
   for case,edits in cases(seed):
    for side in 'LR':
     items=list(elements(meta,layers,edits,side))
     ob,labels,pairs=internal(items)
     for lod in [0,1]:
      v=sculpt(layers[lod],edits)
      t=layers[lod][1]
      foot=(v[:,1]<225)&((v[:,0]>0)==(side=='L'))
      skin=tree(v,t[foot[t].all(1)])
      hits=[labels[i] for i,j in ob.overlap(skin)]
      outside=[name for name,co,_ in items if not within(skin,co.mean(0))]
      dist,part=min((min(skin.find_nearest(x)[3] for x in co),name) for name,co,_ in items)
      issues=sorted(set(hits+outside+['+'.join(p)for p in pairs]))
      rows.writerow([s,side,lod,case,len(pairs),len(hits),len(outside),round(dist,4),part,' '.join(issues)])
      if issues:print(s,side,lod,case,*issues,flush=True)

if __name__=='__main__':
 args=sys.argv[sys.argv.index('--')+1:]
 inspect(Path(args[0]),Path(args[1]),*args[2:])
