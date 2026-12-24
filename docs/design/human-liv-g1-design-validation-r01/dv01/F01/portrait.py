"""F01 | Cranial sections, closed orbit suspension, facial relief and pinna.
All sections and local curves are drawn here for the adult reference."""
import numpy as np
from field import sq, g, gate, loft, curve, union, cut, grid, shell, clean, fair, volume

EYE_Z = 1579.
CHIN = 1467.
# Local coordinates above the neck are shifted as one piece in the
# weight-bearing stance. The globe and the eyelid share this translation.
HEAD_ADVANCE = 16.82
# height, half-width, depth at widest point, central front/back and power
CRANIUM = curve([
    (1466.0,  1.1,101,102,100,2.2), (1467.5,11.2,100,108.7,91,2.27),
    (1472,20,94,113.9,74,2.28), (1479,30.2,82,116.5,49,2.31),
    (1488,42.27,60,117.2,22,2.31), (1496,52.47,35.04,117.86,4,2.3),
    (1505,59.36,24.12,118.01,-13.3,2.38), (1515,62.85,18.22,119.12,-23.,2.42),
    (1530,65.76,15.57,116.4,-41.41,2.43), (1549,69.13,14,115.6,-59.78,2.49),
    (1564,71.03,14,115.1,-70.47,2.47), (1582,70.66,14,111.6,-77.8,2.48),
    (1600,74.19,14,113.7,-81.47,2.5), (1617,76.23,13,113.15,-81.32,2.52),
    (1638,74.79,12,108.2,-77.42,2.45), (1654,70.11,11,102.2,-72.4,2.35),
    (1671,60.57,10,89,-62.5,2.33), (1684,47.54,9.3,72,-48,2.23),
    (1694,31.4,9.2,49,-28.3,2.09), (1698,18.4,9.1,31.4,-12.6,2.0),
    (1700,1.,9.,10.,8.,2.0)
],False)
NECK = curve([
    (1358,79,9,60,-57), (1378,69,9,59,-53), (1404,56,8,56,-50),
    (1433,49.58,9,53.8,-47.84), (1461,48.46,10,53.84,-45.68),
    (1485,48.97,11,60.2,-46.5), (1509,49.81,12,63,-50.14), (1543,47.6,11,64,-57.57)
])
BRIDGE = curve([
    (1516,0.,7.), (1524,.94,6.71), (1529,3.46,6.39),
    (1532,8.51,8.54), (1538,15.75,11.11), (1544,16.23,10.86),
    (1550,14.91,9.91), (1563,11.7,8.6), (1574,8.6,8.9),
    (1584,5.7,9.7), (1593,3.96,12.7), (1605,2.12,13.1), (1625,0.,16.)
], False)
# orbital aperture | skin follows the globe on either side of the opening
RX, RY, RZ = 27.36, 12.7, 17.8
EY = 89.53
EX = 33.35


def eye_uv(x, z):
    side = np.sign(x)
    u = np.abs(x) - EX - .36*(side < 0)
    v = z - EYE_Z - .21*(side < 0)
    return u, v


PUPIL_U, PUPIL_V = 1.67,.40
# Preserve the original registration point. The anterior normal of each
# iris faces forward while the temporal sclera follows the orbit behind it.
AXIAL = np.sqrt(1.-sq(PUPIL_U/RX)-sq(PUPIL_V/RZ))
AXIS_Y = EY-.301*PUPIL_U + .94*g(PUPIL_U/7.66,PUPIL_V/7.86) - 1.14


def plane(u,v):
    d = u-PUPIL_U
    w = v-PUPIL_V
    tilt = (RY/AXIAL)*(d*PUPIL_U/RX**2 + w*PUPIL_V/RZ**2)
    return AXIS_Y + tilt - .0147*sq(np.maximum(0.,d-1.)) + 1.94*gate(d,-5.,-20.)


def lens(u,v):
    return 1.14*g((u-PUPIL_U)/7.55,(v-PUPIL_V)/8.42)


def canthi(side):
    return -16.26, 23.85 + 1.94*(side<0)


