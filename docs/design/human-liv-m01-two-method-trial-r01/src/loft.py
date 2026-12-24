"""A. Authored transverse rails, rolled nasal and oral sections, radial splines."""
import numpy as np
from net import Net, curve, half_ring, bell, cycle, smooth

# Longitudes tighten at the ala and near the turn of the cheek.
U=np.array([0,2.7,5.3,8,10.8,13.7,16.2,18.8,21.,23.5,26.,29.,32.,36.,41.,47.,53.,59.,64.,69.,71.8,73.])
# height, half breadth, sagittal depth at the occiput, and anterior support Y at
# the reference longitudes below. Each row is an individual cross-section.
W=[0,5.3,10.8,16.2,23.5,32,41,53,64,69,71.8,73.]
CRANIAL=[
 (1725,79,-61, 141,141,140,139,137,134,129,119,103,91,78,60),
 (1718,78,-63, 143,144,144,143,142,140,134,122,104,91,78,60),
 (1713,77,-65, 145,146,147,147,145,143,139,126,105,91,78,60),
 (1709,76,-66, 146,147,149,150,148,146,141,128,105,91,78,60),
 (1705,75,-67, 146,147,149,150,149,146,140,126,105,91,78,60),
 (1700,74,-68, 144,145,145,144,143,141,136,122,104,91,78,60),
 (1694,73,-68, 142,141,138,135,133,132,128,116,103,90,78,60),
 (1687,72.6,-68,143,140,134,131,132,132,127,116,103,90,78,60),
 (1681,72.3,-68,146,142,134,131,132,132,128,118,103,90,78,60),
 (1675,72.8,-67,150,145,136,132,131,132,130,121,105,91,78,60),
 (1668,73.8,-66,154,148,137,133,132,133,131,124,109,95,80,60),
 (1662,74.4,-65,158,153,140,135,134,134,132,125,110,96,81,60)]
# Nose rails turn underneath. X columns 2..5 deliberately turn into the nostril,
# then return to the philtrum. No black insert, subtractive hole or separate tip.
NOSE=[
# rest Z; Y for U0..10; local Z for U0..8
 (1658,[162,157,144,137,135,135,133,125,109,95,81,60]),
 (1654,[166,162,149,140,135,134,132,124,108,94,80,60]),
 (1651,[168,166,154,145,134,133,131,123,107,93,79,60]),
 (1649,[169,168,157,149,134,132,130,122,106,92,79,60]),
 (1647,[169,168,159,152,133,132,129,121,105,92,79,60]),
 (1645,[168,167,160,154,133,131,128,120,104,91,79,60]),
 (1643,[166,165,160,154,133,131,128,120,104,91,79,60]),
 (1641,[163,162,157,153,133,131,128,120,104,91,79,60]),
 (1639,[160,159,154,151,133,131,128,119,104,91,79,60]),
 (1637,[157,155,151,148,133,131,128,119,104,91,79,60]),
 (1635,[153,152,148,145,133,131,128,119,104,91,79,60]),
 (1633,[149,149,146,143,134,132,128,119,104,91,79,60]),
 (1631,[146,147,145,142,135,132,128,119,104,91,79,60])]
ALA_Y=[
 [162,161.2,157,150,144,139.5,137,135.8,135,135,135],
 [166,165.4,162,156.5,149,142.5,140,138,136,135,135.2],
 [168.6,168,165.4,161,154,148,146,143,138,134.6,134],
 [169.7,169.4,167.5,163.5,157.3,153.5,151,147,141,134,133.2],
 [169.4,169.2,168,164,159.3,156.7,154.1,150.5,143,133.9,132.5],
 [168,167.8,166.4,162.9,160.4,158.3,155.8,151.8,144,134.1,132.3],
 [166.1,165.9,164,161.3,159.9,158.4,155.4,151,144,134.5,132.3],
 [163.8,163.6,161,159.5,158.5,157.2,154.4,150.1,143.5,134.8,132.6],
 [160.6,160.3,158.5,157.3,156.5,155.2,152.7,148.8,143.3,135.2,132.7],
 [157.5,157.3,155.4,154.4,153.3,152.3,150,147.2,142.7,135.6,133],
 [153.2,153.6,152.5,151.5,150,149.3,147.8,145.8,142,136.2,133.5],
 [149,150.5,150.0,149,147.2,146,145,144.4,141.6,136.8,134],
 [146,147.5,148,147.4,146,144.4,143,142.5,140.6,137,134.3]]
