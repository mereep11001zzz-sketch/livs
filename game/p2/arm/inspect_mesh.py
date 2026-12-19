import sys,numpy as np,collections
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cut import *
from mathutils.bvhtree import BVHTree

def mesh(v,t):
 return BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
def index(meta,layers):
 info={}
 for i,k in enumerate(('Structure','Muscle','Support'),2):
  v,t=layers[i][:2]
  groups=[];bands=[];names=[]
  for name,side,kind,start,end in meta['arm_paths'][k]:
   ids=np.arange(start,end)
   indices=t[(t[:,0]>=start)&(t[:,0]<end)]
   groups.append(indices)
   bands.extend([name+side+str(kind)]*len(indices))
   names.extend([name+side+str(kind)]*len(ids))
  info[i]=(np.concatenate(groups),bands,names,int(meta['arm_paths'][k][0][3]))
 return info
def test(v,info,layers,lod):
 trees={};result={}
 skin=mesh(v[lod],layers[lod][1])
 for i in (2,3,4):
  tri,bands,names,offset=info[i]
  trees[i]=mesh(v[i],tri)
  overlaps=trees[i].overlap(skin)
  result[(i,0)]=collections.Counter(bands[x]for x,y in overlaps)
  intrinsic=trees[i].overlap(trees[i])
  result[(i,i)]=collections.Counter((bands[x],bands[y])for x,y in intrinsic if x<y and not set(tri[x])&set(tri[y]))
  for j in range(2,i):
   result[(i,j)]=collections.Counter((bands[x],info[j][1][y])for x,y in trees[i].overlap(trees[j]))
 return result
if __name__=='__main__':
 for tag in 'MF':
  meta,layers=parts(Path(sys.argv[-1])/(tag+'.bin'))
  v=[x[0] for x in layers]
  for key,values in test(v,index(meta,layers),layers,0).items():
   print(tag,key,sum(values.values()),values.most_common(5))
