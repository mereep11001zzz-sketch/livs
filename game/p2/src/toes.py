"""Toe pivots in foot-local millimetres. Columns are lateral, up, forward."""
import numpy as np
from foot_form import anatomy,frame

def smooth(x):
 a=np.clip(x,0.,1.)
 return a*a*(3.-2.*a)

def layout(s):
 shell=anatomy(s)
 bones=shell['Structure']
 joints={}
 for i in range(1,6):
  n=str(i)
  names=['Metatarsal'+n,'Proximal'+n]+(['Middle'+n] if i>1 else [])+['Distal'+n]
  for k in range(1,len(names)):
   v=bones[names[k-1]][0]
   q=bones[names[k]][0]
   joints[names[k]]=(v[-1]+q[-2])*.5
 # Round opposite lips of the caps where the segment sweeps past its neighbour.
 for name,p in joints.items():
  prev=('Metatarsal' if name.startswith('Proximal') else 'Proximal' if name.startswith('Middle') or name.endswith('1') else 'Middle')+name[-1]
  for sign,k in [(-1,prev),(1,name)]:
   v=bones[k][0]
   f=sign*(v[:,2]-p[2])
   high=v[:,1]-p[1]
   amount=np.maximum(high*.37,-high*.14) if name.startswith('Proximal') else np.maximum(high*.08,-high*.33)
   v[:,2]+=sign*amount*np.exp(-.085*f)
 return shell,joints

def weights(s,pts,pivots,kind='Skin',name=''):
 # The proximal skin interpolates between rays. Fade the sharing before
 # the nail, where the webs have separated into individual digits.
 rows=list(pivots)
 out=np.zeros((len(pts),1+len(rows)))
 if kind=='Structure':
  out[:,1+rows.index(name) if name in rows else 0]=1
  return out
 if kind=='Support' and name=='Heel':
  out[:,0]=1
  return out
 u,y,f=pts.T
 centers=np.array([pivots['Proximal'+str(i)][0]for i in range(1,6)])
 shares=np.zeros((len(f),5))
 for i in range(4):
  t=(u-centers[i])/(centers[i+1]-centers[i])
  width=1.5-1.28*smooth((f-(141 if s=='M' else 134)+max(0,i-1)*8)/24)
  a=smooth((t-.5)/width+.5)
  shares[:,i]+=1-a if i==0 else -a
  shares[:,i+1]=a
 if kind in ('Muscle','Support'):
  shares*=0;shares[:,int(name[-1])-1 if name[-1].isdigit()else 0]=1
 for i in range(5):
  portion=shares[:,i]
  n=str(i+1)
  row=['Proximal'+n]+(['Middle'+n] if i else [])+['Distal'+n]
  stops=np.array([pivots[k][2]for k in row])
  for j,k in enumerate(row):
   r=[18,11,7][j] if s=='M' else [16,9,6][j]
   if kind=='Muscle':r=[10,3,3][j]
   flow=portion*smooth((f-stops[j])/(2*r)+.5)
   out[:,0 if j==0 else 1+rows.index(row[j-1])]+=portion-flow
   portion=flow
  out[:,1+rows.index(row[-1])]+=portion
 # The exported skin has four slots. Keep the four largest contributions.
 keep=np.argsort(-out,axis=1,kind='stable')[:,:4]
 result=np.zeros_like(out)
 np.put_along_axis(result,keep,np.take_along_axis(out,keep,1),1)
 return result/result.sum(1)[:,None]

def shape(s,pts,tri):
 # Separate the tips without thinning the root or opening a seam.
 # Derive membership from connected components beyond each interdigital web.
 from pinch import comps
 x,y,z=pts.T
 out=pts.copy()
 threshold=[158,158,158,155,145] if s=='M' else [150,150,150,143,135]
 u=[-42,-16,3,22,37] if s=='M' else [-25,-5,9,23,34]
 for i in range(5):
  front=z>threshold[i]
  group=min(comps(front,tri),key=lambda g:abs(x[g].mean()-u[i]))
  assert abs(x[group].mean()-u[i])<6
  out[group,0]+=(u[i]-x[group])*.115*smooth((z[group]-threshold[i]+1)/10)
 return out
