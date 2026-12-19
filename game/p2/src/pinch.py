"""P2.09. Bilateral curl and L-hand opposition. Units mm relative to wrist, Godot convention.
This module is used on the evaluated skin, before writing either LOD.
"""
import numpy as np
def comps(mask,tri):
 nn={i:set() for i in np.where(mask)[0]}
 for part in tri[np.sum(mask[tri],1)>=2]:
  for i in part:
   if i in nn:nn[i].update(part[mask[part]])
 pool=set(nn);groups=[]
 while pool:
  todo=[pool.pop()]; group=set(todo)
  while todo:
   u=todo.pop()
   for v in nn[u]&pool:group.add(v);todo.append(v);pool.remove(v)
  if len(group)>3:groups.append(sorted(group))
 return sorted(groups,key=lambda x:-len(x))
def parts(s,p,t):
 x,y,z=p.T
 male=s=='M'
 thumb=next(i for i in comps((x>-100)&(y<-31)&(x<10)&(z>=(50 if male else 36)),t) if 4892 in i)
 # Retain the index tip across the original gap.
 fingers=sorted([l for l in comps((x>-100)&(y<(-126 if male else -84)),t) if len(l)>30],key=lambda l:-p[l,2].mean())
 assert len(fingers)==4
 jts=np.array([[
 (-8,-29,28),(-32,-75,69),(-36,-64,61), (10,-110,51),(1,-157,50),(-10,-178,55)],
 [(1,-22,19),(-8,-57,49),(-8,-50,46),(15,-84,29),(14,-118,29),(12,-134,30)]][not male],float)
 jts[2]=p[[5425,4994,5568,4951,5552]].mean(0)
 jts[5]=p[[5353,5497,5592,5594,5482,5153]].mean(0)

 thumb=[i for i in thumb if not (male and p[i,1]<-60 and p[i,0]>-9 and p[i,2]<60)]
 return jts,thumb,fingers

poses={'M': [0.0242,.6975,1.1401,-1.85,-.8892,-.2306,-.25,-.55,-.3859,-1.1905,.3542,-.6755],
       'F':[-.1967,.6946,1.1805,-1.85,-.5779,-.186,-.25,-.55,-.3268,-1.3516,.4575,-1.19]}
def smooth(t):
 t=np.clip(t,0,1)
 return t*t*(3-2*t)
def digit_weights(s,p,tri,thumb,ff):
 x,y,z=p.T;male=s=='M'
 h=(x>-132)&(y<2)
 ind=np.where(h)[0]; pi=np.full(len(p),-1);pi[ind]=np.arange(len(ind))
 neighbors=tri[h[tri].all(axis=1)]
 edges=pi[np.vstack((neighbors[:,[0,1]],neighbors[:,[1,2]],neighbors[:,[2,0]]))]
 w=np.zeros((len(p),10))
 w[thumb,0]=smooth((-y[thumb]-(33 if male else 22))/(32 if male else 26))
 w[thumb,1]=smooth((-y[thumb]-(65 if male else 49))/(22 if male else 17))
 for finger,vertices in enumerate(ff,1):
  w[vertices,finger*2]=1
  w[vertices,finger*2+1]=smooth((-y[vertices]-(147 if male else 107))/(21 if male else 19))
 # Diffuse only close to the metacarpal crease.
 lam=np.zeros_like(w)
 lam[:,0]=smooth((y+(84 if male else 65))/18)
 lam[:,2::2]=smooth((y+(150 if male else 103))/18)[:,None]
 lam[:,1::2]=.24
 w=w[ind];lam=lam[ind]
 a,b=edges.T
 count=np.maximum(1,np.bincount(a,minlength=len(ind)))
 for it in range(6):
  avg=np.column_stack([np.bincount(a,weights=v[b],minlength=len(ind))/count for v in w.T])
  w+=.77*lam*(avg-w)
 # Ease the transition at the thenar crease before the thumb opposes.
 depth=-y[ind]
 fade=smooth((depth-(28 if male else 17))/(47 if male else 40))
 w[:,0]*=(.78+.22*fade) if male else (.48+.52*fade)
 w[:,1::2]=np.minimum(w[:,1::2],w[:,::2])
 return ind,w

def opposition(s,p,tri,bones):
 by_name={r[0]:i for i,r in enumerate(bones)}
 wrist=np.array(bones[by_name['HandL']][2])
 p=(p-wrist)*1000
 jts,thumb,ff=parts(s,p,tri)
 hand,w=digit_weights(s,p,tri,thumb,ff)
 names=['Digit0L','Tip0L','Digit1L','Tip1L']
 ids=[by_name[n] for n in names]
 for i,center in zip(ids,jts[[0,1,3,4]]):
  bones[i][2]=(wrist+center*.001).tolist()
 # Blend across the carpus. Keep the old index group off the middle finger.
 weights={}
 for v in np.flatnonzero((p[:,0]>-115)&(p[:,1]<69)&(p[:,1]>-58)):
  f=smooth((p[v,1]+37)/96)
  weights[v]=sorted([(1-f,by_name['HandL']),(f,by_name['ForeL'])],reverse=True)
 # Set weights for every finger by connected digit, not depth alone.
 finger_ids=[by_name[part+str(i)+'L'] for i in range(5) for part in ('Digit','Tip')]
 for v,row in zip(hand.tolist(),w):
  if row[::2].sum()<.0001 and p[v,1]>-58:continue
  f=smooth((p[v,1]+37)/96)
  palm=max(0.,1.-row[::2].sum())
  row[::2]-=row[1::2]
  coeff=[*row,palm*(1-f),palm*f]
  weights[v]=sorted([(x,i) for x,i in zip(coeff,finger_ids+[by_name['HandL'],by_name['ForeL']]) if x>1e-6],reverse=True)[:4]
 if 'HandR' in by_name:
  from mathutils.kdtree import KDTree
  verts=np.flatnonzero((p[:,0]<-wrist[0]*1000)&(p[:,1]<75))
  kd=KDTree(len(verts))
  for i in verts:kd.insert(p[i],int(i))
  kd.balance()
  for v,coeff in list(weights.items()):
   target=p[v].copy();target[0]=-target[0]-2000*wrist[0]
   _,mirror,distance=kd.find(target)
   assert distance<.1,(v,mirror,distance)
   weights[mirror]=[(x,by_name[bones[i][0][:-1]+'R']) for x,i in coeff]
  for i in ids:
   x,y,z=bones[i][2]
   bones[by_name[bones[i][0][:-1]+'R']][2]=[-x,y,z]
 return weights,dict(angles=poses[s],anchors=(jts[[2,5]]*.001).tolist())
