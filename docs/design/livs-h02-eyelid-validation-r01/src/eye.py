"""H02 design fixture. No mesh input. x lateral, z up, D anterior; world=(s*x,-D,z)."""
from __future__ import annotations
from pathlib import Path
import hashlib, json
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
STUDY = json.loads((ROOT / 'inputs/study.json').read_text())
SCULPT = json.loads((ROOT / 'inputs/sculpt.json').read_text())
SUBJECTS = ('M01', 'F01')
SIDES = {'R': -1, 'L': 1}
FINE, QUICK = 256, 128
RIM, LIP, FOLD = 0, 5, 15
# Subdivide the steep brow/bridge roll-off without changing its control field.
BANDS=np.unique(np.r_[np.arange(47),np.arange(5.5,27,1.)])
def band(n):
    return 29+int(np.searchsorted(BANDS,n-29))

def digest(x):
    return hashlib.sha256(np.ascontiguousarray(x, dtype='<f4').tobytes()).hexdigest()

def smooth(a,b,x):
    y=np.clip((x-a)/(b-a),0,1)
    return y*y*(3-2*y)

def g(x,z,a,b,u,v):
    return np.exp(-((x-a)/u)**2-((z-b)/v)**2)

def xyz(x,d,z,s):
    return np.stack(np.broadcast_arrays(s*x,-d,z), -1)

def lerp(a,b,t):
    return a+(b-a)*t

def polylut(t,points,monotone=False):
    """Catmull-like cubic Hermite on increasing x knots."""
    q=np.asarray(points,float)
    h=np.diff(q[:,0])
    slopes=np.diff(q[:,1:],axis=0)/h[:,None]
    m=np.vstack((slopes[0],(slopes[:-1]+slopes[1:])*0.5,slopes[-1]))
    if monotone:
        a,b=slopes[:-1],slopes[1:]
        same=a*b>0
        m[1:-1]=np.divide(2*a*b,a+b,out=np.zeros_like(a),where=same)
    k=np.clip(np.searchsorted(q[:,0],t)-1,0,len(h)-1)
    h=h[k,None]
    u=((np.clip(t,q[0,0],q[-1,0])-q[k,0])[...,None]/h)
    return lerp(q[k,1:],q[k+1,1:],u*u*(3-2*u))+h*u*(1-u)*((1-u)*m[k]-u*m[k+1])

def expand(recipe):
    if isinstance(recipe,str):
        recipe=STUDY['recipes'][recipe]
    return {side:{**{k:v for k,v in recipe.items() if k not in SIDES},**recipe.get(side,{})} for side in SIDES}

def params(person,side,changes):
    p=STUDY[person]
    b=p[side]
    for k,v in changes.items():
        if k not in STUDY['controls']:
            raise ValueError(f'unknown {k}')
        _,lo,hi=STUDY['controls'][k]
        if not np.isfinite(v) or not lo<=v<=hi:
            raise ValueError(f'{side} {k} outside [{lo},{hi}]')
    q=lambda k:changes.get('E%02d'%k,0.)
    cx,dc,cz=b['center']
    W,med,lat,up,low=b['aperture']
    tilt=np.tan(np.deg2rad(q(8)))*W/2
    med+=q(3)-tilt
    lat+=q(3)+tilt+q(24)*0.35
    up+=q(3)+q(7)*0.63
    low+=q(3)-q(7)*0.37
    widths=np.array(b['widths'])+[q(14),q(15),q(16)]
    return dict(id=person,p=p,b=b,side=side,s=SIDES[side],cx=cx+q(2),dc=dc+q(4),cz=cz+q(3),
                radius=b['radius']+q(5)/2, span=W+q(6),mid=cx+q(2)+b['offset'],
                med=med,lat=lat,top=up,low=low, widths=widths,
                TU=b['thick'][0]+q(18),TL=b['thick'][1]+q(19),cover=changes.get('E13',b['cover']),
                plate=p['plate']+q(22),fat=p['fat']+q(23), irisD=b['irisD']+q(25),pupil=b['pupil']+q(26),q=q)

