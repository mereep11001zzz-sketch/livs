"""Sections orthogonal to the current arm axes. All coordinates in mm, Godot order."""
import sys,csv,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'thorax'))
from layers import parts
def unit(x):return x/np.linalg.norm(x)
def frame(a,b):
 axis=unit(b-a)
 x=unit(np.cross([0.,0.,1.],axis))
 return np.stack([x,np.cross(axis,x),axis])
def lines(v,t,o,axes):
 q=(v-o)@axes.T
 h=q[:,2]
 f=t[(h[t].min(1)<=0)&(h[t].max(1)>0)]
 i=f.ravel()
 j=np.roll(f,1,axis=1).ravel()
 k=(h[i]>0)!=(h[j]>0)
 i,j=i[k],j[k]
 p=q[i,:2]+(q[j,:2]-q[i,:2])*(h[i]/(h[i]-h[j]))[:,None]
 return p.reshape(-1,2,2)
def spokes(lines,count=48):
 a=np.arange(count)*2*np.pi/count
 d=np.array([np.cos(a),np.sin(a)])
 norm=np.array([-np.sin(a),np.cos(a)])
 s,e=lines.transpose(1,0,2)
 h=s@norm
 g=e@norm
 with np.errstate(divide='ignore',invalid='ignore'):
  dist=(g*(s@d)-h*(e@d))/(g-h)
 return np.where(((h>0)!=(g>0))&(dist>.001),dist,np.inf)
def radii(v,t,o,axes,count=48):
 return spokes(lines(v,t,o,axes),count).min(0,initial=np.inf)
def cross(layers,o,axes,n=48):
 traces=[spokes(lines(v,t,o,axes),n) for v,t,*_ in layers]
 skin=traces[0].min(0,initial=np.inf)
 vals=[skin]
 for k,ray in enumerate(traces[1:]):
  vals.append(np.where(ray<125,ray,0).max(0,initial=0.))
 return np.stack(vals)
def region(meta,layers,part,side):
 allowed={'Arm'+side} if part=='arm' else {'Fore'+side,'Roll'+side}
 names=[n for n,p,q in meta['bones']]
 out=[]
 for layer in layers[2:]:
  v,t,_,idx,_=layer
  mask=np.isin(idx[:,0],[names.index(k) for k in allowed])
  out.append((v,t[mask[t].all(1)]))
 return out

if __name__=='__main__':
 writer=csv.writer(sys.stdout,lineterminator='\n')
 writer.writerow('model side section level rays bone_hits muscle_hits support_hits bone_out muscle_out support_out'.split())
 for tag in 'MF':
  meta,layers=parts(Path(sys.argv[-1])/(tag+'.bin'))
  for side in 'LR':
   s,e,w=[np.array(next(x[2]for x in meta['bones'] if x[0]==j+side))*1000 for j in ('Arm','Fore','Hand')]
   for part,start,end in [('arm',s,e),('fore',e,w)]:
    select=region(meta,layers,part,side)
    for t in [.30,.40,.50,.60,.70]:
     v=cross([layers[0],*select],start+t*(end-start),frame(start,end))
     writer.writerow([tag,side,part,t,len(v[0]),*[int(np.sum(z>0)) for z in v[1:]],*[int(np.sum(z>v[0]+.1)) for z in v[1:]]])
