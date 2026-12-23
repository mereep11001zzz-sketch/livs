"""F01 | Cranial sections, closed orbit suspension, facial relief and pinna.
All sections and local curves are drawn here for the adult reference."""
import numpy as np
from field import sq, g, gate, loft, curve, union, cut, grid, shell, clean, fair, volume

EYE_Z = 1579.
CHIN = 1467.
# height, half-width, depth at widest point, central front/back and power
CRANIUM = curve([
    (1466.0,  1.1,101,102,100,2.2), (1467.5,11.2,100,108.7,91,2.27),
    (1472,20,94,113.9,74,2.28), (1479,30.2,82,116.5,49,2.31),
    (1488,41.75,64,116.8,24,2.27), (1496,50.43,46,117.36,9,2.21),
    (1505,56.07,32,117.5,-4,2.25), (1515,59.32,29,117.25,-12,2.31),
    (1530,63.,26,115.2,-27,2.34), (1549,65.8,22,114.8,-51,2.42),
    (1564,68.4,19,114.7,-65,2.43), (1582,67.7,16,111.2,-76,2.46),
    (1600,70.3,14,114,-80,2.52), (1617,72.3,13,111.7,-80,2.55),
    (1638,72.2,12,108.2,-77,2.47), (1654,68,11,102.2,-72.4,2.35),
    (1671,59.5,10,89,-62.5,2.33), (1684,47.2,9.3,72,-48,2.23),
    (1694,31.4,9.2,49,-28.3,2.09), (1698,18.4,9.1,31.4,-12.6,2.0),
    (1700,1.,9.,10.,8.,2.0)
],False)
NECK = curve([
    (1358,79,9,60,-57), (1378,69,9,59,-53), (1404,56,8,56,-50),
    (1433,48.3,9,54.9,-47.8), (1461,46.4,10,56,-45.8),
    (1485,47.1,11,60,-46.5), (1509,48,12,63,-50), (1543,45,11,64,-58)
])
BRIDGE = curve([
    (1516,0.,7.), (1524,0.,6.), (1529,2.63,6.1),
    (1532,9.67,8.1), (1538,19.55,10.82), (1544,18.3,10.6),
    (1550,15.8,9.4), (1563,11.7,8.6), (1574,8.6,8.9),
    (1584,5.7,9.7), (1593,4.36,12.1), (1605,1.4,12.5), (1625,0.,16.)
], False)
# orbital aperture | skin follows the globe on either side of the opening
RX, RY, RZ = 22.36, 12.7, 17.8
EY = 89.53
EX = 33.35


def eye_uv(x, z):
    side = np.sign(x)
    u = np.abs(x) - EX - .36*(side < 0)
    v = z - EYE_Z - .21*(side < 0)
    return u, v


def lens(u, v):
    return .53*g(u/7.2, v/7.4)


def aperture(u, side):
    # Medial and lateral corners are at unequal heights.
    r = (u+15.65)/(35.75+.80*(side<0))
    t = np.clip(r, 0., 1.)
    b = np.maximum(0, 4*t*(1-t))
    centre = -6.37 + 7.66*t + .53*(side<0)*t
    up = centre + b**.78*(9.93 + 2.26*(.5-t))
    lo = centre - b**.81*(4.65 + 2.03*(t-.5))
    return up, lo, r


def eye_sdf(x, y, z):
    u, v = eye_uv(x, z)
    hi, lo, r = aperture(u, np.sign(x))
    globe = (np.sqrt(sq(u/RX)+sq(v/RZ)+sq((y-EY+.301*u-lens(u, v))/RY))-1)*RY
    tunnel = cut(cut(v-hi, lo-v, .74), np.abs(r-.5)*36-18, .9)
    cavity = union(globe-.33, cut(tunnel, EY+2-y, .9), 1.15)
    return cavity