def aperture(u, side):
    # Medial and lateral corners are at unequal heights.
    inner,outer = canthi(side)
    r = (u-inner)/(outer-inner)
    t = np.clip(r, 0., 1.)
    b = np.maximum(0, 4*t*(1-t))
    centre = -6.86 + 7.63*t + .95*(side<0)*t - 1.16*g(t/.149)
    up = centre + b**(.88-.26*t)*(11.73 + 3.76*(.5-t)) - .88*t*g((t-.08)/.17)
    up -= .81*b*g((t-.451)/.206)
    lo = centre - b**(.85-.37*t)*(6.34 + 1.81*(t-.5)) + .57*b*g((t-.43)/.249)
    return up, lo, r


def eye_sdf(x, y, z):
    u, v = eye_uv(x, z)
    hi, lo, r = aperture(u, np.sign(x))
    globe = (np.sqrt(sq(u/RX)+sq(v/RZ)+sq((y-plane(u,v)-lens(u, v))/RY))-1)*RY
    tunnel = cut(cut(v-hi, lo-v, .74), np.abs(r-.5)*40-20, .9)
    cavity = union(globe-.26, cut(tunnel, plane(u,v)+.75-y, .9), 1.15)
    return cavity


def lids(x, z, yf):
    u, v = eye_uv(x, z)
    hi, lo, r = aperture(u, np.sign(x))
    scale = gate(r, -.16, .12)*gate(r, 1.14, .84)
    v1, v2 = v-hi, lo-v
    # Shrink the frontal volume under the arch and soften the lateral canthus.
    yf = yf - 5.6*g((u-1)/22, (v-1)/12) - 1.65*g((u-24)/12, (v-4)/16)
    yf += 1.73*g((u+14)/6.4, (v+5)/6.8)
    globe = plane(u,v)+lens(u, v)+RY*np.sqrt(np.maximum(.015, 1-sq(u/RX)-sq(v/RZ)))
    contact = globe + 1.86 + .68*gate(v, -5, 5)
    target = contact + 1.77*g((v1-1.45)/2.03)
    radial = np.sqrt(sq(u/RX)+sq(v/RZ))
    # Follow the lower tarsus into the cheek. Below the lid the guide is
    # the tissue at the actual rim, not the receding bottom of the globe.
    tarsus = plane(u,lo)+lens(u,lo)+RY*np.sqrt(np.maximum(.04, 1-sq(u/RX)-sq(lo/RZ)))
    cheek = tarsus + 2.75 + .29*v2 + .59*g((v2-1.19)/2.18)
    target += (cheek-target)*gate(v2,-1.95,.63)
    edge = np.hypot(u/RX,np.maximum(v,lo)/RZ)
    falloff = gate(edge, 1.05, .77)*gate(v1, 8.73, 2)*gate(v2, 16.9, .91)
    blend = falloff*gate(r, -.21, 0)*gate(r, 1.20, .95)
    yf += (target-yf)*blend
    # Keep the globe fully enclosed both at the orbital corners and off-axis.
    lower_bound = globe+1.93
    yf += np.maximum(0,lower_bound-yf)*gate(radial,1.09,.92)
    yf -= .82*g((v1-4.3)/1.75)*scale*gate(r,.021,.24)
    yf += 2.16*g((v1-8.14)/4.44)*scale*gate(r,-.11,.14)
    yf -= .34*g((v2-4.84)/3.16)*scale
    yf += 1.08*g((v2-9.4)/6.87)*scale
    yf += .73*g((r+.013)/.167, (v+4.1)/5.12)
    skin_support = 1.-sq(u/30.54)-sq(v/21.76)
    lower = plane(u,v)+.71 + 14.91*np.sqrt(np.maximum(.05,skin_support))
    yf += (cut(yf,lower,2.2)-yf)*gate(skin_support,-.20,.10)
    yf += .87*g((v1-1.71)/1.73)*scale*gate(r,-.02,.17) + .76*g((v2-1.33)/1.43)*scale
    yf -= .32*g((u+15.72)/6.94,(v-3.1)/10.28)
    # Carry the bridge into the medial orbital rim. The iris normal and
    # lid edge retain their own directions, independent of this pad.
    pad = 102.17 + 6.91*gate(u,-6.12,-23.47)
    pad += 3.76*gate(v,-9.4,3.14)*gate(u,-5.19,-15.31)
    reach = gate(u,-3.,-13.)*gate(v,-21.,-12.)*gate(v,18.,8.)
    yf += (cut(yf,pad,2.56)-yf)*reach
    # Smooth the transition in transverse sections before forming the
    # aperture. Keep the true margin in the intersection with the globe.
    from scipy.ndimage import gaussian_filter1d
    smooth = gaussian_filter1d(yf,3.87,axis=0)
    yf += (smooth-yf)*.91*g((u+15.5)/9.81,(v+.14)/12.56)
    # The end of the outer lid is one continuous relief on the temporal
    # plane. Its height recedes into the skin as the margin narrows.
    relief = g((v-lash_curve(u,np.sign(x)))/1.08)
    yf += 1.46*relief*gate(r,.69,.955)*gate(r,1.119,.986)
    return yf


