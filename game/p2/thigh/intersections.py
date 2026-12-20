"""Triangle checks on the captured layer coordinates. Run with Blender's Python."""
from pathlib import Path
import sys,json,csv,hashlib
from mathutils.bvhtree import BVHTree
import numpy as np
def surface(p,t):
 return BVHTree.FromPolygons(p.tolist(),t.tolist(),all_triangles=True)
def read(f,kind='f'):
 n=int.from_bytes(f.read(4),'little')
 return np.frombuffer(f.read(n),dtype='<'+kind).reshape(-1,3)
def topo(root,tag):
 all=[]
 for k in [int(tag[1]),2,3,4]:
  with (root/(tag+str(k)+'.topo')).open('rb') as stream:
   t=read(stream,'i')
   start=int.from_bytes(stream.read(4),'little')
   assert not stream.read(1)
  mask=np.all(t>=start,axis=1)
  assert np.array_equal(mask,t[:,0]>=start)
  all.append(t[mask]-start)
 return all
def load(root,stem):
 with (root/(stem+'.sample')).open('rb') as f:
  ref=read(f)
  points=[read(f) for k in range(4)]
  assert not f.read(1)
 return ref,points
def check(out,folder,row,record=False):
 name=row['stem'];tag=row['rig']
 ref,ps=load(folder,name)
 ts=topo(folder,tag)
 b=[surface(p,t) for p,t in zip(ps,ts)]
 flags=[]
 for i,j in [(2,0),(2,1),(2,2),(3,0),(3,1),(3,2),(3,3)]:
  pairs=b[i].overlap(b[j])
  if i==j:
   t=ts[i]
   pairs=[(a,c) for a,c in pairs if a<c and not set(t[a])&set(t[c])]
  flags.append(len(pairs))
  if pairs and record:
   v=ps[i][ts[i][[a for a,c in pairs]]].mean(1)*1000
   print(name,i,j,len(pairs),'extent',v.min(0).round(1),v.max(0).round(1))
 # Nonadjacent skin triangles touching the thigh zone. Include the other
 # leg and the hands as possible collision partners, not just the same side.
 centers=ps[0][ts[0]].mean(1)
 mask=np.zeros(len(centers),bool)
 for h,z,w in ref.reshape(2,3,3):
  v=z-h
  q=centers-h
  t=(q@v)/(v@v)
  mask|=(t>=.25)&(t<=.80)&(np.linalg.norm(q-t[:,None]*v,axis=1)<.132)
 subset=np.flatnonzero(mask)
 patch=surface(ps[0],ts[0][subset])
 hits={(min(subset[a],c),max(subset[a],c)) for a,c in patch.overlap(b[0])
       if not set(ts[0][subset[a]])&set(ts[0][c])}
 flags.append(len(hits))
 dig=hashlib.sha256((folder/(name+'.sample')).read_bytes()).hexdigest()
 if 'digest' in row:assert row['digest']==dig
 out.writerow([name,tag,row['profile'],row['step'],*flags,dig])
if __name__=='__main__':
 args=sys.argv[sys.argv.index('--')+1:]
 folder=Path(args[0])
 with Path(args[1]).open('w',newline='') as f:
  out=csv.writer(f)
  out.writerow('sample,rig,profile,step,m_skin,m_bone,m_self,s_skin,s_bone,s_muscle,s_self,skin_fold,sha256'.split(','))
  rows=[json.loads(x) for x in (folder/'models.jsonl').read_bytes().splitlines()]
  for row in rows:
   check(out,folder,row,row['stem'] in args[2:])
 print(len(rows),'layer captures')
