"""異なる密度の局所曲面を一回の等値面抽出で接続する。単位は mm。"""
from time import monotonic

import numpy as np
from scipy.sparse import csr_matrix

# 3軸の格子位置を整数ひとつに収めて並べ替える。1セルにつき1頂点。
STRIDE = np.array([1 << 32, 1 << 16, 1], np.int64)
HALF = 4096
ORIGIN = np.array([0., .1271, .1577])
CORNERS = np.indices((2, 2, 2)).reshape(3, -1).T.astype(np.int64)
CODES = CORNERS @ STRIDE
SAMPLE = (CORNERS[:, None, :] + CORNERS[None, :, :]) / 2
INTERP = np.prod(np.where(CORNERS[None, None] == 1, SAMPLE[:, :, None], 1. - SAMPLE[:, :, None]), axis=3)
EDGE0 = np.array([0, 1, 2, 3, 0, 1, 4, 5, 0, 2, 4, 6])
EDGE1 = EDGE0 + np.repeat([4, 2, 1], 4)
MASK0 = (np.arange(256)[:, None] & (1 << EDGE0)) > 0
MASK1 = (np.arange(256)[:, None] & (1 << EDGE1)) > 0
CROSSINGS, EDGE = np.nonzero(MASK0 != MASK1)
CINDEX = [EDGE[CROSSINGS == i] for i in range(256)]


def unpack(k):
    return np.stack([(k >> 32), (k >> 16) & 65535, k & 65535], axis=-1)


def lookup(ordered, query):
    if not ordered.size:
        return np.full(query.shape, -1, int)
    i = np.searchsorted(ordered, query)
    return np.where(ordered[i.clip(max=ordered.size - 1)] == query, i, -1)


def relax(V, Q, T, weights, n=4):
    """全域で等値面の格子跡を弱く緩和し、細かな凹凸を残す。"""
    i = np.concatenate((Q.ravel(), T.ravel()))
    j = np.concatenate((np.roll(Q, 1, axis=1).ravel(), np.roll(T, 1, axis=1).ravel()))
    A = csr_matrix((np.ones(len(i)), (i, j)), shape=(len(V), len(V)))
    A = A + A.T
    deg = np.asarray(A.sum(axis=1)).ravel()
    assert np.all(deg > 0)
    for it in range(n):
        V += (A @ V / deg[:, None] - V) * weights[min(it, len(weights) - 1)]
    return V


def topology(V, Q, T, name):
    edges = np.concatenate((np.stack((Q.ravel(), np.roll(Q, 1, 1).ravel()), axis=-1),
                            np.stack((T.ravel(), np.roll(T, 1, 1).ravel()), axis=-1)))
    a, b = edges[:, 0], edges[:, 1]
    keys = np.minimum(a, b) * len(V) + np.maximum(a, b)
    u, ix, count = np.unique(keys, return_index=True, return_counts=True)
    bad = count != 2
    if np.any(bad):
        print('Edges', name, bad.sum(), 'bad', V[a[ix[bad][:12]]], flush=True)
    odd = np.sort(a * len(V) + b)
    rev = np.sort(b * len(V) + a)
    euler = len(V) - len(u) + len(Q) + len(T)
    print(name, 'vertices', len(V), 'quads', len(Q), 'tris', len(T), 'Euler', euler,
          'oriented', np.array_equal(odd, rev), flush=True)
    return euler, int(np.sum(bad)), bool(np.array_equal(odd, rev))


def sample_points(K, step, field, prev):
    # 密度が切り替わる境界上だけ、粗い側の面の補間値に一致させる。
    U, idx, inv, cnt = np.unique((K[:, None] + CODES).ravel(), return_index=True,
                                  return_inverse=True, return_counts=True)
    coords = unpack(U)
    val = np.empty(len(U))
    use = np.ones(len(U), bool)
    if prev is not None:
        bd = cnt != 8
        take = idx[bd]
        j1, j2 = (take >> 3) & 7, take & 7
        val[bd] = np.einsum('ij,ij->i', prev[take >> 6], INTERP[j1, j2])
        use[bd] = False
    selected = np.flatnonzero(use)
    for q in range(0, len(selected), 160000):
        sub = selected[q:q + 160000]
        p = (coords[sub] - HALF) * step + ORIGIN
        val[sub] = field(*p.T)
    assert np.isfinite(val).all()
    return val[inv].reshape(-1, 8)


