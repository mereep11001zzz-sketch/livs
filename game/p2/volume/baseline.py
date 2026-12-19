"""Measure P2.14 neutral surface changes directly on the rebaked runtime data."""
import json,struct,sys
from pathlib import Path
import numpy as np

def meshes(path):
 with Path(path).open('rb') as f:
  def part():return f.read(struct.unpack('<I',f.read(4))[0])
  meta=json.loads(part())
  for lod in range(2):
   v=np.frombuffer(part(),'<f').reshape(-1,3).astype(float)*1000
   part();part();part()
   tri=np.frombuffer(part(),'<i').reshape(-1,3)
   shapes={}
   for k in json.loads(part()):
    j=np.frombuffer(part(),'<i')
    d=np.frombuffer(part(),'<f').reshape(-1,3).astype(float)*1000
    shapes[k]=(j,d)
   yield lod,v,tri,shapes,meta

def boundary(t):
 e=np.vstack([t[:,[i,(i+1)%3]] for i in range(3)])
 edges,count=np.unique(np.sort(e,axis=1),axis=0,return_counts=True)
 return np.unique(edges[count!=2])

def vol(v,t):
 a,b,c=v[t.T]
 return np.sum(np.cross(b,a)*c)/6000

if __name__=='__main__':
 print('model,lod,key,weight,mL,boundary_moved,min_height_mm,max_height_mm')
 for name in ['M','F','MX','FX']:
  for lod,v,t,shapes,meta in meshes(Path(sys.argv[1])/(name+'.bin')):
   edges=boundary(t)
   for k in ['Fat','Distribution','Biceps','Quadriceps']:
    j,d=shapes[k]
    for sign in [-1.,1.]:
     w=v.copy()
     w[j]+=d*sign
     print('%s,%d,%s,%d,%.4f,%d,%.2f,%.2f'%(name,lod,k,sign,vol(w,t)-vol(v,t),np.intersect1d(edges,j).size,v[j,1].min(),v[j,1].max()))
