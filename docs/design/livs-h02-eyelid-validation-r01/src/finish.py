"""H02 surface attributes, optical pattern, follicle coordinates and tapered strand geometry."""
from eye import *

def gridfaces(r,c,wrap=False):
    i=np.arange(r*c).reshape(r,c)
    if wrap:
        i=np.c_[i,i[:,0]]
    return np.stack((i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]),-1).reshape(-1,4)

def attr_skin(verts,index,eyes,guard=True):
    result=np.zeros_like(verts)
    for (side,e),ix in zip(eyes.items(),index):
        x,y,z=np.moveaxis(verts[ix],-1,0)
        x=x*e['s']
        q=e['q']
        base=np.asarray(e['p']['skin'])
        t=e['a'][None,:]
        upper=e['upper'][None,:]
        r=np.arange(ix.shape[0])[:,None]
        # Preserve the registered border exactly, including the shared nose.
        def fields(cx,tone):
            return g(x,z,cx,4,20.6,14),(1+tone)*g(x,z,cx-4,-8.5,15,5)
        occl,pigment=fields(e['cx'],q(32))
        if guard and (q(2) or q(32)):
            mask=smooth(len(ix)-9,band(56),r).astype(np.float32)
            def select(before,after):
                return np.where(mask==1.,after,np.where(mask==0.,before,lerp(before,after,mask)))
            ref0,ref1=fields(e['b']['center'][0],0.)
            occl,pigment=select(ref0,occl),select(ref1,pigment)
        rouge=g(x,z,41,-18,13,9)
        near=smooth(band(58),25,r)
        cols=np.broadcast_to(base,ix.shape+(3,)).copy()
        for mask,ratio in (
          (occl, (.57,.60,.64)), (rouge, (1.07,.81,.82)),
          (g(x,z,0,-5,6,16), (1.04,1.03,1.0)),
          (g(x,z,20,9,10,13),(.83,.84,.84)),
          (pigment,(.85,.79,.81)),
          (near*upper*(1-smooth(7,13,r)), (.70,.66,.69)),
          (upper*(1-smooth(5,8,r)),(.25,.17,.16)),
          (g(x,z,33,8,23,5),(.65,.61,.58)),
          (near*np.exp(-((t+.89)/.115)**2), (.82,.79,.84)),
          ((1-smooth(3,6,r))*np.where(upper,.90,.83), (.87,.55,.60)),
        ):
            cols*=1+mask[...,None]*(np.asarray(ratio)-1)
        result[ix]=cols
    return result

def optical(e,segments=192):
    R=e['radius']
    iris=e['irisD']/2
    A=np.arcsin(iris/R)
    theta=np.arange(segments)*2*np.pi/segments
    phi=np.r_[np.linspace(0,A*1.13,69)[1:],np.linspace(A*1.13,np.pi,94)[1:-1]]
    t,ph=np.meshgrid(theta,phi)
    x,y,z=R*np.sin(ph)*np.cos(t),-R*np.cos(ph),R*np.sin(ph)*np.sin(t)
    u=R*np.sin(ph)/iris
    # Radial bands and fibers are generated in the globe's own coordinates.
    seed=e['p']['seed']+73*e['s']
    rng=np.random.default_rng(seed)
    radial=np.interp(t,theta,rng.normal(size=segments))
    fiber=.075*np.sin(45*t+.55*np.sin(8*t)+u*5)+.097*np.sin(82*t+1.8*u)+.079*radial
    edge=1+.006*np.sin(23*t)+.013*fiber
    collarette=.31*np.exp(-((u-.60-.014*np.cos(27*t))/.09)**2)
    value=.51+.83*smooth(-.60,.75,-np.sin(t))+.16*np.cos(4*t+u)+collarette+fiber
    value*=1-.83*smooth(.85,edge-.04,u)
    body=np.array(e['p']['iris'])*np.maximum(.12,value[...,None])
    body*=lerp(np.array([.85,.88,.86]),np.array([1.1,.98,.90]),smooth(.92,.46,u)[...,None])
    pupil=np.asarray([.002,.0009,.0005])
    pigment=lerp(pupil,body,smooth(e['pupil']-.012,e['pupil']+.006,u)[...,None])
    pink=smooth(.46,.95,np.abs(x)/R)
    white=np.array([.36,.265,.211])*(.77 if e['id']=='M01' else 1.)*(1-pink[...,None]*np.array([.18,.36,.36]))
    cloudy=smooth(edge-.018,edge+.036,u)
    col=lerp(pigment,white,np.where(ph<np.pi/2,cloudy,1)[...,None])
    pts=np.stack((x,y,z),-1).reshape(-1,3)
    pts=np.vstack((pts,[0,-R,0],[0,R,0]))
    col=np.vstack((col.reshape(-1,3),pupil,[.69,.61,.515]))
    fs=gridfaces(len(phi),segments,True)[:,::-1]
    # Pole fans close the spherical contact proxy.
    a=np.arange(segments)
    b=segments*(len(phi)-1)+a
    fans=np.vstack((np.stack((np.full(segments,len(pts)-2),a,np.roll(a,-1)),1),
                    np.stack((np.full(segments,len(pts)-1),np.roll(b,-1),b),1)))
    return pts, fs,fans,col

