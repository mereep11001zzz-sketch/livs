"""B. An independent quad cage. Local strokes and inset loops, then native Catmull–Clark."""
import numpy as np
from net import Net, curve, half_ring, bell, cycle, smooth

# Broad placement, with extra rings at the underside of the cartilaginous nose.
Z=np.array([1799.5,1798.1,1794,1787,1777,1765,1750,1736,1723,
            1714,1708,1702,1697,1691,1685,1679,1674,1669,
            1663,1658,1654,1650.6,1647.6,1645.8,1643.7,1641.6,
            1639.5,1637.7,1635.5,1633.1,1630.9,1628.8,
            1626.4,1622,1618,1614,1610,1605,1600,1595,1590])
P=np.linspace(0.,1.,21)
ANGLE=np.pi*.5*(.46+.54*P)*P
POST=np.r_[np.arange(1,6)*np.pi/36,np.linspace(5*np.pi/36,np.pi/2,12)[1:]]


def dimensions(z):
    # Half breadth, eye-plane support, centre, occiput. Values before sculpting.
    w,y,cy,b=curve([1585,1600,1620,1640,1660,1684,1705,1724,1745,1760],
                    [[69.2,139,51,-56],[71.4,138,54,-54],[71.6,138,55,-56],
                     [72.2,137,55,-60],[74.7,136,54,-66],
                     [73.2,135,53,-72],[75.4,137,50,-73],
                     [78,138,46,-70],[76,135,42,-62],[69.,127,38,-50]] ,z).T
    # Counterpose the forehead and the parietal plane instead of a spherical cap.
    t=smooth(z,1723,1758)
    a=np.clip((z-1719)/81,0,1.)
    arm=np.sqrt(np.maximum(0.,1.-a*a))
    mid=46.-17.*a
    return (w*(1-t)+t*80.4*arm**.91,
            y*(1-t)+t*(mid+99*arm**.90),
            cy*(1-t)+t*mid,
            b*(1-t)+t*(mid-117*arm**1.05))


def relief(x,z,side):
    """Broad sculpt strokes centred on named support points. No colour or texture."""
    x=np.abs(x)
    # orbit, low frontal plane, sloping lateral brow, nasion and zygomatic plane
    arch=1704.6+.146*x-5.6*smooth(x,49,69)
    h=(9.7*bell(x,30,25.5)+4.9*bell(x,16,12))*bell(z,arch,6.7)
    h+=4.7*bell(x,34,19)*bell(z,arch+8.5,10.)
    h-=8.2*bell(x,36,17)*bell(z,1691.4+.11*(x-35),8.9)
    h-=2.8*bell(x,55,15)*bell(z,1696,12)
    h+=7.4*bell(x,0.,10.5)*bell(z,1694,20)
    h-=2.*bell(x,0.,3.1)*bell(z,1709,7)
    h+=7.6*bell(x,48,14)*bell(z,1660+.29*(x-42),11)
    h+=3.1*bell(x,30,11)*bell(z,1664+.16*(x-30),9)
    h-=2.1*bell(x,20,8)*bell(z,1673-.18*(x-18),4.)
    # rear cheek, masseter, muzzle, then mental pad
    h-=4.4*bell(x,47+.21*(z-1634),10.8)*bell(z,1633,16)
    h+=3.05*bell(x,61,9.3)*bell(z,1611,20)
    h+=7.6*bell(x,4,18.6)*bell(z,1620,20.4)
    h+=3.2*bell(x,25,8.2)*bell(z,1617,11)
    h-=1.4*bell(x,24+.36*(1637-z),5.5)*bell(z,1634,10)
    h+=3.6*bell(x,7,17)*bell(z,1581,9.)
    h+=side*(.56*bell(x,51.,12.)*bell(z,1661.,11.)-.46*bell(x,29,8)*bell(z,1620.,7.))*smooth(x,0,10)
    return h


def face(x,z,side):
    width,front,centre,_=dimensions(z)
    q=np.clip(abs(x)/width,0,1)
    metric=(1-q*q)**.404
    return centre+(front-centre)*metric+relief(x,z,side)*(1-smooth(q,.89,1))


def bridge(x,z):
    taper=1-smooth(z,1687,1710)
    profile=curve([1658,1665,1676,1686,1696,1707],[21.4,16.9,10.7,4.65,.3,0.],z)
    return smooth(z,1632,1656)*taper*profile*bell(x,0,7.7+1.4*bell(z,1660,11))


def back_ring(w,cy,b):
    c,s=np.cos(POST),np.sin(POST)
    x=w*c**.91*(1+.022*np.sin(POST*2)**2)
    x[-1]=0.
    return x,cy+(b-cy)*s


