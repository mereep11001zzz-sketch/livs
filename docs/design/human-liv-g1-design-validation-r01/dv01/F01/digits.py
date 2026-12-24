"""F01 | Articulated, relaxed hands and weight-bearing feet.
Coordinates are local to each palm and foot. No external template is loaded."""
import numpy as np
from field import sq, g, gate, curve, loft, cut, union, shell, grid, clean
from figure import arm,leg,relaxed


PALM = curve([
    (749,8,4.2,17,5,4), (756,6,3.1,30.6,9.95,10.62),
    (764,5.3,3.89,36.38,12.92,13.86), (776,4.7,5.12,38.36,14.74,15.38),
    (791,4.3,4.28,38.4,15.12,16.56), (811,3.7,2.89,35.3,16.2,17.9),
    (828,1.4,.84,31.1,17.97,18.19), (841,-.61,.16,28.69,20,18.71),
    (854,-2.5,-.6,26.9,20.4,20.5)
],False)
# In each row: thumbward, dorsal, height, transverse and sagittal radii.
FINGERS = {
    'index': [
        (31.6,2.6,781,9.9,11.36),(32.4,3.75,764,9.54,11.34),
        (33.94,2.7,746.6,8.12,8.81),(35.4,-1.54,728.6,8.79,9.02),
        (36.1,-6.19,717.3,7.53,8.02),(36.57,-12.91,706.6,7.89,7.84),
        (37.1,-18.74,698.4,7.8,7.74),(37.53,-23.25,692.1,7.48,6.95)],
    'middle': [
        (11.7,7,781,10.1,11.68),(12.5,6.46,762,9.43,11.97),
        (13.2,5.94,741.1,8.53,9.18),(13.81,.42,724.3,9.06,9.26),
        (14.3,-5.88,712.8,7.83,8.14),(14.52,-14.99,701.3,8.19,8.23),
        (14.61,-23.21,692.64,7.95,7.77),(14.82,-29.46,686.5,7.72,7.13)],
    'ring': [
        (-8.6,6.52,784,9.73,11.16),(-7.8,6.46,766,9.14,11.34),
        (-7.46,4.25,746.8,8.03,8.66),(-7.53,-1.82,730.4,8.52,8.71),
        (-7.51,-8.32,719.5,7.42,7.68),(-7.32,-16.61,708.3,7.88,7.59),
        (-7.07,-24.34,699.27,7.54,7.35),(-6.65,-30.05,694,7.15,6.78)],
    'little': [
        (-26.27,4.41,790.71,8.97,10.67),(-26.03,4.38,773.18,8.52,10.45),
        (-26.71,2.04,757.67,7.22,7.82),(-26.7,-3.36,742.31,7.51,7.97),
        (-26.41,-9.39,732.54,6.59,7.15),(-26.02,-15.68,724.65,6.92,7.13),
        (-25.39,-22.04,717.38,6.43,6.55),(-24.73,-26.04,712.29,6.14,6.01)],
    'thumb': [
        (20.,-11.43,815,16.2,14.08),(29.4,-16.38,804,14.53,12.79),
        (40.4,-20.44,789.3,11.37,10.83),(45.78,-22.48,779.6,10.27,10.03),
        (49.67,-23.86,771.3,9.28,9.31),(53.41,-24.64,762.6,9.39,9.21),
        (56.46,-25.36,754.1,8.78,9.16),(58.81,-26.81,746.1,8.26,8.51)]
}
FOOT = curve([
    (-67,1,2.3,32,34,30),(-65,.6,10.6,30.6,43,19),
    (-59,.43,20.61,30.8,55.86,5),(-47,.24,28.85,31.6,69.31,-2.9),
    (-33,.24,31.75,33,78.13,-3.4),(-17,.85,32.5,33.1,84.87,-3.2),
    (0,2.61,31.72,34,86.87,-1.5),(24,5.83,31.09,31.87,81.2,1.5),
    (45,6.2,32.9,29.88,70.43,2.61),(68,5.38,37.48,27.02,56.71,1.86),
    (87,3.74,43.84,23.28,47.38,-1.12),(105,2.11,48.34,20.98,41.69,-3.21),
    (120,1.11,48.39,19.58,37.61,-2.77),(133,-5.94,40.39,17.94,34.1,.12),
    (144,-15.2,28.75,16.85,29.3,4.54),(151,-24.66,12.91,15.82,21.54,10.25),
    (154,-27.,4.,16.,18.,14.)
], False)
TOES = {
    '1':[(-29.04,122,16.72,16.96,17.48),(-30.19,139.2,15.81,15.34,15.96),
         (-30.11,152.21,14.12,13.01,13.49),(-29.69,164.34,13.27,13.38,14.18),
         (-28.91,177.57,12.25,12.47,13.81)],
    '2':[(-7.67,126.,16.6,11.72,15.54),(-6.3,140.,14.98,9.36,12.7),
         (-5.75,154.1,14.49,8.34,11.31),(-5.31,165.14,10.95,7.77,10.92),
         (-5.33,175.01,9.12,8.37,10.22)],
    '3':[(10.54,120.33,15.81,10.97,14.59),(11.76,134.61,14.31,9.1,11.83),
         (12.87,147.62,13.49,8.17,11.33),(13.11,157.56,10.28,7.32,10.26),
         (12.83,165.68,8.71,7.81,9.89)],
    '4':[(27.5,112.6,15.2,10.32,13.92),(29.04,128.36,13.34,8.83,11.22),
         (30.44,139.36,12.58,7.71,10.47),(30.67,147.11,9.62,6.82,9.74),
         (30.33,153.32,8.31,7.23,9.49)],
    '5':[(40.6,101.6,14.1,9.89,13.6),(43.85,115.68,12.97,8.13,11.86),
         (45.66,123.52,11.61,7.56,10.43),(46.71,130.47,8.78,6.63,9.51),
         (46.88,135.95,7.31,6.98,8.77)]
}


