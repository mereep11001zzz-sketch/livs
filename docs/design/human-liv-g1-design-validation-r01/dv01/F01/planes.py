"""F01 • R08 | Orbital socket, cheek, oral supports. All values in mm.
Grids are individually authored bicubic guide sections in local anatomical
frames. A control surface influences the exposed skin through a smooth
window. No topology changes, image conversion or relaxation of contact walls.
"""
import numpy as np
from scipy.interpolate import RectBivariateSpline
from field import g,gate
from control8 import gain,offset,validate
from portrait import eye_uv,plane,lens,aperture,HEAD_ADVANCE,RX,RY,RZ
from supports import globe
from portrait import lower_plane,lips


def grid(xx,rows):
    table=np.array(rows,dtype=float)
    fit=RectBivariateSpline(table[:,0],xx,table[:,1:])
    return lambda x,z:fit.ev(z,x)


# Medial to lateral below the orbit. Roll gradually onto malar fat.
MALAR=grid([9,15,20,26,33,39,45,50,55,60,65],[
    [1541,146,142,136,134,131,127,120,113,105,95,82],
    [1548,143,138,135,134,132,129,124,117,109,99,87],
    [1554,140,135,133,132.8,132,129.8,125.1,119.2,111.8,102,90],
    [1559,138,131,129.2,129,128.9,127.8,124.8,120.5,113.4,104.2,92],
    [1564,135,128,125,124.2,124.6,124.6,123.6,120.5,114.1,105,93],
    [1568,134,126,122.5,121.8,121.8,121.8,121.3,119,114,105,93],
    [1572,133,125,122.4,121.7,121.4,121.2,120,117.4,113,105,93],
    [1578,133,125,122.7,122,122.3,121.8,120.3,117,112,105,92],
    [1583,133,127,124,123,123,122,120.5,117,112,105,92],
])
# Oblique direction along the zygomatic arch, from an origin at (56,110).
# This section wraps the temple. Positive gradient faces out and forward.
WING=grid([-17,-12,-7,-3,1,5,9,14,19,25,32],[
    [1548,-1,-1,-1.2,-1.6,-2.1,-2.8,-3.7,-5.2,-6.8,-9.4,-12.7],
    [1556,.4,.6,.6,.4,0,-.7,-1.6,-3.,-4.8,-7.8,-11.4],
    [1564,-1.8,-.3,.9,1.26,.96,.14,-.98,-2.8,-4.8,-7.2,-10.8],
    [1571,-4.3,-2.2,-.28,.52,.41,-.16,-1.11,-2.61,-4.7,-7.6,-11.1],
    [1579,-4.,-2.,-.35,.36,.48,-.01,-.89,-2.4,-4.6,-7.7,-11.4],
    [1586,-2.8,-1.2,-.51,-.55,-.82,-1.19,-1.85,-3.13,-5.07,-7.9,-11.3],
    [1592,-5.9,-4.3,-3.3,-2.9,-2.78,-2.91,-3.27,-4.3,-5.86,-7.95,-10.0],
    [1597,-3.1,-2.7,-2.6,-2.6,-2.75,-2.96,-3.27,-3.94,-4.88,-6.4,-8.7],
    [1604,-3.6,-2.9,-2.7,-2.5,-2.36,-2.32,-2.48,-2.92,-3.7,-5.1,-7.3],
])


