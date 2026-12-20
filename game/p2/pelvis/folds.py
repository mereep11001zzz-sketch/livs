"""Measure skin distortion on fixed near/low hip patches of the Win64 capture."""
import csv,json,sys
from pathlib import Path
import numpy as np

def array(stream,dtype):
 size=int.from_bytes(stream.read(4),'little')
 return np.frombuffer(stream.read(size),dtype=dtype).reshape(-1,3)
def sample(p):
 with p.open('rb') as stream:
  pivots=array(stream,'<f4')
  skin=array(stream,'<f4')
 return pivots,skin.astype(float)
def patch(folder,tag,ref,p):
 with (folder/(tag+tag[1]+'.topo')).open('rb') as stream:tri=array(stream,'<i4')
 q=p[tri].mean(1)
 mask=np.zeros(len(q),bool)
 for h,k,w in ref.reshape(2,3,3):
  v=k-h
  t=((q-h)@v)/(v@v)
  r=np.linalg.norm(q-h-t[:,None]*v,axis=1)
  mask|=(r<.142)&(t>=-.12)&(t<=.32)
 tri=tri[mask]
 edges=np.sort(tri[:,[[0,1],[1,2],[2,0]]].reshape(-1,2),axis=1)
 codes=edges[:,0].astype('int64')*len(p)+edges[:,1]
 order=np.argsort(codes)
 pairs=np.flatnonzero(np.diff(codes[order])==0)
 adjacency=order[np.stack((pairs,pairs+1),1)]//3
 return tri,edges[order[np.r_[True,np.diff(codes[order])!=0]]],adjacency
def shape(p,zone):
 tri,edges,connection=zone
 spans=np.linalg.norm(p[edges[:,0]]-p[edges[:,1]],axis=1)
 a,b,c=p[tri].transpose(1,0,2)
 normals=np.cross(b-a,c-a)
 area=np.linalg.norm(normals,axis=1)
 assert area.min()>0 and spans.min()>0
 n=normals/area[:,None]
 dot=np.sum(n[connection[:,0]]*n[connection[:,1]],axis=1)
 return spans,area,np.degrees(np.arccos(np.clip(dot,-1,1)))
def main(folder,out):
 bases={}
 with out.open('w',newline='') as f:
  log=csv.writer(f)
  log.writerow("sample,stage,rig,frame,edges,faces,adjacent,min_edge,p05_edge,p95_edge,max_edge,min_area,p05_area,p95_area,max_area,over90,max_dihedral".split(','))
  for row in map(json.loads,(folder/'models.jsonl').read_bytes().splitlines()):
   stage=row['profile']
   if not (stage.startswith('move-') or stage.endswith('-base')):continue
   tag=row['rig']
   ref,p=sample(folder/(row['stem']+'.sample'))
   if stage.endswith('-base'):
    zone=patch(folder,tag,ref,p)
    bases[tag]=(zone,shape(p,zone))
   zone,rest=bases[tag]
   spans,area,angles=shape(p,zone)
   values=[]
   for ratio in (spans/rest[0],area/rest[1]):
    values.extend(np.quantile(ratio,[0,.05,.95,1]).round(6))
   log.writerow([row['stem'],stage,tag,row['step'],len(spans),len(area),len(angles),*values,int((angles>90).sum()),round(angles.max(),4)])
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