def face(e,x,z):
    """Regional primary planes. No absolute-Y join at the bridge."""
    h=e['p']['half']
    base,drop,ridge,cheek,hollow,nose,width,furrow=e['p']['face']
    u=x/h
    lat=x*x/np.sqrt(x*x+0.90**2)
    d=base-drop*(1.11*u)**2 - 13*u**8 - 24*u**16 - 0.0039*z**2
    d+=ridge*g(lat,z,26,16.5,25,10)
    d+=cheek*g(lat,z,35,-19,21,14)
    d+=2.1*g(lat,z,52,-10,12,10)
    d-=1.35*g(lat,z,58,10,10,17)
    d-=hollow*g(lat,z,31,0,18,12)
    d+=2.15*g(lat,z,0,14,13.5,9)
    d+=1.65*g(lat,z,24,12,20,5.1)+1.15*g(lat,z,11,9,6,7.5)
    d-=1.35*g(lat,z,37,6,18,7)+.74*g(lat,z,21,-3,6.8,6)
    d+=(4.3 if e['id']=='M01' else 3.65)*g(lat,z,32,14.7,22.4,7.55)
    d+=1.72*g(lat,z,13,17,10,7.7)-2.40*g(lat,z,56,5,10,10)
    d+=1.30*g(lat,z,31,-15,17,8)+1.15*g(lat,z,43,-13,15,6)
    d-=furrow*g(lat,z,6+0.018*(z-16)**2,17,1.8,6.2)
    d+=g(lat,z,0,-18,width+0.003*(z+6)**2,24)*(nose+8.8-0.22*(z+17))
    d+=7.6*g(lat,z,0,-35,10,9.8)+4*g(lat,z,11,-39,5.8,6.0)
    d+=1.9*g(lat,z,17,-21,9,21)
    d+=1.36*g(lat,z,0,-3,6.8,10)-1.1*g(lat,z,8.2,-10,3.6,10)
    if SCULPT['chart']!='H02.surface.v1':
        raise ValueError('sculpt chart mismatch')
    for _,x0,z0,sx,sz,delta in SCULPT[e['id']]:
        d+=delta*g(lat,z,x0,z0,sx,sz)
    return d