# The old crest is a guide through the section, not a newly located
# surface point. At the rolled margin this prevents compressing the
# outer and inner lips of the skin against one common target depth.
CREST=grid([-17,-12,-7,-3,1,5,9,14,19,25,32],[
    [1548,-1,-1,-1.2,-1.6,-2.1,-2.8,-3.7,-5.2,-6.8,-9.4,-12.7],
    [1556,.5,.5,.2,-.4,-1.2,-2,-2.9,-4.3,-6.0,-8.3,-11.4],
    [1564,-2.1,-.1,.4,.1,-.78,-1.9,-2.8,-4.1,-5.6,-7.8,-10.8],
    [1570,-4.6,-1.9,-.46,0,-.44,-.91,-1.6,-3.35,-5.6,-8.2,-11.1],
    [1574,-4.5,-1.9,-.1,.65,.46,.31,-.31,-1.3,-3.55,-6.82,-11.3],
    [1579,-4.,-1.5,.1,.83,1.01,.85,.25,-1.67,-4.25,-7.6,-11.4],
    [1584,-2.8,-1.03,.6,.47,.5,.37,-.2,-2.2,-4.8,-7.95,-11.5],
    [1590,-5.95,-4.3,-2.62,-1.8,-1.4,-1.6,-2.6,-4.4,-6.6,-8.3,-10.4],
    [1595,-3.5,-3.,-2.82,-2.98,-3.2,-3.53,-4.1,-4.7,-5.5,-6.9,-9.2],
    [1604,-3.6,-2.9,-2.7,-2.5,-2.36,-2.32,-2.48,-2.92,-3.7,-5.1,-7.3],
])


def ocular(x,y,z):
    u,v=eye_uv(x,z)
    hi,lo,r=aperture(u,np.sign(x))
    depth=y-HEAD_ADVANCE
    w=depth-plane(u,v)-lens(u,v)
    radial=(np.sqrt((u/RX)**2+(v/RZ)**2+(w/RY)**2)-1.)*RY
    return u,v,hi,lo,r,radial,depth-globe(u,v),w


def cheek(p):
    x,y,z=p.T
    a=np.abs(x)
    u,v,hi,lo,r,radial,margin,w=ocular(x,y,z)
    b=lo-v
    edge=gate(b,1.82,7.36)
    reach=gate(z,1542,1556)*gate(z,1582,1573)
    reach*=gate(a,9.4,21.)*gate(a,63,46)*gate(y,95,111)
    reach*=edge*gate(radial,.63,2.32)
    # Feather the plane onto the independent nostril root.
    reach*=1.-gate(a,27.,16.)*gate(z,1555,1549)
    falloff=gate(r,1.13,.77)*gate(r,-.23,.07)
    roll=.78*g((b-2.03)/2.31)*falloff*gate(margin,1.13,4.19)
    roll*=gate(radial,.44,1.67)*gate(z,1551,1563)*gate(z,1579,1573)*gate(y,98,112)*gate(a,8,17)
    dy=.87*reach*(MALAR(a,z)-y)+roll
    return np.column_stack((np.zeros_like(dy),dy,np.zeros_like(dy)))


def lateral(p):
    x,y,z=p.T
    a=np.abs(x)
    s=.60*(a-56.)-.80*(y-110.)
    d=.80*(a-56.)+.60*(y-110.)
    u,v,hi,lo,r,radial,margin,w=ocular(x,y,z)
    near=gate(radial,.49,2.76)
    support=gate(s,-15.8,-4.18)*gate(s,30.,13.)
    support*=gate(z,1551,1567)*gate(z,1600,1591)
    # Keep the inside wall, the occluding edge and the outer tip anchored.
    support*=gate(d,-15.,-6.)*gate(a,40.,49.)
    support*=near
    # At the lid margin the displacement points mostly back into the socket.
    # Around the side, follow the 3/4 normal all the way to the temple.
    ratio=gate(s,-1.6,8.9)
    blend=gate(radial,1.96,4.35)
    ref=CREST(s,z)
    dd=(WING(s,z)-ref-blend*(d-ref))*.78*support
    dd-=.21*gate(s,-7.,-.5)*gate(s,7.5,1.)*g((v-3.)/2.87)*support
    da=.80*dd*ratio
    dy=(dd-.8*da)/.6
    return np.column_stack((np.sign(x)*da,dy,np.zeros_like(da)))


