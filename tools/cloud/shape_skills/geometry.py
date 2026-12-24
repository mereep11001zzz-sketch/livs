"""Deterministic, editable star-shaped shells. Coordinates and distances are in mm."""
from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import json
import os
import re
import tempfile

import numpy as np

HERE = Path(__file__).resolve().parent
LIMIT = json.loads((HERE / 'criteria.json').read_text())
CAM = json.loads((HERE / 'cameras.json').read_text())
FORMAT = 'livs.radial/1'


class Refused(ValueError):
    """An input or edit does not satisfy the declared contract."""


def require(test, why):
    if not test:
        raise Refused(why)


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), allow_nan=False)


def digest(*chunks):
    return sha256(b''.join(chunks)).hexdigest()


def atomic(path, writer):
    """Publish a complete file once. Never truncate a source or an earlier result."""
    path = Path(path)
    path.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.writing-') as tmp:
        writer(tmp)
        tmp.flush()
        os.link(tmp.name, path)


def save_json(path, record):
    body = json.dumps(record, indent=2, ensure_ascii=False, allow_nan=False) + '\n'
    atomic(path, lambda stream: stream.write(body.encode()))


def save_arrays(path, **arrays):
    atomic(path, lambda f: np.savez_compressed(f, **arrays))


def unit(v):
    v = np.asarray(v, np.float64)
    d = np.linalg.norm(v, axis=-1, keepdims=True)
    require(np.isfinite(d).all() and np.all(d > 1e-10), 'invalid direction')
    return v / d


def frame(axis):
    """Right-handed local x/y/z axes. Local z follows the region pole."""
    z = unit(axis)
    up = (0., 0., 1.) if abs(z[2]) < .95 else (0., 1., 0.)
    x = unit(np.cross(up, z))
    return np.array([x, np.cross(z, x), z])


def camera_frame(direction):
    front = unit(direction)
    if abs(front[2]) == 1.0:
        up = np.array(CAM['vertical_up'])
        return np.array([np.cross(up, front), up, front])
    return frame(front)


def xy_local(rays, support):
    """Log map, in units of the spherical cap radius. The boundary has length 1."""
    v = rays @ frame(support['axis']).T
    angle = np.arccos(v[..., 2].clip(-1, 1))
    xy = v[..., :2] / np.maximum(np.linalg.norm(v[..., :2], axis=-1, keepdims=True), 1e-14)
    t = angle / np.deg2rad(support['span'])
    return xy * t[..., None], t


def weight(t):
    return np.maximum(0., 1. - t*t)**3


def number(x):
    return type(x) in (float, int) and np.isfinite(float(x))


def check_spec(s):
    require(isinstance(s, dict) and set(s) == {'id','version','seed','axes','supports'},
            'unexpected or missing specification fields')
    require(type(s['version']) is int and s['version'] == 1, 'recipe version')
    require(type(s['seed']) is int and 0 <= s['seed'] < 2**31, 'seed out of range')
    def identifier(x):
        return isinstance(x, str) and re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,31}', x)
    def triple(seq):
        return isinstance(seq, list) and len(seq) == 3 and all(number(q) for q in seq)
    require(identifier(s['id']), 'invalid id')
    require(triple(s['axes']) and all(20 <= a <= 62 for a in s['axes']), 'body axes in mm')
    require(isinstance(s['supports'], list) and 1 <= len(s['supports']) <= 12, 'support count')
    seen = {}
    for r in s['supports']:
        require(isinstance(r, dict) and set(r) == {'id','axis','span','height','shoulder'},
                'support contract')
        key = r['id']
        require(identifier(key) and key not in seen, 'duplicate or invalid region')
        require(triple(r['axis']), 'support axis')
        d = unit(r['axis'])
        require(number(r['span']) and LIMIT['min_span_deg'] <= r['span'] <= LIMIT['max_span_deg'],
                'angular support out of range')
        require(number(r['height']) and -15 <= r['height'] <= 18, 'relief out of range')
        require(number(r['shoulder']) and 0 <= r['shoulder'] <= 1, 'shoulder out of range')
        for p in seen.values():
            sep = np.rad2deg(np.arccos((unit(p['axis']) @ d).clip(-1, 1)))
            require(sep >= p['span'] + r['span'] + LIMIT['min_separation_deg'] - 1e-9,
                    'overlapping supports')
        seen[key] = r
    return seen