def brow(x, z):
    a = np.abs(x)
    h = (a-13.37)/(42.94+3.71*(x<0))
    tc = np.clip(h, 0, 1)
    # Horizontal head, broad oblique arch, tapered descending tail.
    high = 1595.57 + 5.81*tc + 2.31*g((tc-.72)/.235) - 6.43*gate(tc,.72,1.)**1.45
    high += .66*(x<0) + .84*gate(tc,.42,.94)*(x<0)
    half = (5.09-.44*tc-4.58*gate(tc,.62,1.08))*gate(tc,-.03,.09)**.24
    return cut(np.abs(z-high)-half, np.abs(h-.5-.036*(z-high)/5.3)*44.54-22.27, 1.42)


def lower_plane(x,z):
    # The portrait crop fixes the pupil-centred scale. The mouth, labiomental
    # fold and menton need different offsets in the projected lower face.
    v = z+6.24*gate(z,1538.,1484.)+.53*g((z-1517.)/12.)
    return x+1.15*gate(z,1540.,1518.),v


def actual_height(target):
    v = target
    for _ in range(8):
        v += target-lower_plane(0.,v)[1]
    return v


def lash_curve(u,side):
    hi,_,r = aperture(u,side)
    arc = 2.68 + .87*(side<0) + 123.*sq(r-1.004)
    return hi+.72 + (arc-hi-.72)*gate(r,.842,.985)


def lips(x, z):
    a = np.abs(x)
    t = a/29.45
    q = np.hypot(x,2.87)
    seam = 1511.24 + .72*g((q-8.95)/7.49) - .18*t*t - .53*g(a/6.56)
    span = np.maximum(0.,1.-t*t)
    peak = seam + span**.57*(7.36 + 1.96*g((q-6.53)/4.33) - 4.78*t*t)
    base = seam - 9.29*span**.71*(1.-.32*t*t) - .48*g((q-8.35)/5.12)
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
    h = 2.52*g(a/28.4,(z-1513)/18.94)
    h += 1.36*g((a-16.44)/11.61,(z-1516.2)/8.49)
    h += 1.12*g((a-4.71-.092*(1523-z))/3.46,(z-1524.1)/7.36)
    h -= .26*g(a/2.81,(z-1524)/5.26)
    h += 1.78*g(a/8.87,(z-1524.65)/6.18)
    h += (4.36*g((uz-.49)/.62)+1.02*g((uz-.81)/.38))*weight
    h += .78*g(a/5.86,(uz-.37)/.58)
    h += (5.38*g((lz-.45)/.65)+.86*g((lz-.71)/.42))*weight
    h += .62*g((a-7.3)/6.7,(lz-.53)/.54)
    h -= 1.84*g((z-seam)/(.96+.27*weight))*gate(t, 1.10,.79)
    h -= 2.29*g((a-28.84)/3.45,(z-1511.09)/3.37)
    h -= .64*g((a-29.64+.12*(z-1511))/2.3,(z-1513)/4.3)
    h -= 1.38*g(a/15.58,(z-1498.08)/4.83)
    h += 1.61*g(a/17.1,(z-1485)/8.45)
    return h