def sweep(u,v,w,points,toe=False,thumb=False):
    # Orthogonal sections travel along a smooth phalangeal centreline.
    # The dorsal quadrant is cut back at the distal joint, including a low
    # nail fold in the same field. Nothing is layered on top of the skin.
    from scipy.interpolate import CubicSpline, PchipInterpolator
    from field import unit
    path = np.array(points)
    centres = path[:,:3]
    distances = np.linalg.norm(np.diff(centres,axis=0),axis=1)
    knots = np.r_[0.,np.cumsum(distances)]
    curve = CubicSpline(knots,centres,bc_type='natural')
    widths = PchipInterpolator(knots,path[:,3:])
    grid = np.broadcast_arrays(u,v,w)
    pad = path[:,3:].max()+14.
    keep = np.ones(grid[0].shape,dtype=bool)
    for coord,reference in zip(grid,centres.T):
        keep &= (coord>reference.min()-pad)&(coord<reference.max()+pad)
    result = np.full(keep.shape,40.)
    if not keep.any():
        return result
    positions = np.column_stack([a[keep] for a in grid])
    if toe:
        t = np.interp(positions[:,1],centres[:,1],knots)
    else:
        t = np.interp(-positions[:,2],-centres[:,2],knots)

    def dot(a,b):
        return np.einsum('ij,ij->i',a,b)

    for _ in range(3):
        d = curve(t,1)
        t = np.clip(t+dot(positions-curve(t),d)/dot(d,d),0.,knots[-1])
    offset = positions-curve(t)
    tangent = unit(curve(t,1))
    transverse = unit(np.array([1.,0.,0.])-tangent*tangent[:,:1])
    dorsal = np.cross(transverse,tangent)
    if thumb:
        turn = (.42+.976*gate(t,0.,knots[-1]))[:,None]
        transverse,dorsal = (transverse*np.cos(turn)-dorsal*np.sin(turn),
                              transverse*np.sin(turn)+dorsal*np.cos(turn))
    a,b,c = [dot(offset,q) for q in (transverse,dorsal,tangent)]
    remainder = knots[-1]-t-c
    rx,ry = widths(t).T
    tip = path[-1,3]
    distal = gate(remainder,2.78*tip,.33*tip)
    back = gate(b,.02*ry,.83*ry)
    lift = .096*ry*back*distal
    # Nail beds are slightly wider on the hallux and the thumb.
    broad = (toe and tip>10.) or thumb
    nwidth = (.706 if broad else .679 if toe else .665)*tip
    nlength = (.717 if toe else .829)*tip
    nail_s = remainder - (.418 if toe else .461)*tip
    shape = 2.74 if toe else 3.43
    nail = (np.abs(a/nwidth)**shape+np.abs(nail_s/nlength)**shape)**(1./shape)
    relief = 1.04*gate(nail,1.09,.73)-.58*g((nail-1.04)/.156)
    relief *= gate(remainder,-.51*tip,-.24*tip)*(1. if toe else .36)
    # Knuckle compression and the volar creases face opposite sides.
    for joint in ([2] if toe else [2,5] if thumb else [3,5]):
        depth = t-knots[joint]+.077*a
        relief += (.73 if toe else .86)*g(depth/(tip*.83),a/(rx*.82))
        relief -= (.56 if toe else .36)*g((depth+.4-.038*sq(a))/1.17,a/(rx*.82))
        if not toe:
            relief -= .14*g((depth-2.41-.017*sq(a))/.98,a/(rx*.69))
            rx *= 1.-.018*g(depth/(tip*.49))*gate(b,0.,-.57*ry)
        b -= .61*g(depth/(tip*.39))*gate(b,0,-.79*ry)
    back_coord = b.copy()
    b += lift-back*relief
    if not toe:
        rx *= 1.-.062*distal
        ry *= 1.-.042*distal
    power = 2.03+(.29 if toe else .21)*distal
    endcap = np.where(c<0.,rx,tip*(.893 if toe else .894))
    ellipse = (np.abs(a/rx)**power + np.abs(b/ry)**power)**(2./power)
    val = (np.sqrt(ellipse+sq(c/endcap))-1.)*(.5*(rx+ry))
    # A curved dorsal plate and shallow nail fold, integral to the digit.
    # Reduce the plate width at the tip so the end arc stays rounded.
    cover = gate(nail,1.284,1.012)*gate(back_coord,.33*ry,.66*ry)
    cover *= gate(remainder,-.43*tip,-.199*tip)
    if toe:
        bed = .864*ry + .44*g(a/nwidth)-.91*sq(a/nwidth)
        bed += .48*g((nail-.62)/.22)-1.31*g((nail-.93)/.147)+.39*g((nail-1.14)/.18)
    else:
        bed = .893*ry - 1.12*sq(a/nwidth)-.17*sq(nail_s/nlength)
        bed += .19*g((nail-.56)/.29)-.51*g((nail-.97)/.166)
    val += cover*(back_coord-bed-val)
    result[keep] = val
    return result


