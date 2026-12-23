"""F01 | Articulated, relaxed hands and weight-bearing feet.
Coordinates are local to each palm and foot. No external template is loaded."""
import numpy as np
from field import sq, g, gate, curve, loft, cut, union, shell, grid, clean
from figure import arm,leg


PALM = curve([
    (749,8,5,8,6,4), (756,6,4,24,11.6,10.8),
    (764,4.6,4.53,34.2,14.45,14.35), (776,4.1,5.37,38.9,16.1,16.3),
    (791,4.3,4.28,38.4,15.98,17.6), (811,3.7,2.89,35.3,16.2,17.9),
    (828,1.4,.84,31.1,17.97,18.19), (841,-.61,.16,28.69,20,18.71),
    (854,-2.5,-.6,26.9,20.4,20.5)
],False)
# In each row: thumbward, dorsal, height, transverse and sagittal radii.
FINGERS = {
    'index': [
        (31.6,2.6,781,9.9,11.36),(32.4,4,764,9.54,10.03),
        (33.7,3.2,746.6,8.22,8.91),(34.3,1.3,728.6,8.89,9.15),
        (34.8,-5,717.3,7.8,8.14),(34.9,-12.3,706.6,7.86,7.83),
        (35.2,-18.8,698.4,7.36,7.72),(35.7,-24.8,692.1,7.03,6.36)],
    'middle': [
        (11.7,7,781,10.1,11.68),(12.5,7.3,762,9.43,10.51),
        (13.2,6.26,741.1,8.78,9.37),(13.45,1.46,724.3,9.03,9.22),
        (13.7,-4.8,712.8,8.07,8.42),(14.1,-14.97,701.3,7.96,8.27),
        (14.6,-23.55,692.64,7.5,7.8),(14.9,-30.24,686.5,7.09,6.63)],
    'ring': [
        (-8.6,6.52,784,9.73,11.16),(-7.8,7.42,766,9.14,9.95),
        (-7.1,4.6,746.8,8.21,8.68),(-6.9,-.92,730.4,8.54,8.68),
        (-6.65,-8.1,719.5,7.56,7.79),(-6.12,-16.41,708.3,7.69,7.56),
        (-5.72,-25.6,699.27,7.18,7.31),(-5.3,-32.28,694,6.7,6.13)],
    'little': [
        (-26.98,2.64,793.71,8.97,10.31),(-26.46,2.52,776.78,8.52,9.18),
        (-26.,-.83,761.52,7.44,7.98),(-25.92,-6.68,746.78,7.59,8.01),
        (-25.86,-12.9,737.21,6.76,7.14),(-25.4,-20.08,729.9,6.79,7.24),
        (-24.96,-27.19,723,6.22,6.26),(-24.65,-33,718.51,5.87,5.26)],
    'thumb': [
        (20.,-9,815,16.57,14.18),(29.4,-13.8,804,15.87,13.19),
        (40.4,-19.7,789.3,12.87,11.54),(45.25,-22.74,779.6,11.57,10.71),
        (48.05,-24.59,771.3,10.31,10.08),(51.14,-25.6,762.6,10.06,9.7),
        (54.12,-25.76,755.6,9.42,9.84),(56.03,-26.31,749.3,8.62,8.96)]
}
FOOT = curve([
    (-67,1,2.3,32,34,30),(-65,.6,10.6,30.6,43,19),
    (-59,.43,20.61,30.8,54.44,5),(-47,.24,28.85,31.6,62,-2.9),
    (-33,.24,31.75,33,68,-3.4),(-17,.85,32.5,33.1,74,-3.2),
    (0,2.61,31.72,34,82,-1.5),(24,5.83,31.09,31.87,81.2,1.5),
    (45,6.2,32.9,29.88,70.43,2.61),(68,5.38,37.48,27.02,56.71,1.86),
    (87,3.74,43.84,23.28,47.38,-1.12),(105,2.11,48.34,20.98,41.69,-3.21),
    (120,1.11,48.39,19.58,37.61,-2.77),(133,-5.94,40.39,17.94,34.1,.12),
    (144,-15.2,28.75,16.85,29.3,4.54),(151,-24.66,12.91,15.82,21.54,10.25),
    (154,-27.,4.,16.,18.,14.)
], False)
TOES = {
    '1':[(-29.04,122,16.72,16.96,17.48),(-30.19,139.2,15.81,15.34,15.96),
         (-30.11,152.21,14.12,13.01,13.49),(-29.69,164.34,13.27,13.38,14.18),
         (-29.2,175.82,12.48,12.21,13.41)],
    '2':[(-7.67,126.,16.6,11.72,15.54),(-6.3,140.,14.98,9.36,12.7),
         (-5.43,154.1,13.88,8.34,11.28),(-5.52,165.14,11.03,8.17,10.94),
         (-5.33,175.01,9.12,8.37,10.22)],
    '3':[(10.54,120.33,15.81,10.97,14.59),(11.76,134.61,14.31,9.1,11.83),
         (12.87,147.62,12.52,7.98,11.27),(13.11,158.56,10.37,7.74,10.26),
         (12.81,167.08,8.73,7.9,9.84)],
    '4':[(27.5,112.6,15.2,10.32,13.92),(29.04,128.36,13.34,8.83,11.22),
         (30.44,141.1,11.54,7.41,10.1),(30.67,151.07,9.77,7.4,9.9),
         (30.2,157.5,8.26,7.3,9.19)],
    '5':[(40.6,101.6,14.1,9.89,13.6),(43.85,115.68,12.97,8.13,11.86),
         (45.5,126.6,10.34,7.51,10.1),(46.36,136.1,8.49,7.1,9.62),
         (46.25,143.35,7.26,6.97,8.49)]
}


