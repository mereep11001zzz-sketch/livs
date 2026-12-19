"""Independent left-foot sections in mm, mirrored only within each adult.
u = lateral, y = superior, f = forward. Stations use the subject's sole.
"""
import numpy as np

def frame(s):
 theta=.30 if s=='M' else .275
 c,t=np.cos(theta),np.sin(theta)
 return np.array([97 if s=='M' else 63,0,0]),np.array([[c,0,t],[0,1,0],[-t,0,c]])

def loft(rows):
 # f,u,y,width radius,height radius. Sealed by fans, no overlapping poles.
 n=12
 a=np.arange(n)*2*np.pi/n
 pts=[];faces=[]
 for i,(f,u,y,w,h) in enumerate(rows):
  pts.extend(zip(u+w*np.cos(a),y+h*np.sin(a),np.full(n,f)))
  if i:
   for j in range(n):
    x=i*n+j;z=i*n+(j+1)%n
    faces.extend([(x-n,z-n,z),(x-n,z,x)])
 for f,u,y,w,h in (rows[0],rows[-1]):
  pts.append((u,y,f))
 k=(len(rows)-1)*n
 for x in range(n):
  z=(x+1)%n
  faces.extend([(z,x,k+n),(x+k,z+k,k+n+1)])
 return np.array(pts),np.array(faces)

