"""Independent knee sections in mm. X lateral, Y cranial, Z anterior.
Coordinates are relative to this leg's rest knee. No subject data embedded.
"""
import numpy as np

def smooth(a,b,t):
 v=np.clip((t-a)/(b-a),0.,1.)
 return v*v*(3-2*v)

def sleeve(p):
 # Give anterior tissue its own half-angle driver. Blend proximal and
 # distal regions to the shafts, leaving the posterior crease free.
 x,y,z=p.T
 focus=smooth(-72,-20,z)*smooth(115,84,abs(y))
 q=1-smooth(3,108,abs(y))
 return focus,q

def loft(rows,n=16,adjust=None):
 points=[];tris=[]
 a=np.arange(n)*np.pi*2/n
 for j,(y,x,z,w,h)in enumerate(rows):
  ring=np.column_stack((x+w*np.cos(a),np.full(n,y),z+h*np.sin(a)))
  if adjust is not None:adjust(ring,j,a)
  points.extend(ring)
  if j:
   for k in range(n):
    i=j*n+k;l=j*n+(k+1)%n
    tris.extend([(i-n,i,l),(l,l-n,i-n)])
 for begin in (True,False):
  k=0 if begin else (len(rows)-1)*n
  c=len(points);points.append(np.mean(points[k:k+n],axis=0))
  for a in range(n):
   i=k+a;l=k+(a+1)%n
   tris.append((i,l,c) if begin else (l,i,c))
 return np.array(points),np.array(tris)

def setup(s):
 male=s=='M'
 if male:
  head=np.array([1.,9.,35.]);height=18.
  tubercle=np.array([1.,-52.,15.])
  upper=np.array([0.,96.,34.])
 else:
  head=np.array([.5,10.,34.]);height=16.5
  tubercle=np.array([-.5,-49.,16.])
  upper=np.array([2.,92.,34.])
 return head,height,tubercle,upper

def shaft(rows,n,src,name,adjust=None):
 # Preserve the remote shaft profiles and ankle/hip positions.
 if src is None:return loft(rows,n,adjust)
 rings=src[name].reshape(7,10,3)
 f=name=='Femur'
 take=sorted([x for x in rings if abs(x[:,1].mean())>140],key=lambda x:x[:,1].mean())
 assert len(take)==4
 extra=[(v[:,1].mean(),0,0,1,1)for v in take]
 v,t=loft(rows+extra if f else extra+rows,n,adjust)
 for j,ring in enumerate(take):
  mid=ring.mean(0);x,y,z=(ring-mid).T
  ang=np.arctan2(z,x)
  a=np.arange(n)*np.pi*2/n
  i=n*((len(rows) if f else 0)+j)
  v[i:i+n]=np.stack([np.interp(a,ang,c,period=2*np.pi)for c in ring.T],axis=1)
 v[-1 if f else -2]=take[-1 if f else 0].mean(0)
 return v,t

def sections(s,src=None):
 male=s=='M'
 center,height,tubercle,upper=setup(s)
 bones={};extensions={}
 # A trochlear groove between the medial and lateral condyles; posterior
 # relief for the intercondylar notch.
 def condyle(r,j,a):
  f=smooth(39,11,r[:,1]);x=r[:,0]
  r[:,1]+=5*f*np.exp(-((x+.6)/7.)**2)
  r[:,2]+=f*np.exp(-((x+.8)/7.)**2)*np.where(np.sin(a)>0,-3.8,6.)
  r[:,2]+=np.where(x>0,1.5,.0)*f*np.maximum(np.sin(a),0.)
 if male:
  fem=[(-17,0,-1,17,6),(-15,0,-1,24,12),(-10,0,-2,28,17),(-3,0,-1,30,20),(5,0,0,31,22),(14,0,0,30,23),(24,0,-1,26,21),(39,0,-3,21,18),(58,1,-4,17,15),(87,2,-6,15,14),(123,3,-8,15,14)]
  tib=[(-116,3,-6,12,12),(-83,2,-4,12,12),(-61,2,-1,13,12),(-52,1,1,14,14),(-40,0,0,16,14),(-31,-1,-2,20,16),(-25,-1,-1,23,15),(-22.4,-1,-1,24,14),(-21.6,-1,-1,22,12)]
  fib=[(-116,23,-13,5,5),(-82,23,-12,4.5,4),(-54,23,-11,4,4),(-40,24,-11,5.2,4.5),(-34,25,-10,5.5,5),(-29,26,-10,3.5,3)]
  cap=[(-18,0,-2,3,1.7),(-16,0,-1.4,6,3.6),(-10,0,-.6,12,5.2),(-4,0,0,15,6.7),(3,.4,0,17,7.6),(10,.2,-.4,17.4,7),(15,.3,-.5,14,5),(18,0,0,8,2.8)]
 else:
  fem=[(-16,0,-1,14,6),(-14,0,-1,21,11),(-10,0,-1,25,16),(-3,0,-1,26,19),(4,0,0,27,20),(13,.6,0,27,21),(21,1,0,25,20),(33,2,2,20,15),(53,3,2,17,12),(84,5,-1,15,13),(119,7,-4,15,14)]
  tib=[(-112,-3,-8,12,12),(-78,-2,-5,12,13),(-57,-1,-4,13,16),(-49,-.5,-2,14,18),(-39,-1,-1,16,16),(-31,-1,-1,19,15),(-24,-1,-1,21,15),(-20,-1,-1,21.4,14),(-19.5,-1,-1,19,11)]
  fib=[(-112,17,-15,5,5),(-80,18,-14,4,4),(-56,19,-13,4,4),(-41,21,-12,4.4,4.2),(-35,22,-12,5,4.8),(-29,23,-11,3.2,3)]
  cap=[(-16.5,0,-2,2.8,1.6),(-14,0,-1.5,5.5,3.4),(-9,0,-.4,10,5),(-3,0,0,13.7,6.4),(3,.1,0,15.2,7),(9,.3,0,15.1,6.8),(14,.2,0,12.5,4.7),(16.5,0,0,7,2.6)]
 def facets(r,j,a):
  r[:,2]-=1.6*smooth(-8,3,r[:,1])*np.maximum(-np.sin(a),0.)*np.exp(-((r[:,0]+2.)/3.)**2)
 bones['Femur']=(*shaft(fem,28,src,"Femur",condyle),'Thigh')
 bones['Tibia']=(*shaft(tib,20,src,"Tibia"),'Shin')
 bones['Fibula']=(*shaft(fib,14,src,'Fibula'),'Shin')
 v,t=loft(cap,22,facets)
 bones['Cap']=(v+center,t,'Patella')
 # End faces use the same bone and vertices at the insertions. The
 # ligament runs below the apex and the tendon attaches along the base.
 for name,start,end,width,thick in [
  ('Ligament',tubercle+[0,0,.20],center+[0,-height-.12,-2],5.8 if male else 5.,1.15),
  ('QuadricepsTendon',center+[0,height+.12,0],upper,7.6 if male else 6.6,1.45)]:
  rows=[]
  for u in np.linspace(0,1,11):
   x,y,z=start*(1-u)+end*u
   rows.append((y,x,z,width*(.90+.1*np.cos(2*u*np.pi))*(1.-.54*u**6 if name=="Ligament" else 1.),thick*(.1+.9*smooth(0,.15,u) if name=='Ligament' else 1.)))
  v,t=loft(rows,12)
  k=np.r_[np.repeat(np.linspace(0,1,11),12),0,1]
  extensions[name]=(v,t,k)
 return bones,extensions
