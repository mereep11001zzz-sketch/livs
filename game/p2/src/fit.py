import sys,numpy as np,csv

from scipy.optimize import minimize
for s in 'MF':
 for j in ([5,1,0] if s=='M' else [0,2,1]):
  sets=[]
  for i in range(2):
   rows=[r for r in csv.reader(open(s+str(i)+'.csv')) if int(r[0])==j]
   ids=np.array([0 if '0L' in r[1] else 1 if r[1].startswith(('Digit','Tip')) else 2 for r in rows])
   tri=np.loadtxt(s+str(i)+'.tri',delimiter=',',dtype=int)
   ids=np.median(ids[tri],axis=1).astype(int)
   p=np.array([r[2:] for r in rows],float)*1000
   sets.append((ids,p,tri))
  def calc(v,out=False):
   dx,dy,dz,ang,roll,tilt=v
   c,f=np.cos(np.array(v[3:])/60),np.sin(np.array(v[3:])/60)
   g=[]
   for ids,p,tri in sets:
    a,b,d=p.T
    x=a*c[0]+d*f[0];z=d*c[0]-a*f[0]
    y=b*c[1]-z*f[1];z=b*f[1]+z*c[1]
    x,y=x*c[2]-y*f[2],x*f[2]+y*c[2]
    pts=np.stack([x+dx,y+dy,z+dz],axis=1)[tri]
    top=pts.max(1);bot=pts.min(1)
    sel=(top[:,1]>=-18)&(bot[:,1]<=18)&(top[:,2]>=-42.5)&(bot[:,2]<=42.5)
    low=[500.,500.,500.]
    for r,k in zip(pts[sel],ids[sel]):
     points=list(r)
     for axis,u in [(1,18),(2,42.5)]:
      for sign in [-1,1]:
       o=[]
       for n,cur in enumerate(points):
        prev=points[n-1]
        if (cur[axis]*sign<=u)!=(prev[axis]*sign<=u):
         o.append(prev+(cur-prev)*((sign*u-prev[axis])/(cur[axis]-prev[axis])))
        if cur[axis]*sign<=u:o.append(cur)
       points=o
     if not points:continue
     xx=[pt[0] for pt in points]
     low[k]=min(low[k],-max(xx)-16 if k==0 else min(xx)-16 if k==1 else max(min(xx)-16,-max(xx)-16))
    g+=low
   if out:return np.round(g,3)
   return sum((min(x-.6,0) if i%3==2 else x-.1)**2 for i,x in enumerate(g))+.001*(roll**2+tilt**2)
  v0={('M',5):[49.7,118.8,4,-31.5],('M',1):[69.35,130.56,-26.48,-57.5],('M',0):[72.46,130,8.26,-65.4],('F',0):[37.7,102.66,24.45,-63.34],('F',2):[47.3,104.84,28.17,-72.4],('F',1):[44.4,105.79,-5.94,-65.55]}[s,j]+[1,1]
  res=minimize(calc,v0,method='Nelder-Mead',options={'maxiter':180,'fatol':1e-4})
  print(s,j, np.round(res.x,4),calc(res.x,True),flush=True)