def tapered(paths,radii,sides=5):
    count,steps,_=paths.shape
    tangent=np.gradient(paths,axis=1)
    tangent/=np.maximum(1e-12,np.linalg.norm(tangent,axis=2,keepdims=True))
    ref=np.where((np.abs(tangent[:,:,2])<.9)[...,None],[0.,0.,1.],[1.,0.,0.])
    normal=np.cross(tangent,ref)
    normal/=np.linalg.norm(normal,axis=2,keepdims=True)
    bitan=np.cross(tangent,normal)
    angles=np.arange(sides)*2*np.pi/sides
    radial=normal[:,:,None,:]*np.cos(angles)[None,None,:,None]+bitan[:,:,None,:]*np.sin(angles)[None,None,:,None]
    vs=paths[:,:,None,:]+radii[:,:,None,None]*radial
    fs=gridfaces(steps,sides,True)[None,:,:]+np.arange(count)[:,None,None]*(steps*sides)
    return vs.reshape(-1,3),fs.reshape(-1,4)

def lashes(e,G,style=None):
    """Shafts use barycentric roots on the moving lip. Upper and lower are generated separately."""
    up,dn,gauge,curl,count=e['p']['lash']
    rng=np.random.default_rng(e['p']['seed']+101*e['s'])
    q=e['q']
    paths=[]
    diam=[]
    pts=np.linspace(0,1,8)[None,:]
    for upper,N in ((True,count),(False,int(.55*count))):
        u=np.linspace(.12,.99,N)+rng.uniform(-.0055,.0055,N)
        if style is not None:
            # Shift towards irregularly spaced tufts, with common roots in all poses.
            u+=.0085*np.sin(39*np.pi*u)+.005*np.cos(23*np.pi*u)
        u=np.clip(u,0,.999)
        qidx=np.arccos(1-2*u)*G.shape[1]/(2*np.pi)
        if not upper:
            qidx=G.shape[1]-qidx
        k=qidx.astype(int)
        row=4 if upper and style is None else LIP
        root=lerp(G[row,k],G[row,k+1],(qidx-k)[:,None])
        growth=(up if upper else dn)*(.38+.68*smooth(.11,.76,u))*rng.uniform(.64,1.25,N)*(1+q(30))
        lateral=(u-.32)*1.19+rng.normal(0,.11,N) + .19*np.sin(41*np.pi*u)
        rise=rng.normal(.066 if upper else -.37,.105,N)
        b=e['blink']
        if style is not None:
            growth*=style['lash_scale'][int(not upper)]*(.93+.22*np.cos(43*u)+.11*np.sin(78*u))
            if not upper:
                rise+=.16*np.sin(17*u)+.07
                lateral+=.19*np.cos(23*u)
        if upper:
            rise-=.89*b
            lateral*=1+.28*u
        def path(v):
            return v[:,None]*growth[:,None]*pts
        delta=xyz(path(lateral)+path(.27*u)*pts,
            path(1-.38*lateral**2)-path(np.full(N,.17))*pts,
            path(rise)+path(np.full(N,curl if upper else -.22))*pts**1.65,e['s'])
        if upper:
            hood=smooth(.68,.98,e['cover_profile'][k])[:,None]
            delta[:,:,1]-=1.98*hood*(1-np.exp(-5*pts))
            if style is not None:
                # Emerge under the overhang first, before turning upward.
                delta[:,:,1]-=(.24+.80*hood)*(1-np.exp(-9*pts))
            delta[:,:,2]=lerp(delta[:,:,2],delta[:,:,2]*smooth(.11,.68,pts)-.22*np.sin(pts*np.pi),hood)
        paths.append(root[:,None,:]+delta)
        diam.append(gauge*(1.62 if upper else .52)*rng.uniform(.7,1.17,(N,1))*(1-.955*pts**1.24))
        if style is not None:
            diam[-1]*=style['lash_gauge'][int(not upper)]
    return tapered(np.vstack(paths),np.vstack(diam))