def tarsus(p,coefficients=None):
    x,y,z=p.T
    a=np.abs(x)
    u,v,hi,lo,r,radial,margin,w=ocular(x,y,z)
    # Follow the two preceding lid turns. Upper and lower margins have
    # different thickness and their supports meet at the medial corner.
    corner=.77+.95*(x<0)
    turn=(.447+.098*(x<0))*np.maximum(hi-corner,0.)*gate(r,.602,.996)
    h=v-hi+turn+.62*g((u-2.31)/10.55)*gate(r,.081,.31)
    b=lo-v+1.12*g((u+11.76)/6.94,(v+9.64)/4.17)
    edge=gate(a,8.,16.)*gate(a,63.,54.)*gate(v,24.,14.)*gate(v,-23.,-14.)
    edge*=gate(y,97.,107.)*gate(radial,.54,2.35)*gate(w,.7,5.01)
    arch=gate(r,-.07,.198)*gate(r,1.08,.86)
    # The upper tarsus rolls under the arch. Carry the upper orbital pad
    # down the outside rather than sharpening the dark eyelid edge.
    upper=1.52*g((h-1.75)/2.69)-.22*g((h-5.81)/2.68)
    upper+=1.28*g((h-9.31)/4.91)
    upper*=arch*gate(h,-2.,.12)
    upper+=1.21*g((u-14.3)/9.86,(h-1.99)/2.77)
    # Fuller lower tarsus below the iris. Taper toward the outer canthus.
    lower=(1.02*g((b-2.04)/3.08)-.06*g((b-5.91)/2.58))
    lower*=gate(r,.052,.353)*gate(r,1.047,.73)*gate(b,-2.1,.06)
    lower+=1.78*g((u-15.84)/7.43,(b-2.47)/3.1)*gate(b,-1.96,.14)
    h0=u+15.83
    medial=.83*g(h0/5.62,(v+8.67+.24*h0)/4.56)
    medial+=1.18*g((u+13.81)/7.98,(v-.19)/6.85)
    medial-=.57*g((u+11.95)/7.65,(v+5.31)/4.06)
    ku=gain('H02.upper',x,coefficients)
    kl=gain('H02.lower',x,coefficients)
    km=gain('H02.medial',x,coefficients)
    ke=gain('H02.edge',x,coefficients)
    dy=edge*(ku*upper+kl*lower+km*medial)
    # Round the anterior face where the upper and lower tarsus approach.
    plate=gate(margin,1.65,4.37)*gate(r,.56,.82)*gate(r,1.07,.948)
    zlift=kl*.54*g((b-1.12)/2.14)-ku*.41*g((h-1.58)/2.05)
    dz=zlift*plate*edge
    dx=-np.sign(x)*ke*.44*g((r-.985)/.067,(v-2.24)/4.95)*edge*gate(margin,1.41,4.36)
    return np.column_stack((dx,dy,dz))


def cant(p):
    # The temporal canthus has a narrow, oblique return around the globe.
    # Collapse only the last part of the old vertical rim toward its own
    # centre line. Follow the ocular wall in spheroidal coordinates.
    x,y,z=p.T
    u,v,hi,lo,r,radial,margin,w=ocular(x,y,z)
    centre=.92+.91*(x<0)
    window=gate(r,.797,.991)*gate(r,1.119,1.016)*gate(w,.21,3.12)
    window*=gate(y,88.,99.)*gate(np.abs(v-centre),7.86,3.45)
    dv=-.33*(v-centre)*window
    ww=np.sqrt(np.maximum(0.,w*w+(RY/RZ)**2*(v*v-(v+dv)**2)))
    dy=(ww-np.abs(w)+plane(u,v+dv)-plane(u,v)+lens(u,v+dv)-lens(u,v))*gate(margin,8.6,1.78)
    return np.column_stack((np.zeros_like(y),dy,dv))