def sweep(u,v,w,points,toe=False):
    # Project onto each phalangeal segment. Interpolate both thicknesses and
    # soften the transition only around a true joint. Avoid tangled webs.
    d = None
    for aa,bb in zip(points,points[1:]):
        x,y,z,ru,rv = aa
        dx,dy,dz,du,dv = np.subtract(bb,aa)
        along = np.clip(((u-x)*dx+(v-y)*dy+(w-z)*dz)/(dx*dx+dy*dy+dz*dz),0,1)
        r = ru+du*along
        h = rv+dv*along
        a = (u-x-dx*along)/r
        b = (v-y-dy*along)/(r if toe else h)
        c = (w-z-dz*along)/h
        val = (np.sqrt(a*a+b*b+c*c)-1)*(.5*(r+h))
        d = val if d is None else union(d,val,.91)
    return d


def palm_angle(z):
    return np.deg2rad(11.5*gate(z,850,778))


def hand(x,y,z):
    angle = palm_angle(z)
    co,si = np.cos(angle),np.sin(angle)
    u = (y-35)*co-(x-247)*si
    v = (x-247)*co+(y-35)*si
    uc,vc,width,outer,inner = PALM(z)
    dorsal = 1.62*g((u-10.6)/13.9,(z-773.32)/14.7)
    palm = 4.68*g((u-18.1)/15.73,(z-806.3)/24.4)
    palm += 3.14*g((u+22.2)/13.57,(z-794.3)/23.98)
    palm += 2.32*g((u-1.97)/28.5,(z-773.4)/10.93)
    palm -= 1.72*g(u/12.74,(z-790.6)/12.32)
    for k,pts in FINGERS.items():
        if k=='thumb':
            continue
        a,b,c = pts[1][:3]
        dorsal += 1.31*g((u-a)/6.11,(z-c-3)/8.22)
        dorsal += .98*g((u-a*(1.-.005*(z-c)))/3.35,(z-c-32)/33.23)
        palm += 1.35*g((u-a)/5.14,(z-c-7)/8.63)
    vv = v-vc-dorsal*gate(v,3,14)+palm*gate(v,0,-11)
    d = loft(u-uc,vv,width,np.where(v>vc,outer,inner),2.36)
    d = cut(d,749.4-z,8.51)
    for k,pts in FINGERS.items():
        if z.min()>pts[0][2]+24 or z.max()<pts[-1][2]-16:
            continue
        finger = sweep(u,v,z,pts)
        if k=='thumb':
            blend = .46 + 10.72*gate(z,769,800)
        else:
            blend = .21 + 6.85*gate(z,pts[1][2]-12,pts[1][2]+5)
        d = union(d,finger,blend)
    return d*(1.-gate(z,829,849))+arm(x,y,z)*gate(z,829,849)