def primary(side):
    rings=[]
    for r,z in enumerate(Z):
        w,y,cy,b=dimensions(z)
        a=ANGLE+(P*np.pi*.5-ANGLE)*smooth(z,1759,1797)
        x=w*np.sin(a)
        y=face(x,np.full_like(x,z),side)+bridge(x,z)
        xb,yb=back_ring(w,cy,b)
        g=np.stack([np.r_[x,xb],np.r_[y,yb],np.full(len(x)+len(xb),z)],axis=1)
        # Preserve the independent cheek width. Lower the adhesion zone behind it.
        lateral=curve([0,14,16,21,26,32,38,40],[1799.5,1686,1677,1656,1635,1622,1607,1602],r)
        if 14<=r<=40:
            g[:,2]+=smooth(np.arange(len(g)),9,21)*(lateral-z)
        # Symmetry only at the central join, not a mirror modifier.
        g[:,0]*=side*(1+.006*side*bell(z,1648,50)*smooth(g[:,0],10,64))
        g[:,0]-=smooth(g[:,1],53,115)*(.82*bell(z,1642,21)+1.05*bell(z,1608,23))
        rings.append(g)
    return np.array(rings)


def mandible(side):
    # Each pull rotates the lower face under the jaw, down to an oblique throat.
    # z chin, z angle, y anterior, lateral y, breadth. No second jaw surface.
    structure=[
        (1585,1599.5,145.8,50,70.8),(1579,1597,149.4,49,70.4),
        (1572.5,1594.5,150.1,48,70.1),(1566,1592,148.6,47,69.9),
        (1561.2,1589.5,144.8,46,69.5),(1558,1586.5,138.1,45,68.4),
        (1557.8,1583.6,130,44,67.5),(1558.1,1580.2,118,42,66.9),
        (1556.4,1576,106.1,40.5,66.8),(1551,1570,97,39.4,67.6),
        (1543,1561,94.2,37.4,68.5),(1534,1548,93.6,36,69.3),
        (1523,1532,91,34,70.4),(1506,1510,87,33,72),(1489,1489,87,33,75)]
    rings=[]
    for k,(zc,zs,front,cy,w) in enumerate(structure):
        t=smooth(k,4,11)
        f=np.sin(ANGLE)
        x=w*f
        y=cy+(front-cy)*(1-f*f)**(.40+.10*t)
        z=zc+(zs-zc)*f**(2.05-.55*t)
        # Shape the mandibular ridge with an oblique plane and the anterior neck
        # with a separate sternomastoid stroke, fading before the midline.
        y+=4.*bell(x,22.,10.)*bell(k,2.8,2)-3.2*bell(x,40,7.4)*bell(k,3.4,3.)
        y+=6.4*bell(x,61,8)*bell(k,3.,3.)
        y+=t*(4.3*bell(x,57.-3.5*(k-9),9)+2.1*bell(x,0,7)*bell(k,11,1.5))
        y+=(1-t)*2.1*bell(x,8,10)*bell(k,2,2.4)
        xb,yb=back_ring(w,cy,-56-13.*t)
        m=np.stack([np.r_[x,xb]*side,np.r_[y,yb],np.r_[z,np.full(len(xb),zs)]],axis=1)
        m[:,0]-=(.87+1.1*bell(k,4,2))*(1-t)*smooth(m[:,1],60,128)
        rings.append(m)
    return np.array(rings)
def sculpt_nose(g,sign):
    # Lift the tip along the septum, then orient the alar base down and forward.
    # The alar groove fades into a broad malar stroke outside the aperture.
    x=np.abs(g[:,:,0])
    z=g[:,:,2]
    amount=bell(z,1643.8,6.8)*smooth(x,4.,15.)*(1-smooth(x,19,33))
    g[:,:,0]-=sign*2.05*amount
    # Centre dome, lateral cartilages and the base are sculpted independently.
    push=np.array([.1,1.15,4.45,9.35,13.35,14.6,14.6,14.8,14.4,12.3,8.25,3.9,2.75,2.5,2.5])
    width=np.array([7,8,9,9.6,9.8,9.85,9.7,9.2,8.7,8.2,7.9,7.6,7.5,8.,8.])
    lift=np.array([0,.6,2.55,5.35,8.85,11.2,12.15,12.7,12.3,9.2,6.6,3.4,1.5,.1,0])
    for i in range(15):
        row=g[18+i,:10]
        u=np.abs(row[:,0]-g[18+i,0,0])
        row[:,1]+=push[i]*bell(u,0,width[i])
        row[:,1]+=lift[i]*bell(u,14.6,4.2)*smooth(u,3.,10.)*(1-smooth(u,18,24))
        row[:,1]-=1.8*bell(u,21.9,2.6)*bell(i,6.8,2.62)
        row[:,1]+=1.55*bell(u,5,2.15)*smooth(i,10,14)
        row[:,2]-=1.8*bell(i,7.6,2.8)*bell(u,1,4.5)
    # Outer base: roll down round the aperture before the cheek returns.
    for r,dy,dz in [(22,0,0),(23,.4,0),(24,1,.25),(25,1.65,.58),
                    (26,2.7,1.),(27,2.6,1.72),(28,1.4,1.53),(29,.3,.9)]:
        g[r,6,1:]+=(dy,dz)
        g[r,7,1]+=.44*dy