def lids(x, z, yf):
    u, v = eye_uv(x, z)
    hi, lo, r = aperture(u, np.sign(x))
    scale = gate(r, -.16, .12)*gate(r, 1.14, .84)
    v1, v2 = v-hi, lo-v
    # Shrink the frontal volume under the arch and soften the lateral canthus.
    yf = yf - 5.6*g((u-1)/22, (v-1)/12) - 1.65*g((u-24)/12, (v-4)/16)
    yf += 1.1*g((u+14)/5.3, (v+6)/5.2)
    globe = EY-.301*u+lens(u, v)+RY*np.sqrt(np.maximum(.015, 1-sq(u/RX)-sq(v/RZ)))
    contact = globe + 1.86 + .68*gate(v, -5, 5)
    target = contact + 1.17*g((v1-1.43)/1.58)+1.58*g((v2-1.51)/1.38)
    radial = np.sqrt(sq(u/RX)+sq(v/RZ))
    falloff = gate(radial, 1.04, .75)*gate(v1, 8, 2)*gate(v2, 10, 1.2)
    blend = falloff*gate(r, -.21, 0)*gate(r, 1.20, .95)
    yf += (target-yf)*blend
    # Keep the globe fully enclosed both at the orbital corners and off-axis.
    lower_bound = globe+1.93
    yf += np.maximum(0,lower_bound-yf)*gate(radial,1.06,.9)
    yf -= 1.26*g((v1-4.0)/1.31)*scale
    yf += 2.87*g((v1-7.31)/3.74)*scale
    yf -= 1.17*g((v2-3.97)/1.4)*scale
    yf += 1.04*g((v2-8.5)/4.8)*scale
    yf -= .67*g((r-.041)/.092, (v+5.8)/2.0)
    skin_support = 1.-sq(u/25.5)-sq(v/21.76)
    lower = EY-.295*u + 14.91*np.sqrt(np.maximum(.05,skin_support))
    yf += (cut(yf,lower,2.2)-yf)*gate(skin_support,-.20,.10)
    yf += .86*g((v1-1.61)/1.62)*scale + 1.08*g((v2-1.55)/1.17)*scale
    yf -= 1.38*g((u+15.13)/4.19,(v-3.1)/8.58)
    return yf


def brow(x, z):
    a = np.abs(x)
    h = (a-12.35)/45.0
    tc = np.clip(h, 0, 1)
    # Horizontal head, broad oblique arch, tapered descending tail.
    high = 1597.86 + 7.15*tc + 2.6*g((tc-.69)/.235) - 8.3*gate(tc,.72,1.)**1.5
    high += .66*(x<0) - .53*gate(tc,.4,.9)*(x>0)
    half = (5.1-.6*tc-4.37*gate(tc,.65,1.07))*gate(tc, -.056,.13)**.39
    return cut(np.abs(z-high)-half, np.abs(h-.5)*45-22.5, 1.25)


def lips(x, z):
    a = np.abs(x)
    t = a/26.65
    seam = 1510.68 + 1.28*g((a-8.9)/6.4) + 1.06*t*t - .12*g(a/4.6)
    peak = 1517.7 + 2.06*g((a-5.95)/4.54) - 6.08*t**2.1
    base = 1501.8 + .42*g(a/3.9) + 9.84*t*t
    return t, seam, peak, base


def muzzle(x, z):
    a = np.abs(x)
    t, seam, peak, base = lips(x, z)
    up = np.maximum(peak-seam, 1.7)
    lo = np.maximum(seam-base, 1.95)
    uz = (z-seam)/up
    lz = (seam-z)/lo
    weight = gate(t, 1.018,.41)
    # Orbicular pad, philtrum pillars and a recess below the lower lip.
    h = 2.17*g(a/25.5,(z-1513)/16.5)
    h += 1.32*g((a-4.75-.103*(1523-z))/2.88,(z-1524)/6.65)
    h -= .58*g(a/2.58,(z-1524)/5.46)
    h += (4.49*g((uz-.45)/.56)+.92*g((uz-.84)/.22))*weight
    h += .75*g(a/5.7,(uz-.21)/.42)
    h += (5.19*g((lz-.45)/.57)+.62*g((lz-.75)/.35))*weight
    h += .62*g((a-7.3)/6.7,(lz-.53)/.54)
    h -= 2.39*g((z-seam)/(.72+.24*weight))*gate(t, 1.08,.79)
    h -= 2.12*g((a-26.3)/3.05,(z-1511.36)/2.79)
    h -= .64*g((a-27.5+.12*(z-1511))/2.3,(z-1513)/4.3)
    h -= 2.07*g(a/15.58,(z-1498.08)/3.95)
    h += 1.61*g(a/17.1,(z-1485)/8.45)
    return h


