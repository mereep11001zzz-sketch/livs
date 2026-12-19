"""Test sculpted shapes independently of the renderer on the rebaked surfaces."""
from pathlib import Path
import csv,sys,itertools,numpy as np
sys.path.insert(0,str(Path(__file__).parent))
from layers import parts,sites,tree,depth
keys="RibDepth RibWidth Pectoral Chest ChestWidth ChestHeight ChestSet ChestProfile Abdominal Waist".split()
bands=[4,16,27,29,31,49,51,53]
def cases(quick):
 yield 'base',{}
 for k in keys:
  for x in [-1.,-.5,.5,1.]:yield k+str(x),{k:x}
 if quick:
  for seq in np.random.default_rng(629).choice([-1,1],size=(38,len(keys))):
   yield 'spot',dict(zip(keys,seq))
 else:
  for seq in itertools.product([-1.,1.],repeat=len(keys)):
   yield 'corner',dict(zip(keys,seq))
def build(path,tag):
 meta,meshes=parts(path/(tag+'.bin'))
 result=[]
 for i,(v,t,sh,ids,w) in enumerate(meshes):
  if i in (0,1):
   loc=(v[:,1]>720)&(v[:,1]<1620)&(abs(v[:,0])<310)
   t=t[loc[t].any(axis=1)]
  elif i==2:t=t[(v[t][:,:,2]>-22).any(axis=1)&(v[t][:,:,1]>1010).any(axis=1)]
  elif i==3:t=t[np.isin(t[:,0]//70,bands)]
  else:t=t[t[:,0]>=len(v)-964]
  indices,flat=np.unique(t,return_inverse=True)
  faces=flat.reshape(-1,3)
  tri=faces.tolist()
  delta={}
  for k in keys:
   if k not in sh:continue
   dv=np.zeros_like(v)
   j,vec=sh[k];dv[j]=vec
   if dv[indices].any():delta[k]=dv[indices]
  result.append((v[indices],tri,delta))
 return result
def adjust(settings):
 e=settings.copy()
 for key,factor in [('Pectoral',.5),('Chest',.34)]:
  if e.get(key,0)<0:e[key]*=factor
 return e
def check(meshes,setting,details=False):
 trees=[];verts=[]
 for v,t,delta in meshes:
  w=v.copy()
  for k,x in adjust(setting).items():
   if k in delta:w+=delta[k]*x
  from mathutils.bvhtree import BVHTree
  trees.append(BVHTree.FromPolygons(w.tolist(),t,all_triangles=True))
  verts.append(w)
 pairs=[];first=''
 for i,j in [(0,0),(1,1),(2,3),(3,4),(4,4),(3,0),(3,1),(4,0),(4,1)]:
  a=meshes[i][1]
  hits=trees[i].overlap(trees[j])
  if i==j:hits=[(p,q) for p,q in hits if p<q and set(a[p]).isdisjoint(a[q])]
  pairs.append(len(hits))
  if hits and not first:
   first=' '.join(str(round(float(x),1)) for x in verts[i][a[hits[0][0]]].mean(0))
 return trees,pairs,first
def run(root,dest,quick):
 with open(dest,'w',newline='') as f:
  out=csv.writer(f)
  out.writerow(['tag','test',*keys,'skin','far','bone_muscle','muscle_support','support_self','muscle_skin','muscle_far','support_skin','support_far','first_xyz'])
  for tag in 'MF':
   meshes=build(root,tag)
   for i,(name,s) in enumerate(cases(quick)):
    trees,pairs,first=check(meshes,s)
    out.writerow([tag,name,*[s.get(k,0) for k in keys],*pairs,first])
    if i%20==0:f.flush()
   print(tag,i+1,'cases')
if __name__=='__main__':
 args=sys.argv[sys.argv.index('--')+1:]
 run(Path(args[0]),args[1],'--quick' in args)