def aperture(net,edge,sign):
    """Rim, sill, vestibular return. The end is closed in this form trial."""
    m=len(edge)
    group='H04.'+('R' if sign==1 else 'L')
    t=2*np.pi*np.arange(m)/m
    p=np.array([10.2*sign-.83,155.1,1641.15])
    major=np.array([.87*sign,-.49,-.06])
    minor=np.array([.32*sign,.46,.82])
    inv=np.cross(major,minor)*sign
    outer=net.xyz(edge)
    ellipse=5.5*np.cos(t)[:,None]*major+3.7*np.sin(t)[:,None]*minor
    # Smooth the rectangular insertion footprint into a downward facing saddle.
    for i,j in enumerate(edge):
        net.points[j]=.36*outer[i]+.64*(p+ellipse[i])
    for i,(w,h,d) in enumerate([(4.55,2.95,-.51),(4.25,2.48,-.47),(3.85,1.93,-.04),
                                 (3.6,1.75,1.16),(3.26,1.55,3.35),(2.19,1.36,4.6)]):
        skin=p+w*np.cos(t)[:,None]*major+h*np.sin(t)[:,None]*minor+d*inv
        edge=net.band(edge,skin,group,group+'.sill' if i==1 else None)
    net.disk(edge,group,.32*inv)


def mouth(net,edge,correct):
    """A small stack of circular strokes from the modiolus to the closed cleft."""
    n=len(edge)
    half=n//2
    t=np.arange(n)*np.pi*2/n
    s,c=np.sin(t),np.cos(t)
    root=net.xyz(edge)
    # Rounder outer boundary, denser corners. Do not mirror the mouth corners.
    u=.57*c+.43*(1.-2.*np.arccos(c)/np.pi)
    x=-.65+31.8*u
    d=np.abs(u)
    z=1613.23+1.04*bell(d,.33,.22)+.75*smooth(d,.69,1)+.29*u
    y=149.1-14.1*d**1.92+.45*u
    centre=np.stack((x,y,z),1)
    peak=1.96*bell(d,.255,.114)-.51*bell(d,.0,.09)
    # Height and front relief are separate. Outer mounds are much shallower
    # than the peaks near the philtrum. Build a real valley at the closure.
    high=np.maximum(0.,s)**1.16
    low=np.maximum(0.,-s)**1.07
    def stroke(extra,upper,lower,y_up,y_low,bow,corner):
        action=(1-smooth(d,.59,1.))
        x1=x+extra*c
        z1=z+upper*high-lower*low+bow*peak*high
        z1+=.48*c**6*np.tanh(14*s)
        x1+=.52*c**7
        # Smoothing across the corner scales the support, not the curvature sign.
        y1=y+action*np.where(s>0,y_up,y_low)+corner*d**3
        y1-=1.26*bell(d,.01,.13)*np.maximum(0.,s)*bow
        y1-=.5*bell(d,.82,.11)*np.maximum(0.,s)
        y1-=.89*extra*bell(d,.99,.14)*bell(extra,.60,1.15)
        return np.stack([x1,y1,z1],axis=1)
    group='H05.mouth'
    support=stroke(6.8,11.5,16.4,-1.7,-7.2,.6,-5.5)
    # Two wider strokes ease into chin, cheeks, and philtrum from outside.
    for f in (.37,.71):
        p=(1.-f)*root+f*support
        p[:,1]-=(.53*low-.28*high)*np.sin(np.pi*f)
        edge=net.band(edge,p,group)
    edge=net.band(edge,support,group)
    for k,params in enumerate([(4.65,9.2,12.,-.12,-5.4,.89,-3.6),
                               (3.0,7.3,9.3,1.93,-1.06,1.,-1.78),
                               (1.82,5.8,7.,4.32,2.32,.74,-.6),
                               (1.12,3.64,4.8,5.42,3.7,.45,-.15),
                               (.66,1.69,2.4,5.16,3.31,.19,.04),
                               (.28,.84,1.,3.51,2.18,.06,-.11),
                               (0.,.29,.38,1.1,.84,0.,-.25)]):
        pts=stroke(*params)
        edge=net.band(edge,pts,group,group+'.border' if k==1 else None)
    seam=net.add(centre[1:half],group)
    net.rings['H05.contact']=seam
    net.faces.extend([[int(edge[-1]),int(edge[0]),int(edge[1]),int(seam[0])],
                      [int(edge[half-1]),int(edge[half]),int(edge[half+1]),int(seam[-1])]])
    for i in range(1,half-1):
        for sign in (1,-1):
            net.faces.append([int(edge[sign*i]),int(edge[sign*(i+1)]),int(seam[i]),int(seam[i-1])])