def features(x, z, yf):
    a = np.abs(x)
    # Zygomatic eminence, buccal plane, perioral pad, masseter turn.
    yf += 7.68*g((a-42.3)/21.35,(z-1556-.18*(a-39))/18.72)
    yf += 2.89*g((a-25)/17.5,(z-1548)/15.87)
    yf -= 1.97*g((a-46)/12.9,(z-1521-.53*(a-44))/16.7)
    yf += 1.63*g((a-38)/11.4,(z-1508)/10.7)
    yf -= 1.26*g((a-19.7+.41*(z-1533))/4.52, (z-1530)/11.6)
    yf -= .61*g((a-22+.36*(z-1505))/4.99,(z-1500)/8.7)
    yf += 3.85*g((a-29)/22., (z-1597-.122*(a-28))/11.59)
    yf -= 1.76*g((a-53)/13.34, (z-1606)/20.6)
    yf += 2.21*g((a-12.9-.12*(z-1593))/7.49,(z-1595)/10.13)
    yf += 1.43*g((a-10.45-.19*(z-1587))/5.37,(z-1587)/10.83)
    yf += 1.10*g((a-15)/13,(z-1623)/14.1)
    yf += .93*g((a-31)/15.4,(z-1595-.12*(a-24))/4.84)
    yf = lids(x,z,yf)
    # Continuous bony vault, cartilaginous bridge, tip, alar roll and columella.
    strength, width = BRIDGE(z)
    yf += strength*g(a/width)
    yf += 1.84*g(a/8.69,(z-1540.6)/6.83)
    yf += 2.13*g(a/4.24,(z-1533.26)/5.42)
    yf += 4.46*g((a-13.46)/5.66,(z-1537.71)/5.54)
    yf += 1.37*g((a-13.1)/4.36,(z-1542.13)/8.84)
    yf -= 1.46*g((a-18.61+.15*(z-1537))/2.42,(z-1537.4)/6.27)
    yf += .21*g((a-10.82)/5.35,(z-1531.1)/4.47)
    yf += muzzle(x,z)
    # A very low sculpted brow relief. Its materials are confined to the ridge.
    yf += .61*gate(brow(x,z), 1.97, -2.82)
    return yf


def nose_relief(x,y,z,cranial):
    # The alar base rolls under the bridge. A varying depth moves the wing
    # roots back from the tip, and keeps the floor of each nostril blind.
    a = np.abs(x)
    t = .18*(a-11.31)
    wing = (np.sqrt(sq((a-11.91)/6.79)+sq((y-119.56+.29*(a-11.91))/9.08)
                    +sq((z-1537.53-t)/5.93))-1)*6.13
    edge = union(wing,cranial,6.68)
    tip = (np.sqrt(sq(a/9.67)+sq((y-125.97+.038*a*a)/11.67)
                   +sq((z-1540.39-.022*a*a)/7.44))-1)*8.96
    return union(tip,edge,4.76)


def nose_void(x, y, z):
    # A blind pocket under each ala. Ellipse axis leans up and toward the skull.
    a = np.abs(x)-9.68
    depth = y-124.31
    height = z-1532.82-.197*a+.025*a*a
    u = .531*depth+.847*height
    v = -.847*depth+.531*height
    return (np.sqrt(sq(a/4.21)+sq(u/2.36)+sq(v/5.79))-1)*2.68