def features(x, z, yf):
    a = np.abs(x)
    # Zygomatic eminence, buccal plane, perioral pad, masseter turn.
    yf += 5.78*g((a-42.3)/19.36,(z-1557-.195*(a-39))/13.95)
    yf += 2.15*g((a-25)/17.5,(z-1548)/14.88)
    yf -= 3.22*g((a-46)/10.2,(z-1521-.53*(a-44))/15.8)
    yf += 1.63*g((a-38)/11.4,(z-1508)/10.7)
    yf -= .99*g((a-19.7+.41*(z-1533))/4.82, (z-1530)/10.4)
    yf -= .61*g((a-22+.36*(z-1505))/4.99,(z-1500)/8.7)
    yf += 5.44*g((a-29)/23., (z-1597-.122*(a-28))/9.32)
    yf -= 1.76*g((a-53)/13.34, (z-1606)/20.6)
    yf += 3.58*g((a-12.9-.12*(z-1593))/4.52,(z-1595)/8.63)
    yf += 1.70*g((a-10.45-.19*(z-1587))/3.32,(z-1587)/9.32)
    yf += 1.10*g((a-15)/13,(z-1623)/14.1)
    yf += .93*g((a-31)/15.4,(z-1595-.12*(a-24))/4.84)
    yf = lids(x,z,yf)
    # Continuous bony vault, cartilaginous bridge, tip, alar roll and columella.
    strength, width = BRIDGE(z)
    yf += strength*g(a/width)
    yf += 4.71*g(a/7.96,(z-1540.3)/5.7)
    yf += 1.68*g(a/4.05,(z-1533.76)/4.17)
    yf += 9.56*g((a-13.08)/4.76,(z-1537.44)/4.71)
    yf += 1.67*g((a-13.1)/4.36,(z-1542.13)/8.84)
    yf -= 1.93*g((a-17.94+.17*(z-1537))/2.35,(z-1537.4)/5.6)
    yf -= 1.32*g((a-11.3)/4.,(z-1531.5)/2.38)
    yf += muzzle(x,z)
    # A very low sculpted brow relief. Its materials are confined to the ridge.
    yf += 1.33*gate(brow(x,z), .85, -2.26)
    return yf


def nose_void(x, y, z):
    # A blind pocket under each ala. Ellipse axis leans up and toward the skull.
    a = np.abs(x)-8.9
    depth = y-125.1
    height = z-1534.49-.145*a
    u = .32*depth+.947*height
    v = -.947*depth+.32*height
    return (np.sqrt(sq(a/3.66)+sq(u/1.84)+sq(v/6.01))-1)*2.68