def palm_angle(z):
    return np.deg2rad(11.5*gate(z,850,778))


def hand(x,y,z):
    angle = palm_angle(z)
    co,si = np.cos(angle),np.sin(angle)
    u = (y-35)*co-(x-247)*si
    v = (x-247)*co+(y-35)*si
    # The arch rises toward the small digit. The thenar eminence descends
    # across the palm, while the dorsal metacarpals are more pronounced.
    arch = gate(z,817.,778.)*(5.94+11.86*gate(u,7.,-31.)+4.36*gate(u,14.,35.))
    uc,vc,width,outer,inner = PALM(z-arch)
    outer += 2.46*g((z-814.)/20.7)
    inner += 1.57*g((z-813.)/21.14)
    inner -= 2.92*g((z-arch-761.)/10.24,(u-3.32)/22.91)
    vc += 1.18*g((z-799.)/25.91)
    dorsal = .51*g((u-10.6)/13.9,(z-773.32)/14.7)
    palm = 5.01*g((u-18.1+.297*(z-803.))/15.93,(z-806.3)/26.1)
    palm += 3.14*g((u+22.2)/13.57,(z-794.3)/23.98)
    palm += .46*g((u-1.97)/27.1,(z-arch-771.4)/8.27)
    palm -= 2.16*g(u/13.41,(z-790.6)/12.32)
    palm -= 1.54*g((u-5.31)/17.87,(z-770.46)/13.37)
    for k,pts in FINGERS.items():
        if k=='thumb':
            continue
        a,b,c = pts[1][:3]
        dorsal += 3.12*g((u-a)/6.72,(z-c-7.42)/10.11)
        dorsal += 2.31*g((u-a*(1.-.0063*(z-c)))/3.96,(z-c-34)/31.84)
        palm += 2.72*g((u-a)/6.38,(z-c-9.24)/8.76)
    palm -= 1.44*g((z-783.1+.138*u)/2.36,(u+8.)/23.)
    palm -= 1.29*g((z-791.16-.46*u)/2.25,(u+.49)/21.14)
    palm -= 1.1*g((u-3.66-.018*sq(z-795.))/2.74,(z-795.)/18.2)
    vv = v-vc-dorsal*gate(v,3,14)+palm*gate(v,0,-11)
    d = loft(u-uc,vv,width,np.where(v>vc,outer,inner),2.71)
    d = cut(d,749.4-z+arch,8.51)
    for k,pts in FINGERS.items():
        if z.min()>pts[0][2]+24 or z.max()<pts[-1][2]-16:
            continue
        finger = sweep(u,v,z,pts,thumb=(k=='thumb'))
        if k=='thumb':
            blend = .64 + 12.98*gate(z,764,794)
        else:
            blend = .28 + 7.12*gate(z,pts[1][2]-9,pts[1][2]+8)
        d = union(d,finger,blend)
    return d*(1.-gate(z,829,849))+arm(x,y,z)*gate(z,829,849)