ALA_Z=[
 [1658]*9,[1654]*9,[1651]*9,
 [1648.6,1648.6,1648.7,1649.1,1649.6,1649.8,1649.4,1649,1649],
 [1646.1,1646.3,1646.6,1647.1,1647.9,1647.8,1647.6,1647,1647],
 [1643.9,1644.1,1644.6,1645.1,1645.9,1645.7,1645.3,1645,1645],
 [1641.7,1641.9,1642.7,1643.8,1644.2,1643.6,1643,1643,1643],
 [1639.8,1640,1641.6,1644.2,1644.3,1642.6,1641.1,1641,1641],
 [1638.4,1638.6,1640.5,1645.1,1646.7,1643.5,1639.8,1639,1639],
 [1637,1637.2,1638.6,1640.6,1645.7,1642.8,1638.8,1637,1637],
 [1635.3,1635.6,1636.2,1636.8,1638.2,1638.5,1637.3,1635,1635],
 [1633,1633,1633.1,1633.2,1633.8,1634.1,1633.9,1633.3,1633],
 [1631]*9]
# Signed height above closure; forward profile at centre, quarter, corner, return.
LIP=[
 (14., [145,147.4,146,143.5,140,136,133,130,124,118,104,91,78,59]),
 (10., [146.1,148,147.5,144.8,141,137,133.8,131.5,125,118,104,91,78,59]),
 (8.,  [147.8,150.5,150.2,147.1,143,138.4,134.7,132,125,117,104,91,78,59]),
 (6.,  [151.1,153,152.1,149.2,145,139.5,135.4,132,125,117,104,91,78,59]),
 (3.,  [153.6,154,152.9,150,145.6,139.9,135,131.7,125,117,104,91,78,59]),
 (1.2, [154,153.6,152.1,149.5,144.7,139,134.2,131.7,125,117,104,91,78,59]),
 (.35, [152.5,152.2,151.1,148.2,143.4,137.7,133.2,131.6,125,117,104,91,78,59]),
 (0.,  [150.6,150.6,149.3,146.6,142.2,137.1,132.7,131.6,125,117,104,91,78,59]),
 (-.5, [151.5,151.6,150,147.6,142.9,137.5,133.1,131.5,125,117,104,91,78,59]),
 (-1.6,[152.5,152.3,151.3,148.1,143.9,138.1,133.9,131.4,125,117,104,91,78,59]),
 (-4., [152.8,152.7,151.5,148.8,144,138.3,134.3,131.3,125,117,104,91,78,59]),
 (-7., [151.8,151.3,149.9,146.7,142,137.7,134,131.1,125,117,104,91,78,59]),
 (-10.,[148.3,148,146.8,144,140,136.5,133.3,130.6,125,117,104,91,78,59]),
 (-13.,[144.8,144.8,144.1,142,139.5,136,133,130.3,125,117,104,91,78,59]),
 (-16.,[143,143.1,142.7,141,139,136,133,130.3,125,117,104,91,78,59])]
LIP_X=[0,5.3,10.8,16.2,23.5,29,32,36,41,53,64,69,71.8,73]

# The central mandible rotates underneath itself, while the side follows the angle
# of the ramus and the nape descends in independent rows.
# z centre, sagittal Y, Y at X~18 / 36 / 53 / 64 / 69, side Y, z at same columns
CHIN=[
 (1593,144,141.4,131,117,103,91,59,1593,1594,1596,1599,1601),
 (1587,146.5,142.7,130,115,101,90,58,1587,1589,1592,1596,1599),
 (1580,149.2,145,130,112,99,88,57,1580,1583,1588,1594,1597),
 (1572,149.6,145,128,109,96,85,56,1573,1578,1585,1591,1595),
 (1565,147.3,142,125,105,92,82,55,1566,1573,1582,1589,1593),
 (1560,142,137,121,101,88,79,54,1561,1570,1579,1587,1591),
 (1558.4,134,130,116,97,85,76,53,1559,1568,1577,1585,1589),
 (1558.1,124,122,111,94,83,74,52,1559,1566,1575,1583,1587),
 (1557.6,112,113,105,92,81,72,51,1558,1565,1572,1580,1584),
 (1555,102,102,99,89,79,70,50,1556,1562,1568,1575,1579),
 (1549,96,95,92,85,76,68,49,1550,1555,1561,1567,1571),
 (1539,93,91,87,81,73,66,48,1540,1544,1550,1555,1558),
 (1527,91,89,85,79,71,64,46,1528,1531,1536,1540,1542),
 (1513,89,87,83,77,68,61,44,1514,1517,1520,1522,1523),
 (1495,88,86,82,73,64,58,42,1495,1495,1495,1495,1495)]
