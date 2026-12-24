"""F01 | Closed offset shells cut along bra and brief pattern boundaries."""
import numpy as np
from field import gate, g, unit, normals, adjacency, connected_components
from seams import ordered_loops
from figure import pose_A,diffuse_A,POSTURE


def bra_pattern(x,y,z):
    y = y-POSTURE(z)[0]
    a = np.abs(x)
    back = gate(y,40,-49)
    low = z - 1161.4 - 4.57*g(a/79.) - 2.97*back
    # Front and back necklines meet two straps over the clavicles.
    low_neck = 1291.4 + 6.4*back
    h = (z-low_neck)
    inner = 85.74-6.91*back
    inner -= 18.*gate(z,1368.,1294.)*back
    r = a/inner
    neckline = (75.6*r**2.74+74.1*r**8.62-h)/np.sqrt(1+sq_edge(r))
    # Carry the side panel higher across the ribs. A single U-shaped
    # armhole turns from front to back with a horizontal tangent below.
    sweep = np.hypot(y+1.46,23.8)-23.8
    armhole = 127.87-20.41*gate(z,1178.+.15*sweep,1308.+.42*sweep)
    armhole -= 3.89*gate(z,1273.,1374.)
    armhole -= 6.83*back*gate(z,1213.,1331.)
    side = np.minimum(armhole,125.94)-a
    return np.minimum(np.minimum(low,neckline),np.minimum(side,1422.-z)), low


def sq_edge(r):
    return (2.41*r**1.74+7.18*r**7.62)**2


def brief_pattern(x,y,z):
    a = np.abs(x)
    y = y-POSTURE(z)[0]
    top = 1009.7+7.84*gate(y,42,-97)+6.1*gate(a,42,163)-6.98*g(a/77.18)-z
    # Rounded sports leg openings. Preserve a broad fully covered saddle,
    # follow the hamstring root behind, and lift the side toward the hip.
    front = 822.9+97.4*gate(a,5.,165.)
    rear = 809.8+20.7*gate(a,10.,99.)+82.16*gate(a,82.,176.)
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


def dress(p,t,n,name,weight,transport=None):
    pattern = bra_pattern if name=='Bra' else brief_pattern
    margin,_ = pattern(*p.T)
    q,faces,direction,W = patch(p,t,n,margin,weight)
    loops = ordered_loops(faces)
    openings = len(loops)
    pieces = connected_components(adjacency(q,faces),directed=False,return_labels=False)
    if pieces!=1 or openings!=(4 if name=='Bra' else 3):
        raise RuntimeError((name, 'Unexpected pattern pieces or openings',pieces,openings))
    x,y,z = q.T
    edge,band = pattern(x,y,z)
    if name=='Bra':
        support = 3.51*g(x/33.,(z-1232.)/48.)*gate(y-POSTURE(z)[0],30.,90.)
        gap = .97 + support
        thick = 2.23+.79*g((band-11.)/9.33)
        # Soften the folded edge below the resting upper arm. The same
        # section remains continuous when the shoulder opens.
        thick -= .58*g((y-POSTURE(z)[0]+9.)/31.,(z-1206.)/18.)*gate(np.abs(x),98.,118.)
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
    # The underband and straps have a narrow rounded binding. Work in
    # arc length along the actual pattern, independent of sampling density.
    coords = [outer,inner]
    weights = [W,W]
    walls = []
    def bridge(a,b):
        u,v = a,np.roll(a,-1)
        r,s = b,np.roll(b,-1)
        walls.extend((np.stack((v,u,r),axis=1),np.stack((v,r,s),axis=1)))
    pos = 2*count
    for loop in loops:
        prev = loop
        if name=='Bra':
            mids = (outer[loop]+inner[loop])*.5
            mids = np.vstack((mids,mids[0]))
            along = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(mids,axis=0),axis=1))]
            def sample(delta):
                val = (along[:-1]+delta)%along[-1]
                return np.column_stack([np.interp(val,along,col) for col in mids.T])
            normal = direction[loop]
            outward = unit(np.cross(sample(5.12)-sample(-5.12),normal))
            r = .83
            for dx,depth in ((.68,.24),(1.,.91),(1.,-.91),(.68,-.24)):
                base = outer[loop] if depth>0 else inner[loop]
                coords.append(base+r*(dx*outward-depth*normal))
                weights.append(W[loop])
                curr = pos+np.arange(len(loop))
                bridge(prev,curr)
                pos += len(loop)
                prev = curr
        bridge(prev,loop+count)
    coords = np.vstack(coords)
    walls = np.vstack(walls)
    tris = np.vstack((faces,count+faces[:,::-1],walls))
    m = np.where(stripe[faces].mean(axis=1)<0,9,8)
    indices = np.r_[m,m,np.full(len(walls),9)]
    print(name,len(coords),len(tris),'pattern openings',openings)
    tone = .198+(.24-.198)*gate(stripe,-1.91,1.86)
    tones = np.r_[tone,tone,np.full(len(coords)-2*count,.198)]
    angles=np.concatenate(weights)
    if transport is not None:
        transport[name]=angles
        # R08 stores paired cloth samples. No change to the generated
        # R07 coordinates, pose weights, loop order, material or coverage.
        seam_ids=[np.arange(count),np.arange(count)]
        if name=='Bra':
            for loop in loops:
                seam_ids.extend([loop]*4)
        idx=np.concatenate(seam_ids)
        n=direction[idx]
        axial=((coords-inner[idx])*n).sum(axis=1)
        fraction=np.clip(axial/thick[idx],0.,1.)
        transport[name+'_binding']=(q[idx],n,fraction,edge[idx],band[idx])
    return coords,tris,indices,pose_A(coords,angles),tones.astype(np.float32)


def underwear(p,t,transport=None):
    n = normals(p,t)
    w = diffuse_A(p,t)
    if transport is not None:
        transport['Body']=w
    return pose_A(p,w),{key:dress(p,t,n,key,w,transport) for key in ('Bra','Briefs')}