def loop(e,n,blink=0.,pitch=0.):
    """Cyclic index 0 medial, n/2 lateral, first half upper."""
    t=np.arange(n)*(2*np.pi/n)
    a=-np.cos(t)
    b=np.sin(t)
    a[[n//4,n*3//4]]=0.
    b[[0,n//2]]=0.
    top=np.arange(n)<=n//2
    j=np.abs(a)
    extent=np.maximum(0,1-a*a)
    u=(a+1)*0.5
    q=e['q']
    w=e['span']
    x=e['mid']+a*w/2
    med,lat=e['med'],e['lat']
    cu,cl,skew,under=e['b']['curve']
    line=lerp(med,lat,u)
    pivot=(med+lat)*0.5
    bend=(lat-med)*0.33*a
    corner=lerp(q(9),q(10),u)
    epicanthal=np.exp(-((a+0.84)/0.17)**2)
    zu=line+extent**(cu+corner)*((e['top']-pivot)*(1+(skew+q(11))*a)-bend-1.0*epicanthal)
    zl=line+extent**(cl+corner)*((e['low']-pivot)*(1+(under+q(12))*a)-bend+0.32*epicanthal)
    look=e['radius']*np.sin(np.deg2rad(pitch))*extent
    zu+=look*0.59
    zl+=look*0.29
    zl+=.76*np.exp(-((a+.65)/.21)**2)*extent - .56*np.exp(-((a-.29)/.45)**2)*extent
    zu-=.63*extent*np.exp(-((a+.79)/.12)**2)
    target=.22*e['top']+.78*e['low']-1.28+.35*look
    seam=lerp(target,np.where(a<0,med,lat),smooth(0,1,j))
    zopen=np.where(top,zu,zl)
    z=lerp(zopen,seam,blink)
    z=np.where(blink==1,seam,z)
    nx=np.sign(a)*np.clip((j-0.65)/0.35,0,1)**2
    nz=np.where(top,1.,-1.)*np.sqrt(np.maximum(0,1-nx*nx))
    return a,b,x,z,top,nx,nz,zopen,zu,zl

def skin(e,n=FINE,blink=0.,pitch=0.):
    """Build a single continuous chart per orbit, returning its support metadata too."""
    a,b,x,z,top,nx,nz,zopen,zu,zl=loop(e,n,blink,pitch)
    q=e['q']
    person=e['p']
    s=e['s']
    cx,dc,cz,R=e['cx'],e['dc'],e['cz'],e['radius']
    j=np.abs(a)
    cant=smooth(0.63,1,j)
    epi=np.exp(-((a+0.89)/0.165)**2)
    u=np.clip(a/0.6,-1,1)
    wi,wc,wo=e['widths']
    width=wc+0.5*(wo-wi)*u+(0.5*(wo+wi)-wc)*u*u + q(17)*np.sin(np.pi*u)
    width+=0.45*(zopen-z)
    width=lerp(np.where(top,width,3.35),2.8,cant)
    T=lerp(np.where(top,e['TU'],e['TL']),1.24,cant)
    cover=e['cover']
    c=np.clip(cover-0.66*a*4*cover*(1-cover)+q(23)*0.15,0,1)
    if e.get('hood') is not None:
        low,high=e['hood']
        c=smooth(low,high,c)
    c=c*(1-blink*0.89)
    c=np.where(top,c,0.)
    hood_tip=c*smooth(.59,.85,j)
    c=c*(1-smooth(.74,.846,j))
    # The fold tucks into the canthal pad rather than terminating in a deep exposed notch.
    initial_width=width
    decay=hood_tip*(1-smooth(.86,.995,j))
    width=lerp(width,.59,decay)
    strength=(1-cant)*np.where(top,1-0.88*blink,1)*(1-hood_tip*smooth(.79,.95,j))
    dx=x-cx
    dz=z-cz
    safe=(R+0.092)**2-dx*dx-dz*dz
    if safe.min()<=0.35:
        raise ValueError(f"{e['side']} opening beyond globe reserve")
    initial=dc+np.sqrt(safe)
    def plane(X,Z):
        # Posterior orbital roll-off, lateral corner set back from medial.
        return dc+R+T - (0.69*(X-cx)**2+0.87*(Z-cz)**2)/(2*R) - 2.38*smooth(.33,1,a) + (0.35+q(20))*epi - .46*smooth(.76,1,-a)
    lip=plane(x,z)
    wlist=[]
    dlist=[]
    for w,f in ((0,0),(0.008,.20),(.025,.48),(.060,.71),(.132,.90),(.25,1.)):
        wlist.append(w+0*a)
        dlist.append(lerp(initial,lip,f))
    valley=person['foldDeep']+q(22)
    roll=(person['lowerRoll']+q(21))*(.60+.40*np.exp(-((a-.15)/.54)**2))
    for k in range(1,11):
        u0=k/10
        w=lerp(.25,width,u0)
        wlist.append(w)
        upper=((.32+.11*a)*np.sin(u0*np.pi)-valley*smooth(.5,1,u0))*(1-hood_tip)
        lower=roll*.55*np.sin(u0*1.85)
        dlist.append(plane(x+nx*w,z+nz*w)+strength*np.where(top,upper,lower))
    # A continuous buried sulcus. The outer return doubles back over the inner lamina.
    for k in range(1,15):
        v=k/14
        step=1.85*v
        w=lerp(initial_width+step-c*(initial_width+1.21)*smooth(.21,.86,v),.59+.45*v,decay)
        wlist.append(w)
        rise=lerp(-valley,e['fat']+.56*c,lerp(smooth(.02,.85,v),smooth(-.025,1.14,v),c))
        rise=lerp(rise, .23*v,hood_tip)
        lower=roll*.55*np.sin(1.85+v*1.35)
        dlist.append(plane(x+nx*w,z+nz*w)+strength*np.where(top,rise,lower))
    end=wlist[-1]
    half,height=person['half'],person['height']
    lim=np.maximum(j,np.abs(b))
    xt=half*.5*(1+a/lim)
    zt=height*b/lim
    # The support and neighboring planes take over gradually.
    weights=[0.]*len(wlist)
    for v in BANDS[1:]/46.:
        k=18*v+18*v*v
        w=end+k
        wlist.append(w)
        fall=.45+(.55*np.exp(-(k/4.8)**2))
        rise=lerp(e['fat']+.56*c,.23,hood_tip)*fall+q(1)*smooth(0,4,k)
        lower=roll*(.55*np.sin(3.20)*np.exp(-k)-.42*np.exp(-((k-2.55-a*.4)/1.75)**2))
        hood=plane(x+nx*w,z+nz*w)+strength*np.where(top,rise,lower)
        dlist.append(hood)
        weights.append(smooth(.02,.80,v))
    w=np.array(wlist)
    h=np.array(weights)[:,None]
    v=np.r_[np.zeros(29),BANDS/46.][:,None]
    u=np.where(v>0,w-end,0)
    out=w-u+6*np.tanh(u/6)
    X=lerp(x+nx*out,xt+(half/2-xt)*.23*(1-v),h)
    Z=lerp(z+nz*out,zt*(1-.23*(1-v)),h)
    X[-1],Z[-1]=xt,zt
    blend=smooth(0.35,10.5+1.2*a,u)
    bridge=smooth(20,7.4,X)*smooth(.28,4.1,w)
    brow_support=np.where(top,smooth(0.,6.85,u)*smooth(.91,.59,j),0.)
    blend=1-(1-blend)*(1-bridge)*(1-brow_support)
    D=lerp(np.array(dlist),face(e,X,Z),blend)
    # A protective orbital substrate, smoothly under the softer face transition.
    r2=(X-cx)**2+(Z-cz)**2
    bulb=dc+np.sqrt(np.maximum(R*R-r2,0))+.46
    D+=np.where((r2<R*R)&(w>.24),np.logaddexp(0,10*(bulb-D))/10,0.)
    return xyz(X,D,Z,s),dict(w=w,upper=top,initial=initial,width=width,cover_profile=c,blink=blink,
                               zopen=zopen,a=a,r=R,center=np.array([s*cx,-dc,cz]))

def chart_indices(n,rows):
    """Join midline by index, not coincident duplicates. The remaining rim and crop are open."""
    k=np.arange(rows*n).reshape(rows,n)
    rr=k+rows*n
    seam=np.r_[0:n//8+1,7*n//8:n]
    rr[-1,seam]=k[-1,seam]
    used,inverse=np.unique(np.stack((k,rr)),return_inverse=True)
    return inverse.reshape(2,rows,n),used

def chart_faces(idx):
    # upper track medial -> lateral, radial rows outward in image XZ
    it=[]
    for side,I in zip(SIDES,idx):
        shell=np.stack((I[:-1],np.roll(I[:-1],-1,1),np.roll(I[1:],-1,1),I[1:]),-1).reshape(-1,4)
        it.append(shell if side=='L' else shell[:,::-1])
    return np.vstack(it)

def pair(person,recipe='base',n=FINE,blink=0.,pitch=0.,hood=None):
    cfg=expand(recipe)
    eyes={side:params(person,side,cfg[side]) for side in SIDES}
    grid=[]
    for side,e in eyes.items():
        e['hood']=hood
        data,meta=skin(e,n, cfg[side].get('E31',blink),pitch)
        e.update(meta)
        grid.append(data)
    arr=np.stack(grid)
    idx,used=chart_indices(n,arr.shape[1])
    verts=arr.reshape(-1,3)[used].astype(np.float32)
    if not np.isfinite(verts).all():
        raise ValueError('invalid vertex')
    return verts,idx,eyes
