"""Measure the distance to the actual skin along fixed levels of the long locks."""
from pathlib import Path
import numpy as np,csv,sys
from mathutils.bvhtree import BVHTree
from pathlib import Path
import numpy as np,sys

def read(f,t='f',n=3):
 size=int.from_bytes(f.read(4),'little')
 return np.frombuffer(f.read(size),'<'+t).reshape(-1,n)
def mesh(f):
 tri=read(f,'i')
 return read(f),tri.tolist()
def groom(path):
 with path.open('rb') as f:
  v,tri=mesh(f)
  deltas=[read(f)-v for _ in range(int.from_bytes(f.read(4),'little'))]
  p,cap=mesh(f)
  assert not f.read(1)
 return v,tri,deltas,p,cap

def skin(folder,tag,p=0):
 with (Path(folder)/(tag+'_'+str(p)+'.skin')).open('rb') as f:
  tri=read(f,'i')
  while f.peek(1):yield read(f,n=1).ravel(),read(f)
def pose(v,dd,m):
 assert len(dd)==len(m)-17
 p=v.copy()
 for d,w in zip(dd,m[17:]):p+=d*w
 return (p@m[5:14].reshape(3,3)+m[14:17])

def measure(data,ref,version,out):
 for tag in ['M0','M1','F0','F1']:
  lod=int(tag[1])
  v,t,d,*_=groom(data/(tag+'2.hair'))
  n=416 if lod else 720
  m,b=next(skin(ref,tag))
  assert m[0]==0 and abs(m[1])<1.e-5 and abs(m[4])<1.e-5
  with (ref/(tag+'_0.skin')).open('rb') as f:faces=read(f,'i')
  tree=BVHTree.FromPolygons(b.tolist(),faces.tolist(),all_triangles=True)
  pos=pose(v,d,m).reshape(n,-1,2,3).mean(axis=2)
  local=v.reshape(n,-1,2,3).mean(axis=2)
  for front in [True,False]:
   group=(local[:,-1,1]<-.035)&((local[:,-1,2]>0)==front)
   for depth in (70,110,150,190,230):
    height=m[15]-depth*.001
    gaps=[]
    for lock in pos[group]:
     j=np.flatnonzero((lock[:-1,1]>=height)&(lock[1:,1]<height))
     if not len(j):continue
     a,bp=lock[j[-1]:j[-1]+2]
     q=a+(bp-a)*((height-a[1])/(bp[1]-a[1]))
     gaps.append(tree.find_nearest(q.tolist())[3]*1000.)
    assert gaps
    out.writerow([version,tag,'front' if front else 'back',depth,len(gaps),*np.percentile(gaps,[0,10,50,90,100]).round(3)])
raw=sys.argv[sys.argv.index('--')+1:]
with open(raw[0],'w',newline='') as f:
 w=csv.writer(f)
 w.writerow('version,rig_lod,side,drop_mm,paths,min_mm,p10_mm,median_mm,p90_mm,max_mm'.split(','))
 for j in range(1,len(raw),3):measure(Path(raw[j+1]),Path(raw[j+2]),raw[j],w)