def eye(net,edge,sign,correct):
    # Edge-loops follow the individual aperture. Full globe remains a separate mesh.
    n=len(edge)
    t=np.arange(n)*2*np.pi/n
    c,s=np.cos(t),np.sin(t)
    root=net.xyz(edge)*[sign,1,1]
    label='H02.'+('R' if sign>0 else 'L')
    high=np.maximum(s,0.)
    low=np.maximum(-s,0.)
    cx,cy,cz,r=35.28,111.55,1691.,22.45
    x=cx+(.48 if sign==1 else -.08)+(19.09 if sign==1 else 20.1)*c
    z=1687.82+3.05*c+10.12*high**1.50-4.72*low**1.57-1.27*high*c+.12*sign
    radius=np.hypot(x-cx,z-cz)
    start=np.arcsin(radius/r)
    a=t+np.angle(np.exp(1j*(np.arctan2(z-cz,x-cx)-t)))
    anterior=cy+r*np.cos(start)
    side=np.array([sign,1.,1.])
    # Bone and mobile lid are connected over a broad transition. Soft-max
    # replaces the intersection where two local support envelopes meet.
    for f in (.19,.4,.58,.725):
        xx=root[:,0]*(1-f)+x*f
        zz=root[:,2]*(1-f)+z*f
        bone=face(xx,zz,sign)+bridge(xx,zz)
        lateral=np.maximum(0.,c)
        tissue=2.35+1.1*high+.25*low+1.12*lateral
        dist=np.hypot(xx-cx,zz-cz)
        dome=cy+np.sqrt(np.maximum(10.,(r+tissue)**2-dist**2))
        dome-=np.maximum(0.,dist-r-tissue+.2)*3.15
        extent=np.sqrt((bone-dome)**2+3.1**2)
        yy=.5*(bone+dome+extent)
        yy+=1.02*low*bell(f,.31,.2)-.86*high*bell(f,.66,.14)
        yy-=1.4*low*bell(f,.65,.13)
        # The rectangular input is used for connectivity alone.
        yy+=bell(f,.0,.24)*(root[:,1]-(face(root[:,0],root[:,2],sign)+
                                     bridge(root[:,0],root[:,2])))
        pts=np.stack((xx,yy,zz),1)*side
        edge=net.band(edge,pts,label)
    for i,(vx,vz,depth) in enumerate([(1.32,3.15,1.32),(.75,1.8,1.62),
                                      (.32,.64,1.32),(-.05,.09,.49)]):
        xx=x+vx*c
        zz=z+vz*s
        yy=anterior+depth*(.74+.26*abs(s))-.50*low*(i<2)
        edge=net.band(edge,np.stack((xx,yy,zz),1)*side,label,label+'.lip' if i==3 else None)
    # Point spacing accounts for shrinkage of the subdivided socket at the back.
    for j,(w,d) in enumerate([(.029,.25),(.084,.49),(.173,.95),(.30,1.15),(.445,1.40),
                                (.60,1.4),(.75,1.4),(.87,1.02),(.943,.57),(.968,.49)]):
        angle=a+(t-a)*w
        alpha=start+(np.pi-start)*w
        v=np.stack((np.cos(angle)*np.sin(alpha),np.cos(alpha),np.sin(angle)*np.sin(alpha)),1)
        pts=(np.array([cx,cy,cz])+v*(r+d))*side
        edge=net.band(edge,pts,label,label+'.return' if j==0 else None)
    net.disk(edge,label,[0.,-.12,0.])