def pinna(x,y,z,cranial):
    # Inclined auricular frame. Posterior (w) and outward (d) rotate together.
    h = z-1558.08-.51*(x<0)
    wx = np.abs(x)-70.11
    wy = y+7.34+.144*h+2.74*gate(h,-2,-23)
    w = .486*wx-.874*wy
    d = .874*wx+.486*wy
    w0 = w - 1.38 - .134*h - 1.92*g((h-10)/13.75)
    r = 18.96 + 1.87*g((h-11)/13.5) - 3.46*gate(h,-4,-23)
    q = np.sqrt(sq(w0/r)+sq(h/33.37))
    helix = g((q-.856)/.147)*gate(w0+12.-.32*h,-6,4)
    bowl = 3.12*g((w0+3.3)/6.8,(h+.9)/8.72)
    rim = 3.4 + 3.12*g((h-2)/8.7) - .023*(h-3)
    anti = 5.32*g((w0-rim)/3.55,(h-.8)/14.17)
    anti += 3.97*g((w0-1.75+.57*(h-7))/3.11,(h-10)/7.61)
    anti += 2.82*g((w0+5.71)/6.16,(h-8.13-.25*w0)/2.47)
    anti += 1.71*g((w0-2.01)/7.18,(h-7.11+.36*w0)/2.33)
    scapha = 1.45*g((w0-10.9+.19*h)/2.15,(h-6.12)/12.16)
    tragus = 7.13*g((w0+8.48+.13*h)/3.69,(h+3.14)/4.56)
    antitragus = 3.71*g((w0-.73)/4.19,(h+11.77)/3.78)
    recess = 1.51*g((w0+4.97)/3.42,(h+6)/3.43)
    lobe = g((h+22.51)/8.52)
    mid = .014*h + .081*w + .18 - .31*lobe
    mid += 1.33*g((w0-10.)/8.07,(h-12.11)/11.78)
    front = 2.53 + .43*helix+anti+tragus+antitragus-bowl-recess-scapha + 2.11*lobe
    rear = -2.21-.36*helix+.16*anti-1.28*bowl-1.96*lobe
    panel = cut(d-mid-front, mid+rear-d, 1.75)
    shape = cut(panel,(q-1)*15.9,5.23)
    # Rounded rim rolls toward the fossa. Taper out above the lobule.
    arc = gate(h,-24,-10)*gate(w0+.43*h,-14,-6)
    tube = np.hypot((q-.834)*(18.06+.009*h*h),d-mid-2.17)
    tube -= (3.29+.72*g((h-12.)/11.44))*arc
    rolled = union(shape,tube,1.85)
    shape += (rolled-shape)*arc
    root = (np.sqrt(sq((w+5.21+.11*h)/12.69)+sq((h+2.38)/26.11)+sq((d+8.42)/9.29))-1)*9.12
    ear = union(union(shape,root,4.52),cranial,5.11)
    # One blind, curved concha with a turn under the tragus. The opening
    # changes width and direction continuously between the two crura.
    ww = w0+3.41+1.28*g((h+9.1)/4.23)+1.01*g((h-4.31)/4.26)-1.26*g((h+2.83)/3.81)
    rw = 6.26-.16*g((h+2.83)/3.91)+.47*g((h-4.31)/3.73)
    concha = (np.sqrt(sq(ww/rw)+sq((h+2.74+.11*ww)/10.17)+sq((d-4.12)/8.19))-1)*5.24
    return cut(ear,-concha,2.45)


def neck(x,y,z):
    r,c,f,b = NECK(z)
    a = np.abs(x)
    # Sternocleidomastoid and the dip above the jugular notch.
    ridge = 2.74*g((a-24.3-.304*(z-1436))/7.56,(z-1434)/75)
    ridge -= 1.4*g((a-13.3-.274*(z-1436))/7.7,(z-1434)/58)
    ridge += 1.71*g(a/9.48,(z-1444)/19)
    v = y-c-ridge*gate(y,12,33)
    radius = c-b + (f+b-2*c)*gate(v,-16.,16.)
    d = loft(x,v,r,radius,2.09,r)
    return cut(d,z-1567,20.0)