def pinna(x, y, z):
    # Inclined local frame of the auricle, mirrored in anatomy; the upper pole
    # and antihelix position differ a little to accommodate the two sides.
    h = z-1557.4-.51*(x<0)
    wx = np.abs(x)-70.1
    wy = y-17.38+.102*h
    w = .494*wx-.869*wy
    d = .869*wx+.494*wy
    w0 = w - 1.64 - .094*h - 1.53*g((h-11)/9)
    r = 15.6 + 1.64*g((h-10)/10.8) - 4.39*gate(h,-2,-22)
    q = np.sqrt(sq(w0/r)+sq(h/28.2))
    # Rolled helix, fossa, bifurcating antihelix, bowl, tragus and lobe.
    helix = 4.13*g((q-.852)/.126)*gate(w0+12.-.32*h,-6,4)
    bowl = 4.27*g((w0+3.3)/6.8,(h+.9)/8.72)
    rim = 3.4 + 3.12*g((h-2)/8.7) - .023*(h-3)
    anti = 3.32*g((w0-rim)/2.63,(h-.8)/14.2)
    anti += 2.31*g((w0-1.75+.57*(h-7))/2.3,(h-10)/5.94)
    anti += 1.17*g((w0+5.16)/6.16,(h-6.3-.41*w0)/2.22)
    tragus = 5.03*g((w0+10.2)/3.86,(h+4.05)/4.65)
    antitragus = 2.68*g((w0-1.35)/4.3,(h+11.85)/3.3)
    recess = 1.51*g((w0+4.97)/3.42,(h+6)/3.43)
    lobe = g((h+22)/5.35)
    mid = -.022*h + .041*w - .26 - 1.12*lobe
    front = 2.73 + helix+anti+tragus+antitragus-bowl-recess + 1.79*lobe
    rear = -3.39-.72*helix-.42*anti-.94*bowl-2.3*lobe
    panel = cut(d-mid-front, mid+rear-d, 1.75)
    shape = cut(panel,(q-1)*15.9,4.16)
    # The side wall slopes into the mastoid, behind the visible outer folds.
    root = (np.sqrt(sq((w+5.8)/8.13)+sq((h+.45)/20.7)+sq((d+6.7)/6.58))-1)*7.45
    return union(shape,root,3.62)


def neck(x,y,z):
    r,c,f,b = NECK(z)
    a = np.abs(x)
    # Sternocleidomastoid and the dip above the jugular notch.
    ridge = 2.74*g((a-24.3-.304*(z-1436))/7.56,(z-1434)/75)
    ridge -= 1.4*g((a-13.3-.274*(z-1436))/7.7,(z-1434)/58)
    ridge += 1.71*g(a/9.48,(z-1444)/19)
    d = loft(x,y-c-ridge*gate(y,12,33),r,np.where(y>c,f-c,c-b),2.09)
    return cut(d,z-1567,20.0)


def head(x,y,z):
    r,c,f,b,p = CRANIUM(z)
    yf0 = c+(f-c)*np.maximum(0.,1.-np.abs(x/r)**p)**(1/p)
    diff = features(x,z,yf0.copy())-yf0
    yv = y-c-diff*gate(y,c,c+32)*gate(np.abs(x)/r,1.,.87)
    d = loft(x, yv, r,np.where(y>c,f-c,c-b), p)
    d = cut(d,1466.77-z,1.14)
    d = cut(d,z-1700,1.05)
    # The joint under the jaw stays anterior to the nape.
    d = union(d, neck(x,y,z), 19.36)
    if z.max()>1522 and z.min()<1592:
        i = slice(np.searchsorted(y.ravel(), -23.),np.searchsorted(y.ravel(), 46.))
        d[:,i,:] = union(d[:,i,:],pinna(x,y[:,i,:],z),3.72)
    if z.max()>1555 and z.min()<1602:
        i = slice(np.searchsorted(y.ravel(), 62.),None)
        d[:,i,:] = cut(d[:,i,:],-eye_sdf(x,y[:,i,:],z),.95)
    if z.max()>1523 and z.min()<1549:
        i = slice(np.searchsorted(y.ravel(), 103.),None)
        d[:,i,:] = cut(d[:,i,:],-nose_void(x,y[:,i,:],z),1.72)
    return d


def sculpt(scale=1.):
    half = grid(0, 21, .58*scale, 58, .68*scale, 86, .81*scale, 98, 1.5*scale)
    x = np.r_[-half[:0:-1],half]
    y = grid(-99,-23,1.9*scale,43,.84*scale,69,1.6*scale,91,1.0*scale,
             141,.62*scale,155,1.6*scale)
    z = grid(1421,1462,1.78*scale,1492,1.07*scale,1552,.60*scale,1609,
             .60*scale,1649,1.32*scale,1705,1.69*scale)
    p,t = clean(*shell(x,y,z,head))
    print('Portrait',len(p),len(t),volume(p,t)/1e6)
    return p,t