def ear(net,edge,sign,correct):
    """Extrude the ear base into its posterior attachment and sculpt the folds."""
    root=net.xyz(edge)*[sign,1,1]
    side=np.array([sign,1.,1.])
    n=len(edge)
    label='H06.'+('R' if sign>0 else 'L')
    t=np.arange(n)*2*np.pi/n
    ca,sa=np.cos(t),np.sin(t)
    # Local axes point across the pinna and along the outward normal.
    span=np.array([.646,-.763,0])
    normal=np.array([.763,.646,0])
    u=(20.+3.07*ca+2.24*sa)*ca+6.8*sa+1.8
    v=32.6*sa+.65*ca-1.2*np.maximum(-ca,0.)**2
    centre=np.array([87.35,23.55,1655.45])
    allowance=smooth(ca,-.98,-.2)
    high=np.clip(sa,0,1)
    lobe=np.maximum(-sa,0.)**3
    def sheet(rad,height,delta=0.):
        pos=centre+(u*rad+delta-1.05*(1-rad))[:,None]*span
        pos[:,2]+=v*rad-1.4*(1.-rad)
        pos+=np.broadcast_to(height,(n,))[:,None]*normal
        pos[:,0]+=4.2*bell(sa,-.87,.26)*smooth(-ca,-.35,.48)*rad**2
        pos[:,0]-=(2.3 if sign==-1 else 0)*allowance
        return pos
    pat=sheet(1.,0.)
    base=np.stack([75.4+.42*sa,26.-12.*ca+1.5*sa,1656.+14.6*sa],axis=1)
    base[:,2]-=2.96*bell(sa,-.93,.29)
    base[:,1]+=2.78*bell(sa,-.82,.28)*smooth(-ca,-.25,.57)
    for w in (.52,1.):
        edge=net.band(edge,side*(root*(1-w)+w*base),label)
    for f,d in [(.22,-1.7),(.5,-3.65),(.77,-3.95),(.94,-2.78),(1.,-.42)]:
        p=(1-f)*base+f*pat+normal*(d*allowance*(1-.89*lobe))[:,None]
        edge=net.band(edge,side*p,label,label+'.rim' if f==1. else None)
    # Helix rolls inwards. The broad lobule has no sharply raised outer roll.
    tragus=bell(ca,-1,.19)*bell(sa,-.16,.26)
    crest=smooth(ca,-.97,-.15)
    for i,(scale,lift) in enumerate([(.935,2.84),(.846,4.0),(.758,1.5),(.692,-1.68),
                                       (.61,-1.06),(.524,1.46),(.446,2.26),(.38,.45),
                                       (.302,-3.8),(.224,-5.1),(.14,-5.7)]):
        z=lift*(1-.96*lobe)*(.29+.71*crest)
        z+=lobe*(1.5+2.*bell(scale,.61,.23))
        z+=tragus*6.2*bell(scale,.56,.136)+2.14*bell(sa,-.64,.12)*bell(scale,.45,.082)
        z+=2.2*high*bell(ca,.35,.17)*bell(scale,.59,.16)
        p=sheet(scale,z,delta=-.9*bell(scale,.36,.17))
        edge=net.band(edge,side*p,label,label+'.cup' if i==8 else None)
    net.disk(edge,label,[-.45*sign,-.33,0.])


def make(correct=False):
    net=Net()
    def side(s):
        g=primary(s)
        sculpt_nose(g,s)
        return np.concatenate([g,mandible(s)],axis=0)
    skin=half_ring(side(1),side(-1))
    windows={'H05':(1,31,41,-11,11)}
    for sign in (1,-1):
        id='.R' if sign==1 else '.L'
        windows['H02'+id]=(sign,9,17,3,15)
        windows['H04'+id]=(sign,24,28,2,5)
        windows['H06'+id]=(sign,16,26,21,25)
    ids,holes=net.hull(skin,windows)
    net.disk(ids[0],'H01.crown',[0.,0.,.5])
    net.disk(ids[-1],'N01.cut',[0,0,-1.7])
    for sign in (1,-1):
        id='.R' if sign==1 else '.L'
        eye(net,holes['H02'+id],sign,correct)
        aperture(net,holes['H04'+id],sign)
        ear(net,holes['H06'+id],sign,correct)
    mouth(net,holes['H05'],correct)
    for label,rows,c in [('H01.frontal',slice(0,13),23),('H03.cheek',slice(15,42),21),
                         ('H04.nose',slice(13,33),8),('H05.chin',slice(38,49),20),
                         ('N01.neck',slice(47,None),38)]:
        net.groups[label].extend(ids[rows,:c+1].ravel().tolist()+ids[rows,-c:].ravel().tolist())
    if correct:
        adjustments(net)
    return net.finish()


def adjustments(net):
    pass