def posterior(breadth, nape, y, z, crown=0.):
    # 4 segments over the auricular root from y=37 to y=8.
    cy=np.array([47,38,30.5,23,15.5,8,0],float)
    ys=cy+(y-60)*np.linspace(.95,.08,len(cy))
    xs=breadth*np.array([.997,.989,.981,.974,.967,.958,.947])
    a=np.linspace(.0,np.pi/2,8)[1:]
    xb=xs[-1]*np.cos(a)
    yb=ys[-1]+(nape-ys[-1])*np.sin(a)
    xb[-1]=0.
    x=np.r_[xs,xb]
    return np.stack((x,np.r_[ys,yb],np.full_like(x,z)),axis=1)


def sheet(side,correct):
    rows=[]
    def append(x,y,z,breadth,nape):
        front=np.stack((side*x,y,z),axis=1)
        back=posterior(breadth,nape,y[-1],z[-1])
        back[:,0]*=side
        rows.append(np.vstack([front,back]))
    for z,w,nape,*values in CRANIAL:
        y=curve(W,values,U)
        # Medial eyebrow and temporal convergence are planes of the skin, not hair.
        y+=bell(z,1707.,7.)*(1.1*bell(U,7,4)-1.6*bell(U,0.,2.8))
        y+=.45*side*bell(z,1658,15)*bell(U,54,13)
        y[0]=values[0]-1.5*bell(z,1707.,7.)
        append(U*w/73,y,np.full_like(U,z),w,nape)
    for i,(z,profile) in enumerate(NOSE):
        y=curve(W,profile,U)
        y[:11]=ALA_Y[i]
        zv=np.full_like(U,float(z))
        zv[:9]=ALA_Z[i]
        x=U*(1.+.018*smooth(z,1631,1662))
        y+=side*.45*bell(z,1658,15)*bell(U,54,13)
        y[0]=ALA_Y[i][0]
        append(x,y,zv,x[-1],-65+(1662-z)*.34)
    for i,(h,values) in enumerate(LIP):
        z_side=1629-25*i/(len(LIP)-1)
        # Corners lie on the same skin. Avoid pulling the jaw along every lip row.
        contact=1613.25+1.35*bell(U,11,6)+.65*smooth(U,16,31)
        contact+=side*.32*smooth(U,9,30)
        amp=1-.67*smooth(U,10,33)*np.exp(-.5*(h/11)**2)
        arc=1.52*bell(U,8.5,3.9)*bell(h,7.5,2.8)
        linear=1613.25+h+1.1*bell(h,8,3)
        z=contact+h*amp+arc
        z=z+(linear-z)*smooth(U,33,46)
        z=z+(z_side-z)*smooth(U,36,63)
        y=curve(LIP_X,values,U)
        y+=side*.35*bell(U,31,7)*bell(h,0.,5)
        y[0]=values[0]
        w=72.7-1.1*i/(len(LIP)-1)
        x=U*(1.+(w/73-1)*smooth(U,34.,67.))
        append(x,y,z,w,-54.3+5.1*i/(len(LIP)-1))
    for k,(zc,yc,y18,y36,y53,y64,y69,ys,z18,z36,z53,z64,z69) in enumerate(CHIN):
        shape=smooth(k,4,10)
        w=[71.4,71.2,71.,70.7,70.3,69.8,69,68.2,67.7,67.9,68.3,69,70,71,73][k]
        x=U*w/73
        z=curve([0,18.8,36,53,64,69,73],[zc,z18,z36,z53,z64,z69,z69+(0 if k==14 else 1.6)],U)
        y=curve([0,18.8,36,53,64,69,71.8,73],[yc,y18,y36,y53,y64,y69,ys+(y69-ys)*.54,ys],U)
        y+=shape*(3.6*bell(U,52-(k-9)*4,7.3)-2.2*bell(U,31,8))*smooth(U,0,7)
        y+=2.0*bell(k,11.8,1.25)*bell(U,0,8)
        append(x,y,z,w,-49.-14*smooth(k,1,14))
    # Continue the forehead around the cranial dome. All cross sections end at the
    # same central meridian. The crown is slightly posterior to the eye line.
    first=rows[0]
    cap=[]
    for a in np.deg2rad([5,8,14,24,37,51,64,73,81]):
        z=1725+75*np.cos(a)
        taper=np.sin(a)**.92
        x=first[:,0]*(np.sin(a)**.85)
        y=29+(first[:,1]-29)*taper
        y+=3.5*np.sin(2*a)
        # Equalise spacing before the closing crown patch.
        u=np.linspace(0,np.pi,len(x))
        f=1-smooth(a,.09,.91)
        x=x*(1-f)+f*side*79*np.sin(a)*np.sin(u)
        y=y*(1-f)+f*(29+103*np.sin(a)*np.cos(u)+3.5*np.sin(2*a))
        cap.append(np.stack([x,y,np.full_like(x,z)],axis=-1))
    g=np.array(cap+rows)
    x,y,z=g.transpose(2,0,1)
    # Distribute the head-side meridians by the ear root, not by the nose tip.
    side_z=np.interp(np.arange(64),[0,17,18,24,30,34,48,63],
                     [1800,1682,1678,1657,1635,1628,1604,1495])
    z[17:35]+=smooth(abs(x[17:35]),45,67)*(side_z[17:35,None]-z[17:35])
    # Keep the slight asymmetry of the image instead of duplicating one half.
    x-=smooth(y,50,130)*(.66*bell(z,1646,24)+1.05*bell(z,1590,27))
    if correct:
        g=refine(g)
    return g


