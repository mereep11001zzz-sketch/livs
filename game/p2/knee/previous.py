"""Read the actual P2.37 skin in the femoral frame. Coordinates in mm."""
from pathlib import Path
import numpy as np,sys,json,csv
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'src'),str(root/'foot')]
from inspect_foot import parts,tree,sculpt,internal
from pinch import comps

def rotation(angle):
 c,s=np.cos(angle),np.sin(angle)
 return np.array([[1,0,0],[0,c,s],[0,-s,c]])

class Knee:
 def __init__(self,stage,s):
  self.s=s
  self.meta,self.layers=parts(stage/(s+'.bin'))
  self.names=[n for n,_,_ in self.meta['bones']]
  self.bind={n:np.array(q)*1000 for n,_,q in self.meta['bones']}
  self.skin=[]
  for v,t,sh,ix,w in self.layers[:2]:
   ids=np.where(abs(v[:,1]*.001-self.bind['ShinL'][1]*.001)<.218)[0]
   ix=np.full(len(v),-1);ix[ids]=np.arange(len(ids));tri=ix[t]
   self.skin.append((ids,tri[tri.min(1)>=0]))
 def decode(self,raw,n):
  a=np.frombuffer(raw,'<f').reshape(-1,3).astype(float)
  m=a[n:].reshape(-1,4,3).copy()
  assert len(m)==len(self.names)
  m[:,3]*=1000
  return a[:n]*1000,dict(zip(self.names,m))
 def rest(self,options):
  p={n:v.copy()for n,v in self.bind.items()}
  for k,w in options.items():
   for n,d in self.meta['segments'].get(k,{}).items():p[n]+=np.array(d)*w*1000
  return p
 def local(self,v,m,side,options):
  bind=self.rest(options)
  up=m['Thigh'+side]
  down=m['Shin'+side]
  knee=bind['Shin'+side]
  center=knee@up[:3]+up[3]
  inv=np.linalg.inv(up[:3])
  d=np.array([1 if side=='L' else -1,1,1])
  r=(down[:3]@inv)*d*d[:,None]
  pos=(v-center)@inv*d
  return pos,r,np.arctan2(r[1,2],r[1,1])
 def frames(self,folder):
  for e in map(json.loads,(folder/'steps.jsonl').read_bytes().splitlines()):
   if e['subject'][0]!=self.s:continue
   lod=int(e['subject'][1])
   v,m=self.decode((folder/('%04d.bin'%e['n'])).read_bytes(),e['count'])
   ids,t=self.skin[lod]
   assert len(ids)==len(v)
   for side in 'LR':
    p,r,angle=self.local(v,m,side,e['options'])
    yield e,side,p,t,r,angle

def enclosed(surface,query):
 # The skin window is open at the top and bottom. Cast transverse
 # rays from the medial axis towards the same side, never into the other leg.
 count=0
 for axis in [[1,.03,.09],[1,-.04,-.05],[1,.04,-.07]]:
  q=query.copy();hits=0
  for _ in range(20):
   loc=surface.ray_cast(q,axis)[0]
   if loc is None:break
   hits+=1
   q=np.asarray(loc)+np.array(axis)*.0001
  count+=hits%2
 return count>=2

def baseline(stage,folder,out):
 with out.open('w',newline='')as a:
  writer=csv.writer(a)
  writer.writerow('n subject side stage flexion patella_flex pairs center_inside'.split())
  for s in 'MF':
   body=Knee(stage,s)
   v,t,sh,ix,w=body.layers[2]
   caps={}
   for e,side,p,faces,r,angle in body.frames(folder):
    if side not in caps:
     mask=ix[:,0]==body.names.index('Shin'+side)
     caps[side],=[g for g in comps(mask,t)if v[g,1].min()>400 and v[g,2].min()>40]
    group=caps[side]
    tri=t[np.isin(t,group).all(1)]
    assert len(tri)==136
    local=(v-body.bind['Shin'+side])*[1 if side=='L' else -1,1,1]
    cap=tree(local@r,tri)
    skin=tree(p,faces)
    hits=len(skin.overlap(cap))
    writer.writerow([e['n'],e['subject'],side,e['stage'],round(np.degrees(angle),4),round(np.degrees(angle),4),hits,int(enclosed(skin,local[group].mean(0)@r))])
if __name__=='__main__':baseline(*map(Path,sys.argv[-3:]))
