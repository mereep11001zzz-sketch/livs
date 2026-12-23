"""DV01 F01. Millimetres. Local surface construction and stitching."""
from functools import lru_cache
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from skimage.measure import marching_cubes


def sq(x):
    return x*x


def g(x, y=0):
    return np.exp(-x*x-y*y)


def s(t):
    t = np.clip(t, 0, 1)
    return t*t*(3-2*t)


def gate(t, lo, hi):
    return s((t-lo)/(hi-lo))


def union(a, b, k):
    return np.minimum(a, b)-0.25/k*sq(np.maximum(0, k-np.abs(a-b)))


def cut(a, b, k):
    return -union(-a, -b, k)


def curve(rows, smooth=True):
    table = np.asarray(sorted(rows), float)
    f = CubicSpline if smooth else PchipInterpolator
    span = f(table[:, 0], table[:, 1:], axis=0)

    def evaluate(z):
        zz = np.clip(z, table[0, 0], table[-1, 0])
        return np.moveaxis(span(zz), -1, 0)
    return evaluate


def grid(lo, *intervals):
    xx = [lo]
    for hi, stride in zip(intervals[::2], intervals[1::2]):
        xx.extend(np.linspace(xx[-1], hi, int(np.ceil((hi-xx[-1])/stride))+1)[1:])
    return np.asarray(xx)


def loft(x, y, rx, ry, power=2., scale=None):
    r = (np.abs(x/rx)**power+np.abs(y/ry)**power)**(1/power)
    return (r-1)*(np.minimum(rx, ry) if scale is None else scale)


def shell(x, y, z, field):
    # MC in index space, then exact affine interpolation in each physical cell.
    vol = np.empty((len(x), len(y), len(z)), np.float32)
    dz = max(1, min(48, (500_000//len(x))//len(y)))
    xx, yy = x[:, None, None], y[None, :, None]
    for k in range(0, len(z), dz):
        v = field(xx, yy, z[None, None, k:k+dz])
        vol[:, :, k:k+dz] = v
    if not np.isfinite(vol).all():
        raise ValueError('Nonfinite field')
    # Avoid sign ties exactly on corners.
    vol[np.abs(vol)<2e-5] = 2e-5
    p, t, _, _ = marching_cubes(vol, level=0, allow_degenerate=False,
                                gradient_direction='ascent')
    p = np.stack([np.interp(p[:, i], np.arange(len(q)), q)
                  for i, q in enumerate((x, y, z))], axis=1)
    if volume(p-p.mean(axis=0), t)<0:
        t = t[:, ::-1]
    return p, t.copy()


def volume(p, t):
    a, b, c = p[t].transpose(1, 0, 2)
    return (np.cross(a, b)*c).sum()/6


def adjacency(p, t):
    a, b, c = t.T
    r, k = np.r_[a, b, c], np.r_[b, c, a]
    A = csr_matrix((np.ones(len(r)), (r, k)), (len(p), len(p)))
    return A.maximum(A.T)


def clean(p, t, minimum=10):
    n, ids = connected_components(adjacency(p, t), directed=False)
    counts = np.bincount(ids)
    if np.any(counts<minimum):
        print('Removing numerical fragments', counts[counts<minimum])
        keep = counts[ids]>=minimum
        t = np.cumsum(keep)[t[keep[t[:, 0]]]]-1
        p = p[keep]
        n = int(np.count_nonzero(counts>=minimum))
    if n!=1:
        print('Components', counts)
    return p, t


def fair(p, t, passes=5):
    A = adjacency(p, t)
    w = 1./np.maximum(1, A.sum(axis=1).A)
    p = p.copy()
    for _ in range(passes):
        p += .57*(A@p*w-p)
        p -= .574*(A@p*w-p)
    p += .48*(A@p*w-p)
    return p


def unit(v):
    return v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-10)


def normals(p, t):
    a, b, c = p[t].transpose(1, 0, 2)
    n = np.cross(b-a, c-a)
    return unit(np.stack([sum(np.bincount(j, weights=col, minlength=len(p))
                              for j in t.T) for col in n.T], axis=1))


def join(parts):
    points, tris, offset = [], [], 0
    for p, t in parts:
        points.append(p)
        tris.append(t+offset)
        offset += len(p)
    return np.vstack(points), np.vstack(tris)
