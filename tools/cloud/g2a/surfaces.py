"""Section coordinates, oriented open surfaces, and exclusive laminae (SI)."""
from dataclasses import dataclass
import numpy as np
from common import require
from metrology import moments

N = 96               # samples per limb ring; single trunk uses two fused arcs
HALF = 16            # stations per half length in ordinary segments


def circle(n=N):
    angle = np.arange(n)*(2*np.pi/n)
    xy = np.column_stack((np.cos(angle), np.sin(angle)))
    xy[::n//4] = [[1,0],[0,1],[-1,0],[0,-1]]
    return xy


def ellipse(area, ratio, n=N):
    """Polygon with exact area. Preserve aspect and principal-axis extrema."""
    a,r = np.broadcast_arrays(np.asarray(area), np.asarray(ratio))
    require(np.all(a>0) and np.all(r>0), 'nonpositive area or ratio')
    radius = np.sqrt(a / (np.pi*np.sinc(2/n)))
    axes = np.stack([radius*np.sqrt(r),radius/np.sqrt(r)],axis=-1)
    return axes[...,None,:]*circle(n)


def strips(low, high, closed=True):
    """Winding follows circumferential direction, then axial direction."""
    if closed:
        low,high = (np.concatenate([a,a[..., :1]],axis=-1) for a in (low,high))
    a,b,c,d = [v.ravel() for v in (low[...,:-1], low[...,1:], high[...,1:], high[...,:-1])]
    return np.vstack([np.c_[a,b,c], np.c_[a,c,d]])


@dataclass
class Surface:
    v: np.ndarray
    f: np.ndarray
    # A port is an ordered CCW ring in a common frame, plus outward winding ±1.
    ports: dict
    mid: np.ndarray

    def closed(self):
        vv = [self.v]
        ff = [self.f]
        for j,(sign,ring) in enumerate(self.ports.values()):
            vv.append(self.v[ring].mean(axis=0,keepdims=True))
            face = np.c_[ring,np.roll(ring,-1),np.full(len(ring),len(self.v)+j)]
            ff.append(face[:,::sign])
        return np.vstack(vv),np.vstack(ff)

    def volume(self):
        return moments(*self.closed(),1.)['volume_m3']

    def layer(self, inner):
        if inner is None:
            return self.closed()
        require(self.ports.keys()==inner.ports.keys(),'different tissue cuts')
        offset = len(self.v)
        faces = [self.f,inner.f[:,::-1]+offset]
        for key,(sign,outer) in self.ports.items():
            inside,ring = inner.ports[key]
            require(sign==inside and len(outer)==len(ring),'cap ownership mismatch')
            faces.append(strips(outer,ring+offset)[:,::sign])
        return np.vstack((self.v,inner.v)),np.vstack(faces)


def loft(rings, bottom, top, mid, tip=None):
    """Input rings ascend along local Z. A single terminal tip closes a dome."""
    count,n,_ = rings.shape
    ids = np.arange(count*n).reshape((count,n))
    faces = strips(ids[:-1],ids[1:])
    v = rings.reshape((-1,3))
    ports = {bottom:(-1,ids[0])}
    if tip is not None:
        cap = np.c_[ids[-1],np.roll(ids[-1],-1),np.full(n,len(v))]
        faces = np.vstack([faces,cap])
        v = np.vstack([v,tip])
    else:
        ports[top] = (1,ids[-1])
    return Surface(v,faces,ports,ids[mid])


def area_curve(t, triple, mode, shoulder=.27):
    """A: prescribed piecewise linear area. B: soften changes of tangent.

    The ramp for each half satisfies f(u)+f(1-u)=1. Its mean is exactly 1/2.
    The midpoint, endpoints and both half integrals remain locked.
    """
    a,m,b=triple
    u = np.where(t<.5,2*t,2*t-1)
    if mode=='field':
        q = np.minimum(u,1-u)
        h = np.where(q<shoulder, q*q/(2*shoulder), q-shoulder/2)/(1-shoulder)
        u = np.where(u<=.5,h,1-h)
    return np.where(t<.5,(1-u)*a+u*m,(1-u)*m+u*b)


def solve_bulge(construct, target, *, relative=.000035):
    """Correct only between fixed stations. Never modify density or a fixed cut."""
    gain = 0.
    previous = None
    for k in range(6):
        surface = construct(gain)
        error = surface.volume()/target - 1
        if abs(error)<=relative:
            return surface, gain
        slope = .5 if previous is None else (error-previous[1])/(gain-previous[0])
        previous = gain,error
        require(slope>.05, 'cannot bracket free-section correction')
        gain -= error/slope
        require(abs(gain)<.025,'excessive free-section correction')
    raise ValueError('failed discrete volume solve')


def ellipsoid(center, axes, rotation):
    """Symmetric closed ellipsoid with isolated poles. Coordinates in metres."""
    p = np.linspace(-np.pi/2,np.pi/2,4*HALF+1)[1:-1]
    xy = np.cos(p)[:,None,None]*circle()[None,:,:]
    v = np.c_[xy.reshape(-1,2),np.repeat(np.sin(p),N)]
    f = np.arange(len(v)).reshape(-1,N)
    t = strips(f[:-1],f[1:])
    t = np.vstack((t,np.c_[np.roll(f[0],-1),f[0],np.full(N,len(v))],
                   np.c_[f[-1],np.roll(f[-1],-1),np.full(N,len(v)+1)]))
    v = np.vstack([v,[0.,0.,-1.],[0.,0.,1.]])
    # The geometric hand dimensions stay fixed. Only the free depth is solved.
    v *= axes
    v[:,1] *= (4*np.pi/3*np.prod(axes))/moments(v,t,1)['volume_m3']
    return Surface(center+v @ rotation,t,{},f[len(f)//2])


def support(areas, center, plate, plate_y, tau, scale, mode):
    """Rectangular sole and support crown, one piece, no buried lid.

    The top annulus of the plate uses the radial projections of the crown base
    plus the four true corners. The sole's closed cap uses the same perimeter.
    """
    t = np.linspace(0,1,HALF+1)
    z = tau+t*(.09-tau)
    x,y = plate[0]/2, plate_y
    r = .70+.35*t
    cross = ellipse(np.interp(t,[0,1],areas),r)
    xy = cross[0]
    # Each corner splits exactly one angular edge. Consecutive radial projections
    # otherwise lie on one of the four sides.
    f = np.full(N, np.inf)
    np.divide(x,abs(xy[:,0]),out=f,where=xy[:,0]!=0)
    g = np.full(N, np.inf)
    np.divide(np.where(xy[:,1]<0,y[0],y[1]),xy[:,1],out=g,where=xy[:,1]!=0)
    require(np.min(np.minimum(f,g))>1.,'crown outside foot support')
    proj = xy*np.minimum(f,g)[:,None]
    step = np.array([np.sqrt(areas[0]*.70),np.sqrt(areas[0]/.70)])
    corners = {}
    for a,b in ((x,y[1]),(-x,y[1]),(-x,y[0]),(x,y[0])):
        u = np.arctan2(b/step[1],a/step[0])%(2*np.pi)*N/(2*np.pi)
        if abs(u-round(u))>1e-10:
            corners[int(u)] = [a,b]
    rectangle = []
    j = []
    for i in range(N):
        j.append(len(rectangle))
        rectangle.append(proj[i])
        if i in corners:
            rectangle.append(corners[i])
    m = len(rectangle)
    v = np.vstack([np.c_[rectangle,np.zeros(m)],np.c_[rectangle,np.full(m,tau)],
                   np.c_[cross.reshape(-1,2),np.repeat(z,N)]])
    v[:,:2] = center+scale*v[:,:2]
    rings = 2*m+np.arange((HALF+1)*N).reshape(-1,N)
    flat = []
    for i in range(N):
        a,b = m+j[i],m+j[(i+1)%N]
        c,d = rings[0,(i+1)%N],rings[0,i]
        if i in corners:
            flat.extend([(a,a+1,d),(a+1,b,c),(a+1,c,d)])
        else:
            flat.extend([(a,b,c),(a,c,d)])
    faces = np.vstack([strips(np.arange(m),np.arange(m,2*m)), flat, strips(rings[:-1],rings[1:])])
    return Surface(v,faces,{'sole':(-1,np.arange(m)), 'ankle':(1,rings[-1])},rings[HALF//2])