def head(x,y,z):
    original_z = z
    xface,z = lower_plane(x,z)
    raw = CRANIUM(z)
    fairing = sum(w*CRANIUM(z+j) for j,w in
                  ((-7.,.083),(-3.5,.242),(0.,.35),(3.5,.242),(7.,.083)))
    r,c,f,b,p = raw+(fairing-raw)*gate(z,1471.,1490.)*gate(z,1690.,1670.)
    r = r + .93*g((z-1517.)/28.)*gate(x,0.,-46.)
    yf0 = c+(f-c)*np.maximum(0.,1.-np.abs(x/r)**p)**(1/p)
    diff = features(xface,z,yf0.copy())-yf0
    yv = y-c-diff*gate(y,c,c+32)*gate(np.abs(x)/r,1.,.87)
    # The throat blends into the mandible while both fields are still
    # nonzero. Use one continuous distance scale across the coronal turn.
    span = np.minimum(18.,.28*np.minimum(f-c,c-b))
    radius = c-b+(f+b-2*c)*gate(yv,-span,span)
    d = loft(x, yv, r, radius, p, r)
    d = cut(d,1466.77-z,1.14)
    d = cut(d,z-1700,1.05)
    # The joint under the jaw stays anterior to the nape.
    z = original_z
    d = union(d, neck(x,y,z), 25.78)
    if z.max()>1516 and z.min()<1599:
        i = slice(np.searchsorted(y.ravel(), -51.),np.searchsorted(y.ravel(), 32.))
        d[:,i,:] = pinna(x,y[:,i,:],z,d[:,i,:])
    if z.max()>1555 and z.min()<1602:
        i = slice(np.searchsorted(y.ravel(), 62.),None)
        d[:,i,:] = cut(d[:,i,:],-eye_sdf(x,y[:,i,:],z),.95)
    if z.max()>1523 and z.min()<1555:
        i = slice(np.searchsorted(y.ravel(), 103.),None)
        d[:,i,:] = nose_relief(x,y[:,i,:],z,d[:,i,:])
        d[:,i,:] = cut(d[:,i,:],-nose_void(x,y[:,i,:],z),3.53)
    return d


def sculpt(scale=1.):
    half = grid(0, 21, .58*scale, 58, .68*scale, 86, .81*scale, 98, 1.5*scale)
    x = np.r_[-half[:0:-1],half]
    y = grid(-99,-47,1.9*scale,32,.78*scale,69,1.6*scale,91,1.0*scale,
             141,.62*scale,155,1.6*scale)
    z = grid(1421,1462,1.78*scale,1492,1.07*scale,1552,.60*scale,1609,
             .60*scale,1649,1.32*scale,1705,1.69*scale)
    p,t = clean(*shell(x,y,z,head))
    # Turn the hyoid plane upward from the menton to the anterior throat.
    # The chin, lip line and back of the cranium stay fixed.
    a,b,h = p.T
    p[:,2] += (2.88*gate(b,108,61)*gate(b,23,54)*gate(h,1433,1461)*
               gate(h,1504,1472)*gate(np.abs(a),58,25))
    # Blend the inferior alar margin into the subnasal plane. Keep the
    # deep, blind recess and its enclosing turn above this transition.
    a,b,h = p.T
    ridge = 1.82*g((np.abs(a)-9.51)/6.08,(h-1530.87-.196*(np.abs(a)-10.))/2.48)
    p[:,1] -= ridge*gate(b,104.,116.)*gate(b,132.,124.)
    # Round the menton's lowest cap only. The grid ends at a horizontal
    # sample there, while the visible undersurface must turn into the throat.
    from field import adjacency
    near = (b>36.)&(h<1495.)
    ids, local = np.unique(t[near[t].all(axis=1)],return_inverse=True)
    r = p[ids]
    A = adjacency(r,local.reshape(-1,3))
    alpha = .64*gate(r[:,1],42.,75.)*gate(r[:,2],1488.,1469.)
    w = 1./A.sum(axis=1).A
    for _ in range(38):
        r += alpha[:,None]*((A@r)*w-r)
    p[ids] = r
    # Use continuous curvature at the menton and vault, where closing the
    # final sampled ring by a plane leaves a visible change of slope.
    a,b,h = p.T
    offset = b-101.5+.014*sq(a)
    zone = gate(h,1473.,1467.)*gate(np.abs(a),26.,15.)
    zone *= gate(b,66.,79.)*gate(b,113.,106.)
    cap = 1460.87 + .0078*sq(a) + .000009*sq(sq(a))
    cap += .00846*sq(offset) + .000102*sq(sq(np.maximum(0.,offset)))
    p[:,2] += .95*zone*(cap-h)
    radius = sq(a)/174. + sq(b-9.07)/256.
    vault = 1700. - radius*(1.+.00742*radius)
    p[:,2] += gate(h,1683.,1695.)*(vault-h)
    print('Portrait',len(p),len(t),volume(p,t)/1e6)
    return p,t
