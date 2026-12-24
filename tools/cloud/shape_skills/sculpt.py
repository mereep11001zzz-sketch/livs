"""S1. Compact radial brush, hard pins, signed volume and reversible edits."""
from functools import lru_cache
import json

import numpy as np
from scipy.optimize import brentq
from scipy.sparse import coo_matrix, eye

from geometry import (LIMIT, Shape, canon, number, require, save_arrays, topology,
                      volume, weight, xy_local)
from generate import lock_mask


@lru_cache(maxsize=3)
def laplace(level):
    """Inverse-chord, row-normalized one-ring graph Laplacian."""
    p, f, _ = topology(level)
    i, j = f.ravel(), np.roll(f, 1, axis=1).ravel()
    w = 1./np.linalg.norm(p[i]-p[j], axis=1)
    return eye(len(p), format='csr') - coo_matrix(
        (w/np.bincount(i, weights=w)[i], (i,j)), shape=(len(p),len(p))).tocsr()


def footprint(item, op):
    require(isinstance(op,dict) and isinstance(op.get('region'),str),'region required')
    region = item.region(op['region'])
    locks = op.get('locked',[])
    fixed = lock_mask(item,locks)
    require(op['region'] not in locks, 'locked support')
    xy,t = xy_local(item.rays,region)
    def spot(loc, radius):
        require(isinstance(loc,list) and len(loc)==2 and all(number(v) for v in loc)
                and np.linalg.norm(loc)<1., 'invalid local center')
        require(number(radius) and .025 <= radius <= 1.5, 'invalid relative radius')
        return np.linalg.norm(xy-loc, axis=1)/radius
    w = weight(spot(op.get('center',[0,0]), op.get('radius',.6)))
    # Keep both an exact boundary collar and an eased transition just inside it.
    end = 1.-LIMIT['collar']
    w *= weight(np.maximum(t-end+.12,0.)/.12)
    w[(t >= end) | fixed] = 0.
    pins = op.get('anchors',[])
    require(isinstance(pins,list) and len(pins) <= 24, 'invalid anchors')
    for a in pins:
        require(isinstance(a,list) and len(a)==3,'anchor needs u,v,radius')
        d = spot(a[:2],a[2])
        w *= 1.-weight(np.maximum(d-1.,0.))
    require(np.count_nonzero(w) >= 6, 'insufficient editable samples')
    return w


def check_delta(item, r, allowed, require_change=True):
    diff = r-item.r
    require(not np.any(diff[~allowed]), 'movement outside selection or at pin')
    require(not require_change or np.any(diff), 'no effective motion')
    require(np.max(np.abs(diff)) <= LIMIT['max_move_mm'], 'excessive displacement')
    return Shape(item.spec, item.level, r)


def adjust_volume(item, r, w, target):
    """Exact signed polyhedral volume, bounded monotone scalar solve."""
    goal = item.volume()+target
    def error(k):
        return volume((r+k*w)[:,None]*item.rays, item.faces) - goal
    active = w>0
    low = np.maximum(LIMIT['min_radius_mm'], item.r-LIMIT['max_move_mm'])
    high = np.minimum(LIMIT['max_radius_mm'], item.r+LIMIT['max_move_mm'])
    a = np.max((low[active]-r[active])/w[active])
    b = np.min((high[active]-r[active])/w[active])
    require(a < b and error(a) <= 0 <= error(b), 'requested volume infeasible')
    scale = brentq(error, a, b, xtol=1.e-12)
    require(abs(error(scale)) <= LIMIT['volume_tol_mm3'], 'volume convergence')
    return r+scale*w


def edit(item, op):
    w = footprint(item, op)
    action = op.get('op')
    cols = {'op','region','center','radius','locked','anchors'}
    require(action in ('pull','push','volume','smooth'), 'unknown operation')
    keys = {'smooth':{'strength','passes'},'pull':{'mm'},'push':{'mm'},'volume':{'mm3'}}
    require(set(op)-cols == keys[action], 'unexpected operation arguments')
    r = item.r.copy()
    if action in ('push','pull'):
        require(number(op['mm']) and 0 < op['mm'] <= LIMIT['max_move_mm'], 'invalid stroke')
        r += w*op['mm']*(1 if action=='pull' else -1)
    elif action=='volume':
        require(number(op['mm3']) and op['mm3']!=0, 'signed volume required')
        r = adjust_volume(item, r, w, op['mm3'])
    else:
        require(type(op['passes']) is int and 1 <= op['passes'] <= 40
                and number(op['strength']) and 0 < op['strength'] <= .8, 'invalid smoothing')
        L = laplace(item.level)
        for _ in range(op['passes']):
            r -= op['strength']*w*(L@r)
        r = adjust_volume(item, r, w, 0.)
    return check_delta(item,r,w>0)


def transfer(source, target, op):
    """Transfer a semantic operation, never a list of vertex positions."""
    require(source.meta['topology']==target.meta['topology'], 'no topology correspondence')
    a,b = source.region(op['region']), target.region(op['region'])
    require(a['axis']==b['axis'] and a['span']==b['span'], 'incompatible local frames')
    require(np.max(abs(np.array(source.spec['axes'])/target.spec['axes']-1)) <= .25,
            'transfer beyond supported dimensions')
    return edit(target, op)


def save_layer(path, before, after, recipe, allowed):
    require(before.level==after.level, 'topology changed')
    ids = np.flatnonzero(before.r != after.r)
    require(len(ids) and allowed[ids].all(), 'empty layer or selection leak')
    save_arrays(path, source=before.sha, destination=after.sha,
                spec=canon(after.spec), operation=canon(recipe), ids=ids,
                selection=np.packbits(allowed), delta_mm=after.r[ids]-before.r[ids])


def replay(item, path):
    with np.load(path, allow_pickle=False) as f:
        require(str(f['source'])==item.sha,'not the bound original')
        ids = f['ids']
        require(ids.ndim==1 and ids.dtype.kind in 'iu' and len(ids)>0
                and np.min(ids)>=0 and np.max(ids)<len(item.r)
                and np.array_equal(ids,np.unique(ids)), 'invalid correspondence')
        mask = np.unpackbits(f['selection'],count=len(item.r)).astype(bool)
        op = json.loads(str(f['operation']))
        require(mask[ids].all() and not lock_mask(item,op.get('locked',[]))[ids].any(),
                'layer crosses lock')
        if 'region' in op:
            require(np.all(footprint(item,op)[ids]>0), 'layer violates brush footprint')
        r = item.r.copy()
        r[ids] += f['delta_mm']
        result = Shape(json.loads(str(f['spec'])), item.level, r)
        require(result.sha==str(f['destination']), 'mismatched result')
        return result
