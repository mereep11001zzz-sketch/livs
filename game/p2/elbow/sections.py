"""Recheck the cut through the elbow and local creases in recorded poses."""
import numpy as np, sys,csv
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'thorax'))
from layers import parts
def unit(u):return u/np.maximum(1e-9,np.linalg.norm(u,axis=-1,keepdims=True))
def section(v,t,o,axis):
 d=(v-o)@axis
 tri=t[(d[t].max(1)>0)&(d[t].min(1)<=0)]
 x=tri.ravel()
 y=np.roll(tri,-1,axis=1).ravel()
 cut=(d[x]>0)!=(d[y]>0)
 x=x[cut];y=y[cut]
 p=(v[x]-o)+(v[y]-v[x])*(d[x]/(d[x]-d[y]))[:,None]
 key=np.minimum(x,y)*len(v)+np.maximum(x,y)
 lines=p.reshape(-1,2,3)
 keys=key.reshape(-1,2)
 # Keep the contiguous arm contour nearest the elbow, excluding torso.
 active={key[np.argmin(np.linalg.norm(p,axis=1))]}
 adj={}
 for i,j in keys:
  adj.setdefault(i,[]).append(j)
  adj.setdefault(j,[]).append(i)
 todo=list(active)
 while todo:
  for n in adj[todo.pop()]:
   if n not in active:active.add(n);todo.append(n)
 keep=np.isin(keys[:,0],list(active))
 p0,p1=lines[keep].transpose(1,0,2)
 direction=np.sign(d[x[::2][keep]])
 area=abs(direction@(np.cross(p0,p1)@axis))*.5
 return area,np.linalg.norm(p0-p1,axis=1).sum(),sum(len(adj[i])!=2 for i in active)
def topology(meta,layer):
 base,t,_,ids,w=layer
 names=[b[0]for b in meta['bones']]
 e=np.asarray(meta['bones'][names.index('ForeL')][2])*1000.
 r=np.linalg.norm(base-e,axis=1)
 faces=t[(r[t].min(1)<155)&(np.isin(ids[t,0],[names.index(x) for x in ('ArmL','RollL','ForeL')]).all(1))]
 region=faces[r[faces].max(1)<85]
 edges={}
 for i,tri in enumerate(region):
  for a,b in zip(tri,np.roll(tri,1)):edges.setdefault(tuple(sorted((a,b))),[]).append(i)
 pairs=np.asarray([e for e in edges.values() if len(e)==2])
 fingers=[np.where(ids[:,0]==names.index("Tip"+str(j)+"L"))[0] for j in range(2,5)]
 return faces,region,pairs,fingers
def metrics(v,topo,joints):
 shoulder,elbow,wrist,block=joints
 faces,region,pairs,fingers=topo
 axis=unit(unit(elbow-shoulder)+unit(wrist-elbow))
 area,perimeter,broken=section(v,faces,elbow,axis)
 f=v[region]
 normals=unit(np.cross(f[:,1]-f[:,0],f[:,2]-f[:,0]))
 angles=np.rad2deg(np.arccos(np.clip((normals[pairs[:,0]]*normals[pairs[:,1]]).sum(1),-1.,1.)))
 pts=[v[ids]-block for ids in fingers]
 gaps=[np.min(np.linalg.norm(np.maximum(abs(p)-[16.,18.,42.5],0),axis=1)) for p in pts]
 return [round(float(x),5) for x in (area,perimeter,broken,np.quantile(angles,.95),max(angles),*gaps)]
if __name__=='__main__':
 stage,raw=map(Path,sys.argv[-2:])
 with (raw/'landmarks.csv').open() as f:rows=list(csv.reader(f))[1:]
 with (raw/'shape.csv').open('w',newline='') as f:
  out=csv.writer(f)
  out.writerow('model lod profile step area perimeter broken fold95 fold_max middle ring little'.split())
  for tag in 'MF':
   meta,layers=parts(stage/(tag+'.bin'))
   for lod in range(2):
    topo=topology(meta,layers[lod])
    n=len(layers[lod][0])
    for profile in range(9):
     seq=[x for x in rows if x[:3]==[tag,str(lod),str(profile)]]
     p=np.fromfile(raw/(tag+str(lod)+'-'+str(profile)+'.raw'),'<f').reshape(-1,n,3)
     assert len(seq)==len(p)==26
     for x,v in zip(seq,p):
      o=np.array(x[4:],float).reshape(-1,3)*1000
      out.writerow(x[:4]+metrics(v.astype(float)*1000.,topo,o))