def yaw(side):
    return np.deg2rad(8.15 if side>0 else 9.15)


def foot(x,y,z,side):
    co,si = np.cos(yaw(side)),np.sin(yaw(side))
    u,v = (x-126.)*co-y*si, (x-126.)*si+y*co
    uc,width,mid,top,base = FOOT(v)
    # Medial arch, plantar pads and dorsal extensor lines.
    arch = 17.1*g((u+19.1)/24.1,(v-46.9)/41.4)
    arch += 2.74*g((u+4.0)/41.7,(v-137.5-.23*u)/10.3)
    arch += 1.58*g((u-21.4)/15.7,(v-55.1)/30.8)
    dorsum = 4.71*g((u+11.12)/18.88,(v-63.7)/32.69)
    dorsum -= 3.54*g((u-28.57)/21.58,(v-64.5)/24.68)
    for pts in TOES.values():
        a = pts[0][0]
        dorsum += 1.17*g((u-a*(.6+.004*(v-50)))/4.69,(v-103.6)/33.1)
    zv = z-mid-arch*gate(z,mid+7,mid-16)-dorsum*gate(z,mid,top)
    d = loft(u-uc,zv,width,np.where(z>mid,top-mid,mid-base),2.34)
    d = cut(d,-66.7-v,3.8)
    d = cut(d,v-153.7,4.4)
    for k,pts in TOES.items():
        if z.min()>41.:
            break
        toe = sweep(u,v,z,pts,True)
        blend = .35+5.9*gate(v,pts[1][1]+12,pts[1][1]-8)
        d = union(d,toe,blend)
    ankle = cut(leg(x,y,z),32.4-z,19.)
    d = union(d,ankle,22.8)
    return d


def hands(step=1.16):
    x = grid(184,293,step)
    y = grid(-27,125,step)
    z = grid(665,810,step,837,step*1.26,851.5,step*1.64)
    p,t = clean(*shell(x,y,z,hand))
    return [(p,t),(p*np.array([-1.,1.,1.]),t[:,::-1])]


def feet(step=1.46):
    x = grid(45,228,step)
    y = grid(-83.,84.,step*1.2,201,step*.89)
    z = grid(-14.,38.,step*.85,87.,step*1.27,147.,step*1.68)
    return [clean(*shell(x,y,z,lambda i,j,k:foot(i,j,k,sign)))
            if sign==1 else mirror(clean(*shell(x,y,z,lambda i,j,k:foot(i,j,k,sign))))
            for sign in (1,-1)]


def mirror(part):
    p,t = part
    return p*np.array([-1.,1.,1.]),t[:,::-1]


def centres():
    hands,feet = {},{}
    for sign,suffix in [(1,'.R'),(-1,'.L')]:
        for key,pts in FINGERS.items():
            indices = (0,2,5,7) if key=='thumb' else (1,3,5,7)
            u,v,z = np.array([pts[i] for i in indices]).T[:3]
            a = palm_angle(z)
            x = sign*(247.+v*np.cos(a)-u*np.sin(a))
            y = 35.+v*np.sin(a)+u*np.cos(a)
            hands[key+suffix] = np.column_stack((x,y,z)).round(4).tolist()
        for key,pts in TOES.items():
            indices = (0,2,4) if key=='1' else (0,2,3,4)
            u,v,z = np.array([pts[i] for i in indices]).T[:3]
            a = yaw(sign)
            x = sign*(126.+u*np.cos(a)+v*np.sin(a))
            y = v*np.cos(a)-u*np.sin(a)
            feet[key+suffix] = np.column_stack((x,y,z)).round(4).tolist()
    return dict(fingers=hands,toes=feet)