def refine(g):
    return g


def make(correct=False):
    net=Net()
    g=half_ring(sheet(1,correct),sheet(-1,correct))
    windows={}
    for side in (1,-1):
        suffix='.R' if side>0 else '.L'
        windows['H02'+suffix]=(side,11,19,4,18)
        windows['H06'+suffix]=(side,18,30,22,28)
    ids,holes=net.hull(g,windows)
    net.disk(ids[0],'H01.crown',[0,0,.31])
    net.disk(ids[-1],'N01.cut')
    for side in (1,-1):
        suffix='.R' if side>0 else '.L'
        orbit(net,holes['H02'+suffix],side,correct)
        pinna(net,holes['H06'+suffix],side,correct)
    for label,rows,c in [('H01.frontal',slice(2,13),24),('H03.cheek',slice(16,47),20),
                         ('H04.nose',slice(17,35),9),('H05.lips',slice(33,50),14),
                         ('H05.chin',slice(48,59),20),('N01.neck',slice(58,None),35)]:
        net.groups[label].extend(ids[rows,:c+1].ravel().tolist()+ids[rows,-c:].ravel().tolist())
    return net.finish()
def orbit(net,edge,sign,correct):
    """Four eyelid rails over the globe followed by a continuous inward return."""
    n=len(edge)
    a=np.arange(n)*2*np.pi/n
    c,s=np.cos(a),np.sin(a)
    root=net.xyz(edge)
    x0=35.28
    y0=111.55
    r=22.45
    upper=np.maximum(s,0)
    lower=np.maximum(-s,0)
    x=x0+(19.35 if sign==1 else 20.0)*c+(.35 if sign==1 else 0)
    z=1687.55+2.88*c+10.58*upper**1.35-4.35*lower**1.42-1.54*upper*c
    z-=.35*(sign<0)*smooth(-c,-.7,1)
    h=np.hypot(x-x0,z-1691.)
    phi=np.arcsin(h/r)
    azimuth=a+np.angle(np.exp(1j*(np.arctan2(z-1691,x-x0)-a)))
    y=y0+np.sqrt(r*r-h*h)
    group='H02.'+('R' if sign>0 else 'L')
    # The opening and orbital support use separate sections to avoid a dark tube.
    for fraction in (.22,.42,.56,.67):
        w=fraction
        pt=(1-w)*root+w*np.stack((x*sign,y,z),1)
        dx=sign*pt[:,0]-x0
        dz=pt[:,2]-1691
        projection=np.sqrt(np.maximum(0.,r*r-dx*dx-dz*dz))
        # The lower eyelid descends into the infraorbital fat pad.
        crest=1.42*upper-1.25*lower+.8*c
        pt[:,1]+=np.sin(w*np.pi)*(crest-3.1*upper*bell(w,.56,.21)+
                                      1.1*lower*bell(w,.33,.17))
        pt[:,1]=np.maximum(pt[:,1],y0+projection+1.8+upper*1.1)
        edge=net.band(edge,pt,group)
    for i,(ex,ey,ez) in enumerate([(1.15,2.06,2.1),(.62,1.72,1.),(.24,1.06,.30),(0,.43,0)]):
        xx=x+ex*c
        zz=z+ez*s
        yy=np.maximum(y0+np.sqrt(np.maximum(0.,r*r-(xx-x0)**2-(zz-1691)**2))+ey,
                      y+ey-ex*(.06*c*c+.34*s*s))
        edge=net.band(edge,np.stack((xx*sign,yy,zz),1),group,group+'.lip' if i==3 else None)
    for j,(step,gap) in enumerate([(.025,.19),(.078,.29),(.17,.72),(.32,1.12),
                                  (.48,1.20),(.63,1.22),(.77,1.2),(.88,.95),(.933,.63),(.955,.44)]):
        angle=azimuth+(a-azimuth)*step
        g=phi+(np.pi-phi)*step
        rad=r+gap
        xx=x0+rad*np.sin(g)*np.cos(angle)
        zz=1691+rad*np.sin(g)*np.sin(angle)
        yy=y0+rad*np.cos(g)
        edge=net.band(edge,np.stack((xx*sign,yy,zz),1),group,group+'.return' if j==0 else None)
    net.disk(edge,group,[0.,-.10,0.])