def yaw(side):
    return np.deg2rad(8.15 if side>0 else 9.15)


def foot(x,y,z,side):
    co,si = np.cos(yaw(side)),np.sin(yaw(side))
    u,v = (x-126.)*co-y*si, (x-126.)*si+y*co
    uc,width,mid,top,base = FOOT(v)
    # Medial arch, plantar pads and dorsal extensor lines.
    arch = 14.92*g((u+19.1)/23.03,(v-46.9)/41.4)
    arch += 2.74*g((u+4.0)/41.7,(v-137.5-.23*u)/10.3)
    arch -= 3.98*g((u-19.42)/17.34,(v-51.4)/35.2)
    dorsum = 4.71*g((u+11.12)/18.88,(v-63.7)/32.69)
    dorsum -= 3.54*g((u-28.57)/21.58,(v-64.5)/24.68)
    for pts in TOES.values():
        a = pts[0][0]
        dorsum += 1.56*g((u-a*(.6+.004*(v-50)))/4.19,(v-103.6)/33.1)
    zv = z-mid-arch*gate(z,mid+7,mid-16)-dorsum*gate(z,mid,top)
    d = loft(u-uc,zv,width,np.where(z>mid,top-mid,mid-base),2.34)
    d = cut(d,-66.7-v,3.8)
    d = cut(d,v-153.7,4.4)
    # The transverse metatarsal arch ends in a short, unequal web.
    web_edge = 154.35-.249*u-.0091*u*u-.0016*sq(np.maximum(0,u))
    web_front = np.maximum(web_edge-103.,.1)
    web = loft(v-103.,z-14.4,web_front,9.52,2.84)
    web = cut(web,np.abs(u-1.9)-42.1,7.18)
    web = cut(web,108.-v,7.1)
    d = union(d,web,5.74)
    for k,pts in TOES.items():
        if z.min()>41.:
            break
        toe = sweep(u,v,z,pts,True)
        blend = .35+7.15*gate(v,pts[1][1]+17,pts[1][1]-3)
        d = union(d,toe,blend)
    ankle = cut(leg(x,y,z),32.4-z,19.)
    d = union(d,ankle,22.8)
    return d


def hands(step=.967):
    x = grid(184,293,step)
    y = grid(-27,125,step)
    z = grid(665,810,step,837,step*1.26,851.5,step*1.64)
    p,t = clean(*shell(x,y,z,hand))
    return [(p,t),(p*np.array([-1.,1.,1.]),t[:,::-1])]


def feet(step=1.061):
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
            hands[key+suffix] = relaxed(np.column_stack((x,y,z))).round(4).tolist()
        for key,pts in TOES.items():
            indices = (0,2,4) if key=='1' else (0,2,3,4)
            u,v,z = np.array([pts[i] for i in indices]).T[:3]
            a = yaw(sign)
            x = sign*(126.+u*np.cos(a)+v*np.sin(a))
            y = v*np.cos(a)-u*np.sin(a)
            feet[key+suffix] = np.column_stack((x,y,z)).round(4).tolist()
    return dict(fingers=hands,toes=feet)
