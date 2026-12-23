"""Assemble local sampling regions by matched anatomical loops, then fair."""
import numpy as np
from scipy.spatial.distance import cdist
from field import join, adjacency, clean, fair, connected_components, volume


def rim_edges(t):
    a,b,c = t.T
    edges = np.vstack((np.r_[a,b,c],np.r_[b,c,a])).T.astype(np.int64)
    key = edges.min(axis=1)*(int(t.max())+1)+edges.max(axis=1)
    _,idx,n = np.unique(key,return_index=True,return_counts=True)
    if n.max()>2:
        raise ValueError('Oversubscribed edge')
    return edges[idx[n==1]]


def ordered_loops(t):
    ends = rim_edges(t)
    successor = dict(ends)
    loops = []
    while successor:
        path = [next(iter(successor))]
        while True:
            point = successor.pop(path[-1])
            if point == path[0]:
                break
            path.append(point)
        loops.append(np.asarray(path))
    return loops


def stitch(p,t):
    loops = ordered_loops(t)
    patches = [t]
    while loops:
        lower = loops.pop()
        centre = p[lower].mean(axis=0)
        scores = [np.linalg.norm(centre-p[loop].mean(axis=0)) for loop in loops]
        if not scores or min(scores)>10:
            raise ValueError(('Unmatched edge', centre, scores))
        upper = loops.pop(int(np.argmin(scores)))[::-1]
        costs = cdist(p[lower],p[upper])
        a,b = np.unravel_index(costs.argmin(),costs.shape)
        lower = np.roll(lower,-a)
        upper = np.roll(upper,-b)
        lower = np.r_[lower,lower[0]]
        upper = np.r_[upper,upper[0]]
        i,j,strip = 0,0,[]
        while i+1<len(lower) or j+1<len(upper):
            if j+1 == len(upper) or (i+1<len(lower) and
                 np.linalg.norm(p[lower[i+1]]-p[upper[j]]) <=
                 np.linalg.norm(p[lower[i]]-p[upper[j+1]])):
                strip.append([lower[i+1],lower[i],upper[j]])
                i+=1
            else:
                strip.append([lower[i],upper[j],upper[j+1]])
                j+=1
        patches.append(np.asarray(strip))
    return p,np.vstack(patches)


def validate(p,t):
    A = adjacency(p,t)
    groups = connected_components(A,directed=False,return_labels=False)
    euler = len(p)-A.nnz//2+len(t)
    print('Vertices',len(p),'triangles',len(t),'components',groups,
          'Euler',euler,'litres',round(volume(p,t)/1e6,4))
    if groups!=1 or euler!=2 or A.nnz!=3*len(t):
        raise ValueError('A single closed genus-0 surface is required')


def build_body(sections):
    p,t=stitch(*join(sections))
    validate(p,t)
    p=fair(p,t)
    crown = p[:,2].max()
    p[:,2] += (1700.-crown)*np.clip((p[:,2]-1688)/11,0,1)
    base = .92
    z=p[:,2]
    p[:,2] = np.where(z>=base,z,np.maximum(z+base,0.)**2/(4*base))
    return p,t