def resolve_saddles(K, D):
    # 格子の対角にだけ体表があると同じ辺を4面が共有する。
    # 最もゼロに近い標本を零点の反対側へ小さく動かし、隣接セルにも伝える。
    for it in range(8):
        sg = D < 0.
        i = np.flatnonzero(sg.any(axis=1) & ~sg.all(axis=1))
        faces = ((0,1,3,2),(0,1,5,4),(0,2,6,4),(4,5,7,6),(2,3,7,6),(1,3,7,5))
        changed = []
        for face in faces:
            a, b, c, d = sg[i][:, face].T
            hit = i[(a != b) & (a == c) & (b == d)]
            if len(hit):
                idx = np.argmin(np.abs(D[hit][:, face]), axis=1)
                changed.extend(K[hit] + CODES[np.array(face)[idx]])
        if not changed:
            return D
        changed = np.unique(changed)
        for j, code in enumerate(CODES):
            mask = np.isin(K, changed-code)
            D[mask, j] = -np.copysign(np.maximum(.005, np.abs(D[mask,j])), D[mask,j])
    return D


def build(field, density, box, scale=1., step0=11.2, limit=7, name='Body'):
    t0 = monotonic()
    # 入力 box は対象の外側までとる。
    step = step0 * scale
    grid = np.indices([int(np.ceil(b / step) - np.floor(a / step)) for a, b in box]).reshape(3, -1).T
    K = (grid + HALF + np.floor(np.array(box)[:, 0] / step).astype('i8')) @ STRIDE
    del grid
    prev = None
    levels = []
    vertices = []
    base = 0
    for level in range(limit):
        D = resolve_saddles(K, sample_points(K, step, field, prev))
        lo, hi = D.min(axis=1), D.max(axis=1)
        mixed = (lo < 0.) & (hi >= 0.)
        near = (lo < 1.24 * step) & (hi > -1.24 * step)
        center = ((unpack(K) - HALF) + .5) * step + ORIGIN
        refine = np.full(len(K), False)
        if level + 1 < limit:
            refine[near] = (density(*center[near].T) * scale + .001 < step)
        active = mixed & ~refine
        here = K[active]
        d = D[active]
        order = np.argsort(here)
        here = here[order]
        d = d[order]
        signs = d < 0
        c, e = np.nonzero(signs[:, EDGE0] != signs[:, EDGE1])
        a, b = EDGE0[e], EDGE1[e]
        delta = d[c, a] / (d[c, a] - d[c, b])
        hit = CORNERS[a] + delta[:, None] * (CORNERS[b] - CORNERS[a])
        N = len(here)
        pos = np.stack([np.bincount(c, hit[:, j], minlength=N) for j in range(3)], axis=1)
        if N:
            pos /= np.bincount(c, minlength=N)[:, None]
        vertices.append((unpack(here) - HALF + pos) * step + ORIGIN)
        levels.append((here, signs, base))
        base += N
        print(name, f'{step:.3f} mm, vox={len(K)} active={len(here)}',
              f'{monotonic() - t0:.1f} s', flush=True)
        if not refine.any():
            break
        prev = D[refine]
        K = (((unpack(K[refine]) * 2 - HALF) @ STRIDE)[:, None] + CODES).ravel()
        step /= 2
    V = np.concatenate(vertices)
    quads, tris = [], []
    for lvl, (here, signs, base) in enumerate(levels):
        if not len(here):
            continue
        # 格子の交差辺の周りに頂点を一周。密度境界は四角形の一辺が三角形に縮む。
        for ax in range(3):
            a, b = EDGE0[4*ax:4*ax+4], EDGE1[4*ax:4*ax+4]
            c, e = np.nonzero(signs[:, a] != signs[:, b])
            edge, index = np.unique(here[c] + CODES[a[e]], return_index=True)
            outward = signs[c[index], a[e[index]]]
            i, j = STRIDE[(ax + 1) % 3], STRIDE[(ax + 2) % 3]
            keys = edge[:, None] + np.array([-i - j, -j, 0, -i])
            candidates = np.full_like(keys, -1)
            for ll in range(lvl, -1, -1):
                want = candidates < 0
                if not want.any():
                    break
                k = keys[want]
                if ll < lvl:
                    k = (((unpack(k) - HALF) // (1 << (lvl - ll))) + HALF) @ STRIDE
                inds, _, start = levels[ll]
                res = lookup(inds, k)
                candidates[want] = np.where(res >= 0, start + res, -1)
            candidates[~outward] = candidates[~outward, ::-1]
            face = candidates[np.all(candidates >= 0, axis=1)]
            valid = face != np.roll(face, 1, 1)
            n = valid.sum(axis=1)
            quads.append(face[n == 4])
            tri = n == 3
            tris.append(face[tri][valid[tri]].reshape(-1, 3))
    Q, T = np.concatenate(quads), np.concatenate(tris)
    return V, Q, T