def brow(e,tree,style=None):
    """A brow pad and individual locks, bound to the underlying forehead by depth queries."""
    base=np.array(e['b']['brow'],float)
    base[:,1]+=e['q'](28)*np.array([.25,.55,.85,1,.65,.3])
    x0,x1=base[0,0],base[-1,0]
    def point(t,h,d):
        x=lerp(x0,x1,t)
        z,w=np.moveaxis(polylut(x,base,style is not None),-1,0)
        taper=np.sqrt(np.maximum(.0001,1-np.maximum(0,1-t/.078)**2))
        if style is None:
            z=z+h*w*.5*taper
            x=x+(.25*h+1.12*h*h)*(1-smooth(0,.17,t))
        else:
            # A rounded medial cap preserves the centre line and avoids a pointed apex.
            taper=.70+.30*smooth(0,.08,t)
            z=z+h*w*.5*taper
            if e['id']=='M01':
                z+=1.52*smooth(22,29,x)*smooth(43,36,x)*np.maximum(-h,0)**2
            x=x+style['brow_head_curve']*(h*h+.08*h)*(1-smooth(.0,.18,t))
        shape=x.shape
        proj=[tree.ray_cast((float(xx*e['s']),-100.,float(zz)),(0.,1.,0.))[0]
              for xx,zz in zip(x.flat,z.flat)]
        if any(a is None for a in proj):
            raise ValueError('brow lost its anchor')
        ground=-np.array([p[1] for p in proj]).reshape(shape)
        depth=taper*(1.2-.48*t)*np.maximum(.0,1-h*h)**.72*smooth(1,.91,t)
        if style is not None:
            depth*=style['brow_rise']*smooth(-.02,.07,t)
        return xyz(x,ground+depth+d,z,e['s'])
    h,t=np.meshgrid(np.linspace(-1,1,13),np.linspace(0,1,91))
    v=point(t,h,.018-.078*np.abs(h)**4 if style is None else .065)
    f=gridfaces(*t.shape)
    if e['s']==1:
        f=f[:,::-1]
    N=376
    rng=np.random.default_rng(e['p']['seed']+41*e['s'])
    rt=rng.uniform(.014,.943,(N,1))
    hh=rng.uniform(-1.04,1.02,(N,1))
    u=np.linspace(0,1,6)
    dt=rng.uniform(.088,.24,(N,1))*(.7+.3*smooth(0,.36,rt))
    curve=rt+np.minimum(dt,.999-rt)*u
    h2=hh*(1-.19*u)+(.68-.98*rt)*u+.17*np.sin(np.pi*u)
    h2-=.48*u**2
    if style is None:
        hair=point(curve,np.clip(h2,-1.03,1.03),.017+.078*np.sin(np.pi*u))
    else:
        h2+=.24*np.sin(np.pi*u)*(1-smooth(.03,.26,rt))
        hair=point(curve,np.clip(h2,-1.055,1.055),.080+.14*np.sin(np.pi*u))
    r=(.11 if style is None else style['fiber_gauge'])*(1+e['q'](29))*rng.uniform(.72,1.2,(N,1))*(1-.94*u**1.5)
    return (v.reshape(-1,3),f),tapered(hair,r,4)
