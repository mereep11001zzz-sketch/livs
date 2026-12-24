"""F01 | Medial upper orbital support, exposed margin and globe held fixed.
The measured guard bands are in millimetres, with the original side offsets.
"""
import numpy as np
from field import gate,g
from planes import ocular,grid


# Columns from glabella toward temple in world mm. Anterior support behind
# the fold, with taper into existing margin. Do not project lid inner wall.
SUPPORT=grid([ 7.,11.,15.,19.,23.,26.,29.,32.,35.,39.,43.,47.,51.],[
 [1572.,134.8,130.,125.,124.,123.,123.,123.,123.,123.,123.,123.,123.,123.],
 [1578.,133.6,130.,127.,125.,124.,124.,124.,124.,124.,124.,123.,122.,121.],
 [1582.,133.8,131.,128.,126.,125.,124.,124.,124.,124.,124.,123.,122.,121.],
 [1585.,133.9,131.,128.7,126.5,124.8,124.3,124.,124.,124.,124.,123.,122.,121.],
 [1587.,134.,131.6,129.6,127.6,125.8,124.8,124.1,124.,124.2,124.,123.,121.,118.],
 [1589.,134.1,132.5,130.7,128.8,126.9,125.5,124.3,123.7,123.65,123.,121.8,119.5,116.],
 [1591.,134.15,133.4,132.,130.,128.55,127.2,125.96,125.,124.24,122.63,120.44,118.,115.],
 [1593.,134.2,133.9,133.1,131.5,130.,128.9,127.8,126.95,125.82,123.84,121.24,118.,114.],
 [1596.,134.3,134.1,133.6,132.7,131.9,131.3,130.7,129.81,128.45,125.91,122.51,118.35,113.],
 [1600.,133.95,134.,133.9,133.3,132.45,131.75,131.,129.95,128.66,126.,122.5,117.7,112.5],
 [1605.,133.,133.,132.7,131.8,130.8,130.,129.2,128.1,126.66,124.5,121.,117.,112.4],
 [1611.,131.7,131.6,131.4,130.6,129.6,128.7,127.9,127.,125.3,123.,120.,116.2,112.1]])

def arch(p):
    depth,medial,arch,crease,flow=(.74,.48,1.,.49,1.)
    x,y,z=p.T
    ids=np.flatnonzero((y>100.)&(np.abs(x)>6.9)&(np.abs(x)<52.)&(z>1572.)&(z<1611.))
    x,y,z=p[ids].T
    a=np.abs(x)
    u,v,hi,lo,r,radial,margin,w=ocular(x,y,z)
    # Carry the small pre-existing left/right differences into this frame.
    xx=a-.36*(x<0)
    zz=z-.21*(x<0)
    h=v-hi+.62*g((u-2.31)/10.55)*gate(r,.081,.31)
    h+=.71*g((u+11.93)/4.35,(v+1.62)/4.57)
    h+=(.447+.098*(x<0))*np.maximum(hi-.77-.95*(x<0),0.)*gate(r,.602,.996)
    # The original exposed rim and both inner and outer canthi are fixed.
    factor=gate(h,.80,3.33)*gate(radial,1.32,3.67)*gate(margin,2.28,5.34)
    factor*=gate(zz,1572.8,1582.)*gate(zz,1610.,1600.)*gate(xx,7.,14.)*gate(xx,50.8,41.)
    factor*=gate(y,103.,117.)
    # Restore the broad transition between lateral nasal wall and upper pad.
    dy=depth*(SUPPORT(xx,zz)-y)
    # Sweep the medial pad into the tarsus. Existing crease kept as a
    # separate, softer transition at the top of the upper eyelid.
    dy+=medial*g((xx-20.75+.32*(zz-1583.))/6.31,(zz-1582.4)/5.98)
    dy-=crease*g((h-4.3-.82*g((xx-24.)/7.8))/2.56)*gate(xx,15.2,26.)
    dy+=.38*medial*g((h-2.17)/2.41)*gate(xx,14.,24.)*gate(xx,43.,33.)
    # Shape the *support* under the brow. Original eyebrow tones ride on
    # the unchanged indices. No clipped mask or eyebrow paint edits.
    hood=g((xx-15.3)/9.21,(zz-1595.1)/8.21)
    # A narrower lower brow head, without a rectangular vertical end.
    # Follow the skin into the existing arch, keeping the opposite side.
    lift=.73*hood+.73*g((xx-14.3)/4.05,(zz-1591.5)/3.47)
    fan=.46*hood+.36*g((xx-14.42)/3.77,(zz-1594.1)/4.65)
    dz=arch*lift*gate(zz,1585.4,1591.2)
    dx=arch*fan*np.sign(x)*gate(zz,1585.4,1591.2)
    # Restore a small fold over the nose side of the iris, preserving
    # its projection, then turn around onto the inner canthal pad.
    over=gate(xx,14.7,27.1)*gate(xx,49.,39.15)
    dy-=flow*.31*over*(SUPPORT(xx,zz)-y)*gate(h,1.,4.)
    line=4.22+.77*g((xx-23.5)/8.91)
    dy-=flow*.52*g((h-line)/1.94)*over
    dy+=flow*.99*g((h-line+2.42)/1.87)*gate(xx,14.,22.)*gate(xx,43.,32.)
    dy+=flow*.75*g((xx-17.21-.36*(zz-1578.))/3.87,(zz-1577.5)/6.28)
    delta=np.column_stack((dx,dy,dz))*factor[:,None]
    use=np.linalg.norm(delta,axis=1)>1.e-5
    return ids[use],delta[use]
