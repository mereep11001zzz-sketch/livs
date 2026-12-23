"""F01 | Closed offset shells cut along bra and brief pattern boundaries."""
import numpy as np
from field import gate, g, unit, normals, adjacency, connected_components
from seams import rim_edges, ordered_loops
from figure import pose_A,diffuse_A,POSTURE


def bra_pattern(x,y,z):
    y = y-POSTURE(z)[0]
    a = np.abs(x)
    back = gate(y,40,-49)
    low = z - 1163.9 - 2.54*g(a/65.) - 2.7*back
    # Front and back necklines meet two straps over the clavicles.
    low_neck = 1279.8 + 18.9*back
    h = (z-low_neck)
    inner = 84.25-9.63*back
    inner -= 27.*gate(z,1368.,1294.)*back
    r = a/inner
    neckline = (75.6*r**2.74+74.1*r**8.62-h)/np.sqrt(1+sq_edge(r))
    armhole = 127.8-12.12*gate(z,1171.+.27*np.abs(y),1207.+.43*np.abs(y))
    armhole -= 12.3*gate(z,1214.+.58*np.abs(y),1270.+.94*np.abs(y))
    armhole -= 9.36*back*gate(z,1202,1314)
    armhole += 2.41*gate(z,1209,1176)
    side = np.minimum(armhole,125.31)-a
    return np.minimum(np.minimum(low,neckline),np.minimum(side,1422.-z)), low


def sq_edge(r):
    return (2.41*r**1.74+7.18*r**7.62)**2


def brief_pattern(x,y,z):
    a = np.abs(x)
    y = y-POSTURE(z)[0]
    top = 991.4+12.3*gate(y,42,-97)+7.9*gate(a,42,163)-6.3*g(a/64.1)-z
    # Rounded sports leg openings. Preserve a broad fully covered saddle,
    # follow the hamstring root behind, and lift the side toward the hip.
    front = 824.3+102.8*gate(a,8.,164.)
    rear = 807.4+25.1*gate(a,10.,99.)+80.6*gate(a,82.,176.)
    bottom = z-rear-(front-rear)*gate(y,-67.,65.)
    trim = 192.-33.7*gate(z,886,980)-a
    return np.minimum(np.minimum(top,bottom),trim), top


def patch(p,t,n,level,weight):
    inside = level>=0
    selected = t[inside[t].any(axis=1)]
    full = inside[selected].all(axis=1)
    ids = np.flatnonzero(inside)
    ref = np.full(len(p),-1,np.int32)
    ref[ids] = np.arange(len(ids))
    crossings = {}
    edge_tri = []
    for tri in selected[~full]:
        loop = []
        for i in range(3):
            aa,bb = tri[i],tri[(i+1)%3]
            if inside[aa]:
                loop.append(ref[aa])
            if inside[aa]!=inside[bb]:
                key = (min(aa,bb),max(aa,bb))
                loop.append(crossings.setdefault(key,len(crossings))+len(ids))
        edge_tri.append([loop[0],loop[1],loop[2]])
        if len(loop)==4:
            edge_tri.append([loop[0],loop[2],loop[3]])
    a,b = np.asarray(list(crossings)).T
    alpha = np.clip(level[a]/(level[a]-level[b]),.06,.94)[:,None]
    def interpolate(values):
        return np.vstack((values[ids],(1-alpha)*values[a]+alpha*values[b]))
    return (interpolate(p),np.vstack((ref[selected[full]],edge_tri)),
            unit(interpolate(n)),interpolate(weight[:,None]).ravel())


def dress(p,t,n,name,weight):
    pattern = bra_pattern if name=='Bra' else brief_pattern
    margin,_ = pattern(*p.T)
    q,faces,direction,W = patch(p,t,n,margin,weight)
    openings = len(ordered_loops(faces))
    pieces = connected_components(adjacency(q,faces),directed=False,return_labels=False)
    if pieces!=1 or openings!=(4 if name=='Bra' else 3):
        raise RuntimeError((name, 'Unexpected pattern pieces or openings',pieces,openings))
    x,y,z = q.T
    edge,band = pattern(x,y,z)
    if name=='Bra':
        support = 3.51*g(x/33.,(z-1232.)/48.)*gate(y-POSTURE(z)[0],30.,90.)
        gap = .97 + support
        thick = 2.23+.79*g((band-11.)/9.33)
        stripe = np.minimum(band-21.,edge-6.15)
    else:
        # Gradually roll down the thickness at the saddle between the legs.
        thin = 1.-.88*g(x/16.4,(z-835.)/25.)
        gap = (.84+1.21*g(x/39.,(z-884.)/55.))*thin
        thick = (1.94+.67*g((band-13.6)/9.15))*thin
        stripe = np.minimum(band-25.,edge-7.7)
    thick += .52*g(edge/4.21)
    outer = q+(gap+thick)[:,None]*direction
    inner = q+gap[:,None]*direction
    count = len(q)
    u,v = rim_edges(faces).T
    walls = np.vstack((np.stack((v,u,count+u),axis=1),
                       np.stack((v,count+u,count+v),axis=1)))
    coords = np.vstack((outer,inner))
    tris = np.vstack((faces,count+faces[:,::-1],walls))
    m = np.where(stripe[faces].mean(axis=1)<0,9,8)
    indices = np.r_[m,m,np.full(len(walls),9)]
    print(name,len(coords),len(tris),'pattern openings',openings)
    return coords,tris,indices,pose_A(coords,np.r_[W,W])


def underwear(p,t):
    n = normals(p,t)
    w = diffuse_A(p,t)
    return pose_A(p,w),{key:dress(p,t,n,key,w) for key in ('Bra','Briefs')}
