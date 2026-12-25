"""The only topology change. Two lower ports, one upper port, one saddle.

A lofts the exact union of ellipse sections. B reconstructs the zero boundary
of a local volume using a differentiable compact minimum across X=0. Only the
central strip changes that minimum. The zero set is traced directly so the
specified ports need no voxel snapping or post-welding.
"""
import numpy as np
from scipy.optimize import brentq
from common import require
from surfaces import Surface, N, HALF, strips, ellipse, area_curve

ARC = np.sin(np.linspace(0, np.pi, N+1))
ARC[[0,-1]] = 0.
SIGN = np.sign(np.arange(N+1)-N//2)


def geometry(t, span, mode):
    u = np.clip(2.*t,0.,1.)
    if mode=='field':
        # Horizontal speed vanishes at the interfaces. Smooth the crease of
        # min((x-c)^2,(x+c)^2) only where the girdle actually branches.
        v = u*u*(3.-2.*u)
        w = .077*(1.-np.cos(np.pi*np.minimum(1.,u/.73)))/2
    else:
        v = u
        w = np.zeros_like(t)
    return span*(1.-v), w, 1.05+.2*v


def profile(h,c,w,r,join,blend):
    """Trace the right half of F = x²+c²−2c soft_abs(x)+r² y²−h = 0."""
    outer = c+np.sqrt(np.maximum(h,0))
    inside = w>c
    # When w > c and h < (w-c)^2 the whole contour is inside the strip.
    confined = inside & (h<(w-c)**2)
    if np.any(confined):
        v = confined
        outer[v] = np.sqrt(np.maximum(0,(h[v]-join[v])/(1.-c[v]/w[v])))
    inner = np.maximum(c-np.sqrt(np.maximum(h,0)),0)
    section = (w>0)&(c>w)&(h<join)&(inner<w)
    if np.any(section):
        v = section
        inner[v] = np.sqrt((join[v]-h[v])/(c[v]/w[v]-1.))
    inner[h>=join]=0.
    b = blend[:,None]
    x = inner[:,None]+(outer-inner)[:,None]*ARC*((1-b)*ARC+b)
    width = w[:,None]
    offset = np.divide(np.maximum(width-x,0)**2,2*width,
                       where=width>0,out=np.zeros_like(x))
    y2 = h[:,None] - (x-c[:,None])**2 + 2*c[:,None]*offset
    y = np.sqrt(np.maximum(0,y2))/r[:,None]*SIGN
    y[h<=join,0] = 0.
    y[:,-1] = -y[:,0]
    # Right half oriented from medial to lateral along the rear.
    area = np.sum(x[:,:-1]*y[:,1:]-x[:,1:]*y[:,:-1],axis=1)
    return x,y,area


def lower_sections(area_at, span, mode):
    """Lock the saddle to a single sample, refine on both sides of the neck."""
    def residual(t):
        tt = np.array([t])
        c,w,r=geometry(tt,span,mode)
        if c[0]<=w[0]:
            return -area_at(tt)[0]
        join = c*(c-w)
        return (profile(join,c,w,r,join,np.zeros(1))[2]-area_at(tt))[0]
    saddle = brentq(residual,0.,.5,xtol=1e-14)
    split = max(7,round(saddle*62))
    left = saddle*(1-np.linspace(1,0,split+1)**1.65)
    right = saddle+(.5-saddle)*np.linspace(0,1,33-split)[1:]**1.5
    t = np.r_[left,right]
    c,w,r = geometry(t,span,mode)
    join = c*(c-w)
    target = area_at(t)
    # One implicit level per height. Polygon areas, not nameplate diameters.
    lo = np.where(c>w,0,join)
    hi = lo+target*r*1.6
    lo[split:] = join[split:]
    hi[:split] = join[:split]
    lo[split]=hi[split]=join[split]
    blend = np.sqrt(np.maximum(t-saddle,0)/(.5-saddle))
    for _ in range(49):
        trial = (lo+hi)/2
        small = profile(trial,c,w,r,join,blend)[2] < target
        lo = np.where(small,trial,lo)
        hi = np.where(small,hi,trial)
    x,y,actual = profile((lo+hi)/2,c,w,r,join,blend)
    require(np.max(abs(target-actual))<5e-12,'pelvic level solve')
    return t,x,y,split


def pelvic_surface(area_at,span,mode):
    t,x,y,split = lower_sections(area_at,span,mode)
    # Downstream halves use one common meridian in the merged domain.
    pts = []
    sides = []
    for s in [1,-1]:
        tags = np.empty_like(x,dtype=int)
        for j,u in enumerate(t):
            k = N if j<=split else N+1
            for i in range(k):
                if s==-1 and j>=split and i in (0,N):
                    tags[j,i]=sides[0][j,i]
                else:
                    tags[j,i]=len(pts)
                    pts.append([x[j,i]*s,y[j,i],.95+.13*u])
            if j<=split:
                tags[j,-1]=tags[j,0]
        sides.append(tags)
    right,left=sides
    lr = np.roll(right[0,:N],-N//2)
    ll = left[0,(-np.arange(N))%N]
    # Replace the port limit by its exact angular samples (the inverse solve
    # above has identical extrema, but different floating point rounding).
    pts = np.asarray(pts)
    ring = ellipse(area_at(np.array([0.]))[0]/2,1.05,N)
    pts[lr,:2]=ring+[span,0]
    pts[ll,:2]=ring+[-span,0]
    mid = np.r_[right[-1,N//2:N],left[-1,N:0:-1],right[-1,:N//2]]
    pts[mid,:2]=ellipse(area_at(np.array([.5]))[0],1.25,2*N)
    top = np.linspace(.5,1,HALF+1)[1:]
    xy = ellipse(area_at(top),1.25,2*N)
    upper = np.c_[xy.reshape(-1,2),np.repeat(.95+.13*top,2*N)]
    ids = np.vstack([mid,len(pts)+np.arange(len(upper)).reshape(-1,2*N)])
    f = np.vstack([strips(right[:-1],right[1:],False),
                   strips(left[:-1],left[1:],False)[:,::-1],
                   strips(ids[:-1],ids[1:])])
    return Surface(np.vstack([pts,upper]),f,{'hip.R':(-1,lr),'hip.L':(-1,ll),
                                            'pelvis_waist':(1,ids[-1])},mid)
