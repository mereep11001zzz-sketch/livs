"""F01 | Section closure, eyelid support, lobule and medial lid boundaries.
Apply after the coronal and sagittal fields have been joined and faired.
All calculations are on the current generated surface in millimetres.
"""
import numpy as np
from field import g, gate, sq, loft, union, cut
from portrait import (CRANIUM, NECK, HEAD_ADVANCE, pinna, lower_plane,
                      eye_uv, aperture, plane, lens, RX, RY, RZ)


NAPE_STOP = 1543.
FAIRING_HALF_HEIGHT = 9.


def posterior(x, y, hgt):
    z0,h = NAPE_STOP, FAIRING_HALF_HEIGHT
    z=lower_plane(x,hgt)[1]
    r,c,f,b,p=sum(w*CRANIUM(z+j) for j,w in
                  ((-7.,.083),(-3.5,.242),(0.,.35),(3.5,.242),(7.,.083)))
    r=r+.93*g((z-1517.)/28.)*gate(x,0.,-46.)
    d=loft(x,y-c,r,c-b,p,r)
    # Use a C2 monotone stop instead of the end clamp at z=1543.
    t=np.clip((hgt-z0+h)/(2*h),0,1)
    end=z0-h+2*h*(t-t**3+.5*t**4)
    nz=np.where(hgt<z0-h,hgt,end)
    r,c,f,b=NECK(nz)
    cyl=cut(loft(x,y-c,r,c-b,2.09,r),hgt-1567.,20.)
    d=union(d,cyl,25.78)
    return np.where(y>-51.,pinna(x,y,hgt,d),d)


def nape(p):
    z0,h = NAPE_STOP, FAIRING_HALF_HEIGHT
    xx,yy,hh=p.T
    ids=np.flatnonzero((np.abs(xx)<57)&(yy<-10)&(np.abs(hh-z0)<h+5.))
    x,y,z=p[ids].T
    y=y-HEAD_ADVANCE
    # Solve for Y on the faired posterior section while retaining X, Z.
    # Let its influence decay to zero before the ear and the end sections.
    dy=np.zeros(len(x))
    for _ in range(4):
        f=posterior(x,y+dy,z)
        grad=(posterior(x,y+dy+.01,z)-posterior(x,y+dy-.01,z))/.02
        dy-=f/grad
    weight=gate(np.abs(x),57.,40.)*gate(y+HEAD_ADVANCE,-10.,-29.)*gate(np.abs(z-z0),h+5.,h-1.)
    dy*=weight
    ok=np.abs(dy)>=1e-5
    return ids[ok],np.column_stack((np.zeros_like(dy),dy,np.zeros_like(dy)))[ok]


def globe(u,v):
    return plane(u,v)+lens(u,v)+RY*np.sqrt(np.maximum(.02,1.-sq(u/RX)-sq(v/RZ)))


def orbit(p):
    x,y,z=p.T
    ids=np.flatnonzero((np.abs(x)>5)&(np.abs(x)<57)&(y>99)&(z>1552)&(z<1604))
    x,y,z=p[ids].T
    y=y-HEAD_ADVANCE
    u,v=eye_uv(x,z)
    hi,lo,r=aperture(u,np.sign(x))
    h=v-hi
    b=lo-v
    front=globe(u,v)
    depth=y-front
    # Angular changes respect the globe where the eyelid touches it.
    side=np.sign(x)
    window=gate(y,84.,92.)*gate(np.abs(x),6.,12.)*gate(np.abs(x),56.,49.)*gate(v,23.,16.)*gate(v,-26.,-17.)
    medial=g((u+16.2)/5.09,(v+7.8)/5.82)
    du=(-1.06+1.15*gate(depth,.59,5.6))*medial
    motion=g((u-2.31)/10.55)*gate(r,.081,.31)
    dv=-.63*motion*g((h-.18)/5.53)
    dv-=.71*g((u+11.93)/4.35,(v+1.62)/4.57)
    dv+=1.13*g((u+11.76)/6.94,(v+9.64)/4.17)
    du*=window
    dv*=window
    dy=(globe(u+du,v+dv)-front)*gate(depth,6.,1.21)
    # A soft tarsal roll above the contact edge and a recessed groove
    # following the upper arch, fading into the inner canthus.
    cover=gate(r,.04,.28)*gate(r,.91,.67)
    roll=1.28*g((h-.84)/1.98)-.64*g((h-4.51)/2.29)+.24*g((h-7.54)/4.02)
    support=roll*cover
    # Let the tear trough turn inward and the malar plane rise gradually,
    # with no parallel cut under the lower lid.
    support-=1.83*g((u+16.27)/6.45,(v+1.63)/7.70)
    support+=.54*g((u+13.19)/7.57,(v+12.1)/5.61)
    support+=.45*g((u+2.13)/10.43,(b-1.83)/2.49)
    dy+=support*window*gate(depth,.46,3.96)
    d=np.column_stack((du*side,dy,dv))
    keep=np.linalg.norm(d,axis=1)>1e-5
    return ids[keep],d[keep]


def lobule(p):
    x,y,z=p.T
    ids=np.flatnonzero((np.abs(x)>63.)&(np.abs(x)<89.)&(y>-14)&(y<26)&(z>1511)&(z<1555))
    x,y,z=p[ids].T
    a=np.abs(x)
    h=z-1558.08-.51*(x<0)
    # Unfurl the lower rim around its retained anterior attachment, then
    # turn the underside back in at the root. X excursion of the free edge
    # precedes downward roll. These coordinates are not the source pixels.
    connect=gate(y,-12.,3.)*gate(y,24.5,13.8)*gate(h,-6.9,-25.4)*gate(h,-42.,-34.)
    lateral=gate(a,65.15,70.28)*connect
    da=(2.88+1.42*g((h+27.46)/7.29))*lateral
    a1=a+da
    fall=gate(a1,67.85,74.48)*connect
    dz=-(2.35+1.79*g((a1-78.46)/4.68))*fall
    dy=1.02*lateral
    d=np.column_stack((da*np.sign(x),dy,dz))
    keep=np.linalg.norm(d,axis=1)>1e-5
    return ids[keep],d[keep]


def taper(p,old):
    x,y,z=p.T
    ids=np.flatnonzero((np.abs(x)>14.)&(np.abs(x)<36.)&(z>1567.)&(z<1592.)&(y>100.)&(old<.43999))
    x,y,z=p[ids].T
    u,v=eye_uv(x,z)
    hi,lo,r=aperture(u,np.sign(x))
    depth=y-HEAD_ADVANCE-globe(u,v)
    top=(v-hi>-.71)&(v-hi<2.5)&(r<.414)
    surface=gate(depth,2.79,4.26)
    amount=np.maximum(surface,gate(r,.121,.395))*gate(r,.006,.113)
    weights=np.where(top,amount,1.)
    tone=old.copy()
    tone[ids]=.44+(old[ids]-.44)*weights
    return tone


def refine(p):
    # The rest coordinates are kept only for locating the native crease,
    # marking existing landmarks and attaching neutral material boundaries.
    q=p.copy()
    touched=np.zeros(len(p),bool)
    for section in (nape,orbit,lobule):
        ids,d=section(p)
        if touched[ids].any():
            raise ValueError('Unexpected shared region between local supports')
        if not np.isfinite(d).all():
            raise ValueError('Non-finite section')
        touched[ids]=True
        q[ids]+=d
        print(section.__name__,len(ids),'min/max offsets mm',d.min(axis=0),d.max(axis=0))
    return q