def anatomy(s):
 m=s=='M'
 result={'Structure':{},'Muscle':{},'Support':{}}
 def add(name,rows,layer='Structure'):
  result[layer][name]=loft(rows)
 def solid(name,u,y,f,w,h,d,layer='Structure',slope=0.,lean=0.):
  add(name,[(f+d*t,u+t*lean,y+t*slope,w*r,h*r)
   for t,r in [(-1,.24),(-.87,.57),(-.52,.88),(0,1),(.48,.91),(.86,.61),(1,.21)]],layer)
 if m:
  add('Calcaneus',[(-54,4,37,6,9),(-48,4,37,15,16),(-34,4,38,21,20),(-22,5,39,21,21),(-10,6,42,20,18),(2,10,43,17,15),(12,14,41,12,12),(16,15,40,8,7)])
  add('Talus',[(-25,1,73,9,7),(-15,0,76,17,14),(-4,0,76,19,12.8),(6,-2,73.8,19,11.8),(16,-5,68,17,12),(23,-9,62,14,10),(27,-10,61,8,7)])
  solid('Navicular',-10,58,36,20,11,8,slope=-3)
  solid('Cuboid',22,38,33,11,12,16,slope=-3,lean=5)
  solid('Medial',-22,50,56,9,13,11,slope=-6,lean=-2)
  solid('Intermediate',-6,52,52,6,10,7,slope=-4)
  solid('Lateral',6,47,54,5.5,11,9,slope=-5)
  base=[(-24,44,68,9),(-6,48,60,6),(7,43,64,6),(19,37,48,6),(34,32,51,7)]
  heads=[(-37,26,124,10),(-15,27,125,7.7),(4,27,120,7),(22,25,115,6.6),(39,23,107,6.3)]
  tips=[(-42,15,179,5.6),(-16,15,177,4),(3,12,171,3.2),(22,11.8,160,2.6),(37,10,149,2.2)]
  solid('Heel',4,12,-26,20,6,21,'Support',.7)
  pads=[(-35,9,115,10,3.9),(-15,8.8,115,9,4.2),(4,9,110,8,4.3),(22,9.4,105,8,3.8),(38,10,98,7,3.3)]
 else:
  add('Calcaneus',[(-30,-1,31,6,8),(-23,0,32,12,14),(-15,1,33,16,16),(-4,3,34,17,17),(8,5,35,15,14),(15,8,34,12,12),(21,10,32,7,7)])
  add('Talus',[(-17,2,62,7,6),(-10,3,65,12,12),(0,4,64.9,14,11.8),(10,4,63.1,14,10.4),(18,2,59,13,10),(26,-1,54,12,9),(30,-3,51,8,6)])
  solid('Navicular',-5,49,38,15,10,7,slope=-3)
  solid('Cuboid',16,31,36,8,10,14,slope=-2,lean=4)
  solid('Medial',-15,41,55,7.5,10,9,slope=-5,lean=-2)
  solid('Intermediate',-2,43,53,5,9,7,slope=-4)
  solid('Lateral',8,40,54,4.5,9,8,slope=-5)
  base=[(-16,36,65,7),(-2,40,61,5),(9,36,63,5),(18,32,51,4.6),(26.5,27,49,4.8)]
  heads=[(-24,23,118,8.3),(-6,24,118,6),(9,23,113,5.6),(23,21,106,5.3),(34,19,96,4.6)]
  tips=[(-25,14,169,4.8),(-5,12,164,3.1),(9,11,155,2.7),(23,9.5,143,2.2),(34,9,134,2)]
  solid('Heel',4,10.2,-9,13,4.6,13,'Support',.2)
  pads=[(-23,8,110,8,3.3),(-6,7.3,111,7,3.9),(9,7.5,106,6,4),(22,7.3,99,6,3.4),(32,8.4,90,4.5,2.6)]
 for i,(b,e,last,pad) in enumerate(zip(base,heads,tips,pads)):
  num=str(i+1)
  solid('Ball'+num,*pad,11 if m else 9,'Support',.5)
  a=np.array(b);end=np.array(e)
  def shaft(name,start,stop,bow):
   rows=[]
   for q,r in [(0,.61),(.045,.94),(.13,1),(.28,.72),(.54,.58),(.73,.65),(.87,.98),(.94,1),(1,.60)]:
    u,y,f,w=start+(stop-start)*q
    rows.append((f,u,y+bow*4*q*(1-q),w*r,w*r*1.02))
   add(name+num,rows)
  shaft('Metatarsal',a,end,2.7 if i<3 else 1.3)
  p=end.copy();p[2]+=1.3;p[3]*=.78
  lines=[p]
  for q in ([.59,1] if i==0 else [.48,.74,1]):
   seg=p+(last-p)*q
   seg[1]-=np.sin(q*np.pi)*.9
   lines.append(seg)
  for k,(lo,hi) in enumerate(zip(lines,lines[1:])):
   l=lo.copy();h=hi.copy()
   if k:l[2]+=.9
   shaft(('Proximal','Distal' if i==0 else 'Middle','Distal')[k],l,h,.65)
  u,y,f,w=e
  # Plantar paths, stopping short of the phalangeal surface.
  if i==0:
   rows=[(29,10,29,1.5,1.3),(45,-2,28,3,2),(65,-15,25,4,3),(85,u*.82,19,5,3),(f-11,u,15.4,3,1),(f+5,u,15,2,1),(f+12,u,15,1.8,.8)] if m else [(31,7,23,1,1),(45,-4,22,2.5,1.8),(65,-11,20,3,2),(85,-19,16,4,2.4),(108,u,12.7,2.7,1),(f+5,u,12.5,2,.8),(f+11,u,13,1.3,.7)]
   add('HallucisBrevis',rows,'Muscle')
  else:
   rows=[(-12,i*4-7,20,1.5,1),(10,i*5-7,21,2.3,2),(35,i*7-9,22,3,3),(63,i*10-14,19,4,3.6),(84,u*.8,16,4,2.6),(f-9,u,15,1.7,1),(f+2,u,14,1.5,1),(lines[1][2]+1,u,lines[1][1]-lines[1][3]-2,1.2,.7)] if m else [(1,i*3-5,15.6,1,.6),(17,i*4-6,17,1.6,1.2),(37,i*5-7,17,2.2,2.5),(60,i*7-9,16,3,3),(77,u*.76,14,3,2),(f-8,u,13.6,1.5,.8),(f+3,u,12,1.4,.8),(lines[1][2]+1,u,lines[1][1]-lines[1][3]-1.7,1,.6)]
   add('DigitorumBrevis'+num,rows,'Muscle')
 return result