# Transverse sections of the auricle in xyz. A continuous sweep first leaves
# the head, folds around the helix, then turns into the conchal basin.
HELIX=np.array([
 [105.9,5.4,1660],[106.0,5.6,1673],[104.7,8.8,1683],[100.8,15.3,1688],
 [95.1,22.,1689.2],[88.,29.,1687.1],[82.2,35.6,1682.7],[79.2,39.2,1675],
 [77.9,40.0,1663],[77.8,39.8,1654],[78.8,38.2,1644],[81.0,35.4,1632],
 [84.2,30.6,1623.5],[91.7,22.4,1626.3],[98.7,14.,1635.7],[103.2,8.1,1647.5]])
BASE=np.array([
 [74,13,1659],[74,14,1664],[75,17,1669],[75.5,21,1673],
 [76,26,1675],[75.4,31,1673],[75,38,1671],[74.5,42.4,1666],
 [74.1,44.,1660],[73.7,43.2,1653],[73.6,41.8,1647],[74.12,38.1,1642.6],
 [74.56,32,1640.4],[74.42,24,1641],[73.2,17,1646],[73.4,14.5,1652]])
BOWL=np.array([
 [88.,19.4,1658],[89,20,1662],[89.2,21.6,1665],[88,23.2,1667],
 [86.7,25.4,1668],[86,28,1667],[86.2,30.5,1665],[86.3,32,1661],
 [85,33.5,1657.4],[85.4,33,1654],[85.2,31.3,1651],[84,29.3,1647.4],
 [83,27.6,1645.4],[84,24.2,1646.4],[85.3,21.3,1650],[86.5,19.8,1654]])


def pinna(net,edge,sign,correct):
    n=len(edge)
    a=np.arange(n)*2*np.pi/n
    top=np.sin(a)
    rear=np.cos(a)
    h=cycle(HELIX,n)
    base=cycle(BASE,n)
    bowl=cycle(BOWL,n)
    group='H06.'+('R' if sign>0 else 'L')
    viewing=np.array([.82,.58,0])
    side=np.array([sign,1,1])
    free=smooth(rear,-.85,.28)*np.clip(.90-.16*top,0,1)
    # Reduce the projection on the subject's left, as read at the outer border.
    asym=3.2*(sign<0)*free*np.clip(.5+.6*rear,0,1)
    h[:,0]-=asym
    root=net.xyz(edge)*side
    along=h-base
    # Leave a sulcus behind the ear without seaming an independent ear onto the head.
    for blend in (.48,1.):
        pt=root+(base-root)*blend
        edge=net.band(edge,pt*side,group)
    for k,push in [(.19,-1.9),(.45,-3.4),(.70,-3.6),(.89,-2.1),(1.,0.)]:
        p=base+k*along+(push*free*(1-.58*smooth(-top,.43,1)))[:,None]*viewing
        edge=net.band(edge,p*side,group,group+'.rim' if k==1 else None)
    cup=1.-.60*np.maximum(-top,0.)**3
    tragus=bell(rear,-.99,.21)*bell(top,-.21,.27)
    ridge=np.maximum(0.,rear+.55)/1.55
    for f,d in [(.10,2.65),(.20,3.10),(.32,1.46),(.4,.70),(.55,2.95),
                (.67,3.45),(.80,2.62),(.93,.68),(1.,-.6)]:
        p=h+f*(bowl-h)
        rise=(d*cup+2.85*tragus*bell(f,.68,.23)+.87*ridge*bell(f,.63,.16))
        p+=rise[:,None]*viewing
        edge=net.band(edge,p*side,group)
    inner=np.array([82.,24.7,1656.])
    for f in (.35,.72):
        p=inner*f+bowl*(1-f)-viewing*.8
        edge=net.band(edge,p*side,group,group+'.cup' if f==.72 else None)
    net.disk(edge,group,[-.34*sign,-.24,0.])