def buccal(p):
    # Preserve the alar fold and the closed pockets. Carry the cheek
    # toward the lateral nasolabial plane, then around the oral pad.
    x,y,z=p.T
    a=np.abs(x)
    zone=gate(z,1480,1500)*gate(z,1567,1554)*gate(y,41.,86.)*gate(a,10.,22.)
    zone*=1.-gate(a,34.2,18.7)*gate(z,1515.,1528.8)*gate(z,1554.,1548.)
    zone*=gate(ocular(x,y,z)[5],.58,4.2)
    bone=g((a-43.15)/16.7,(z-1547-.21*(a-42))/17.32)
    turn=g((a-46.66+.18*(z-1525))/12.9,(z-1524-.55*(a-44))/16.95)
    pad=g((a-33.41+.28*(z-1518))/10.8,(z-1516.3)/14.4)
    dy=1.48*bone-1.08*turn+.93*pad
    # Support for the upper corner and a slight oblique turn near the ala.
    dy+=.52*g((a-22.1+.29*(z-1527))/13.31,(z-1527)/13.6)
    dy+=.22*g((a-22.74+.40*(z-1528))/8.02,(z-1524)/12.3)
    da=.82*bone-.67*turn
    return np.column_stack((np.sign(x)*da*zone,dy*zone,np.zeros_like(x)))


def oral(p):
    x,y,z=p.T
    xx,zz=lower_plane(x,z)
    a=np.abs(xx)
    r,meet,hi,lo=lips(xx,zz)
    centre=zz-meet
    zone=gate(z,1481.,1495.)*gate(z,1529.,1520.)*gate(y,102.,122.)*gate(a,47.,32.)
    # Preserve the apex and volume of the lip centre. Widen its support
    # toward both commissures without moving the mouth seam up or down.
    lateral=g((a-18.8)/8.67)
    upper=.93*g((centre-4.68)/4.52)+1.84*g((centre-2.22)/2.17)
    lower=2.04*g((centre+3.68)/3.23)
    dy=.71*(upper+lower)*lateral
    dy+=.76*g((a-24.6)/5.43,(centre-.59)/3.59)
    dy+=.72*g((a-28.6)/4.41,(centre-1.47)/3.21)
    dy-=.19*g((a-22.5)/6.04,centre/1.53)
    dy+=1.21*g((a-8.)/7.93,(zz-1522.1)/5.52)
    dy-=.77*g(a/4.65,(zz-1523.8)/4.43)
    # Fill the lower red lip transition selectively and cup the chin.
    dy+=1.15*g((a-13.6)/10.75,(centre+8.87)/4.72)
    dy-=.95*g(a/11.4,(centre+4.72)/4.19)
    return np.column_stack((np.zeros_like(x),dy*zone,np.zeros_like(x)))


def jaw(p):
    x,y,z=p.T
    a=np.abs(x)
    zone=gate(y,23.,69.)*gate(z,1463.,1477.)*gate(z,1532.,1511.)
    # Slightly rounded transition from the masseter into the floor of
    # the jaw. Avoid changing the ear base and occipital support.
    h=z-1497.1-.304*(a-50.)
    masseter=g((a-53.8)/15.61,h/16.8)
    da=-1.77*masseter-.94*g((a-42.6)/11.5,(h+9.9)/12.8)
    da+=1.14*g((a-23.8)/14.8,(z-1477.6)/10.6)
    da*=gate(a,7.,27.)
    dy=-1.17*masseter+1.87*g(a/18.6,(z-1485.6)/10.78)
    dy+=.83*g((a-20.4)/13.9,(z-1489.5)/11.3)
    dy-=.39*g(a/16.4,(z-1493.9)/3.91)
    return np.column_stack((np.sign(x)*da*zone,dy*zone,np.zeros_like(x)))



def apply(p,coefficients=None):
    validate(coefficients)
    x,y,z=p.T
    ids=np.flatnonzero((y>18.)&(z>1451.)&(z<1620.)&(np.abs(x)<78.))
    q=p[ids].copy()
    # Evaluate in a fixed dependency order, independently of the order
    # of the input keys. The two sides retain their own neutral guides.
    q+=offset('H03.malar',q,cheek(q),coefficients)
    q+=offset('H02.temple',q,lateral(q),coefficients)
    q+=tarsus(q,coefficients)
    q+=offset('H02.cant',q,cant(q),coefficients)
    q+=offset('H03.buccal',q,buccal(q),coefficients)
    q+=offset('H05.oral',q,oral(q),coefficients)
    q+=offset('H05.jaw',q,jaw(q),coefficients)
    d=q-p[ids]
    use=np.linalg.norm(d,axis=1)>1.e-5
    return ids[use],d[use]
