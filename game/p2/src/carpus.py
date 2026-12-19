"""Right-handed wrist frame, mm. Paired landmarks on the two LIVS adults."""
import numpy as np
# Left wrist. X toward dorsum, Y toward elbow, Z toward thumb.
# centre, transverse half-extents and rotation in the carpal plane
CARPUS={
'M':[
 ('Scaphoid',(3,-9,17),(6,6.8,9.6),-.21),
 ('Lunate',(4,-7,-.5),(6.1,5.4,7.1),.09),
 ('Triquetrum',(3.5,-10,-16),(5.6,6.1,6.8),.18),
 ('Pisiform',(-7,-11,-18),(4.,4.7,4.6),0.),
 ('Trapezium',(-.9,-22,29),(6.1,5.7,6.2),-.21),
 ('Trapezoid',(5.5,-22,15),(5.,5.,5.9),.02),
 ('Capitate',(5,-21,.5),(6.6,7.3,7.7),-.04),
 ('Hamate',(4,-23,-15.5),(6.4,5.9,7.2),.15)],
'F':[
 ('Scaphoid',(4,-7.5,13),(4.8,4.9,6.9),-.18),
 ('Lunate',(6,-5.7,-.5),(4.2,4.2,5.),.11),
 ('Triquetrum',(5,-8,-12.4),(4.4,4.4,5.2),.14),
 ('Pisiform',(-3,-9.3,-15.3),(3.3,3.5,3.4),.1),
 ('Trapezium',(2.5,-15.3,22.7),(4.4,3.3,4.1),-.22),
 ('Trapezoid',(9,-17,12),(3.9,4.,4.3),0.),
 ('Capitate',(8,-16,0),(5.1,5.5,6.),.06),
 ('Hamate',(7,-18,-13.1),(5.,4.6,5.7),.16)]}

def bones(s):
 for name,center,radii,angle in CARPUS[s]:
  seq=[]
  for step,width in [(-.94,.39),(-.69,.81),(-.08,1.),(.64,.86),(.97,.34)]:
   for j in range(10):
    phi=np.pi*.2*j
    x=width*np.cos(phi)
    y=step
    z=-width*np.sin(phi)
    if name=='Lunate':y+=.18*z*z
    elif name=='Trapezoid':x*=.86+.20*y
    elif name=='Triquetrum':z*=.89-.15*x
    elif name=='Hamate':x-=.45*max(-x,0)*max(-step,0)
    elif name=='Scaphoid':x+=.24*step
    x,y,z=np.array([x,y,z])*radii
    co,si=np.cos(angle),np.sin(angle)
    seq.append(np.array(center)+[x,co*y-si*z,si*y+co*z])
  faces=[]
  for i in range(0,40,10):
   for k in range(10):
    j=(k+1)%10
    faces.extend([(i+k,i+j,i+j+10),(i+k,i+j+10,i+k+10)])
  for k in range(1,9):
   faces.extend([(0,k+1,k),(40,40+k,40+k+1)])
  yield name,np.array(seq),np.array(faces)