@lru_cache(maxsize=3)
def topology(level):
    """Oriented icosphere. Unique angular sample per vertex, shared seam vertices."""
    require(type(level) is int and 3 <= level <= 5, 'unsupported topology')
    phi = (1 + np.sqrt(5.)) / 2
    p = np.array([np.roll([0., a, b*phi], k)
                  for k in range(3) for a in (-1,1) for b in (-1,1)])
    f = np.array(list(combinations(range(len(p)), 3)))
    edges = p[f] - p[np.roll(f, 1, axis=1)]
    f = f[(np.linalg.norm(edges, axis=2) < 2.01).all(1)]
    flip = np.linalg.det(p[f]) < 0.
    f[flip] = f[flip, ::-1]
    p = unit(p)
    for _ in range(level):
        e = np.sort(f[:, [[0,1],[1,2],[2,0]]], axis=-1).reshape(-1,2)
        pairs, inverse = np.unique(e, return_inverse=True, axis=0)
        a,b,c = f.T
        u,v,w = (len(p)+inverse.reshape(-1,3)).T
        f = np.vstack([np.stack(t, axis=1) for t in ((a,u,w),(b,v,u),(c,w,v),(u,v,w))])
        p = np.vstack([p, unit(p[pairs].sum(1))])
    p, f = np.ascontiguousarray(p, '<f8'), np.ascontiguousarray(f, '<i4')
    require(len(f)==20*4**level and len(p)==10*4**level+2, 'topology size')
    p.setflags(write=False)
    f.setflags(write=False)
    return p, f, digest(p.tobytes(), f.tobytes())


def normals(vertices, faces):
    a,b,c = vertices[faces].transpose(1,0,2)
    return np.cross(b-a, c-a)


def volume(vertices, faces):
    return float(np.einsum('ij,ij->', vertices[faces[:,0]], normals(vertices, faces))/6.)


@dataclass(frozen=True)
class Shape:
    spec: dict
    level: int
    r: np.ndarray

    def __post_init__(self):
        object.__setattr__(self, 'spec', json.loads(canon(self.spec)))
        check_spec(self.spec)
        p, _, _ = topology(self.level)
        r = np.array(self.r, dtype='<f8', copy=True)
        require(r.shape == (len(p),) and np.isfinite(r).all(), 'invalid radial samples')
        require(r.min() >= LIMIT['min_radius_mm'] and r.max() <= LIMIT['max_radius_mm'],
                'inner support or maximum extent violated')
        r.setflags(write=False)
        object.__setattr__(self, 'r', r)
        require(self.min_cos() >= LIMIT['min_face_cos'], 'excessive slope or reversed face')

    @property
    def rays(self):
        return topology(self.level)[0]

    @property
    def faces(self):
        return topology(self.level)[1]

    @property
    def vertices(self):
        return self.r[:,None]*self.rays

    @property
    def meta(self):
        return dict(format=FORMAT, level=self.level, topology=topology(self.level)[2], spec=self.spec)

    @property
    def sha(self):
        return digest(canon(self.meta).encode(), self.r.tobytes())

    def region(self, key):
        regions = check_spec(self.spec)
        require(key in regions, 'unknown region')
        return regions[key]

    def min_cos(self):
        n = unit(normals(self.vertices, self.faces))
        return float(np.einsum('ij,ij->i', n, self.rays[self.faces[:,0]]).min())

    def volume(self):
        return volume(self.vertices, self.faces)

    def save(self, path):
        save_arrays(path, meta=canon(self.meta), radius=self.r, sha=self.sha)

    @classmethod
    def load(cls, path):
        with np.load(path, allow_pickle=False) as f:
            meta = json.loads(str(f['meta']))
            item = cls(meta['spec'], meta['level'], f['radius'])
            require(item.meta == meta and str(f['sha']) == item.sha, 'original hash or topology mismatch')
            return item


def geometry_stats(item):
    f, p = item.faces, item.vertices
    n = unit(normals(p, f))
    edges = f[:,[[0,1],[1,2],[2,0]]].reshape(-1,2)
    keys = np.sort(edges, axis=1).astype('i8') @ [len(p), 1]
    i,j = keys.argsort().reshape(-1,2).T
    require(np.array_equal(edges[i], edges[j,::-1]) and len(np.unique(keys)) == len(i),
            'edge incidence or winding')
    angles = np.rad2deg(np.arccos(np.einsum('ij,ij->i', n[i//3], n[j//3]).clip(-1,1)))
    return dict(vertices=len(p), faces=len(f), euler=len(p)-len(i)+len(f),
                volume_mm3=item.volume(), bounds_mm=[p.min(0).tolist(),p.max(0).tolist()],
                min_face_cos=item.min_cos(), max_dihedral_deg=float(angles.max()))
