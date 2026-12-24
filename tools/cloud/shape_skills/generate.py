"""S2. Parametric supports with a linked shoulder, local controls and locks."""
from copy import deepcopy

import numpy as np

from geometry import (LIMIT, Shape, check_spec, digest, frame, number, require,
                      topology, unit, weight, xy_local)


def support_field(rays, part, seed):
    """Height and footprint are independent. Shoulder lift follows the core.
    The small intrinsic directional offset belongs to this ID, not list order.
    """
    xy, t = xy_local(rays, part)
    phase = int(digest(f"{seed}/{part['id']}".encode())[:8],16) * np.pi / 2**31
    grain = xy @ [np.cos(phase), np.sin(phase)]
    x = t/(1.-LIMIT['collar'])
    core = weight(x)
    slope = 2.66*part['shoulder']*x*x
    return core * (1. + slope + .18*grain)


def generate(spec, level=5):
    parts = check_spec(spec)
    u, _, _ = topology(level)
    r = 1./np.linalg.norm(u / spec['axes'], axis=1)
    for part in parts.values():
        r += part['height'] * support_field(u, part, spec['seed'])
    return Shape(spec, level, r)


def describe(item):
    rows = {}
    for region in item.spec['supports']:
        xy, t = xy_local(item.rays, region)
        rim = np.abs(t-1.) < .04
        i = t.argmin()
        rows[region['id']] = dict(
            pole_mm=item.vertices[i].tolist(), axes=frame(region['axis']).tolist(),
            span_deg=region['span'], sample_count=int((t < 1.).sum()),
            boundary_mean_radius_mm=float(item.r[rim].mean()) if rim.any() else None,
            shoulder_lift_mm=region['height']*2.66*region['shoulder']*.25*.75**3)
    return rows


def lock_mask(item, locked):
    require(isinstance(locked, (list,tuple)) and all(isinstance(k,str) for k in locked),
            'invalid locks')
    out = np.zeros(len(item.r),bool)
    for k in locked:
        out |= xy_local(item.rays, item.region(k))[1] <= 1.
    return out


def change(item, handles, locked=()):
    """Update a generated support or its relief on an edited shell.
    Changing the footprint of an existing residual requires a new correspondence.
    """
    require(isinstance(handles,dict) and handles, 'missing handles')
    spec = deepcopy(item.spec)
    parts = check_spec(spec)
    fixed = lock_mask(item, locked)
    base = generate(item.spec, item.level)
    ranges = np.zeros(len(item.r),bool)
    for key, value in handles.items():
        pair = key.split('.')
        require(len(pair)==2 and pair[0] in parts, 'unknown handle')
        name, prop = pair
        require(name not in locked, 'locked support')
        require(prop in ('height','span','shoulder','axis'), 'unknown axis')
        require(prop=='axis' or number(value), 'finite scalar required')
        require(prop not in ('axis','span') or base.sha==item.sha, 'unmapped local layer')
        parts[name][prop] = value
        ranges |= xy_local(item.rays,item.region(name))[1] < 1.-LIMIT['collar']
    updated = generate(spec,item.level)
    for key in handles:
        reg = updated.region(key.split('.')[0])
        ranges |= xy_local(item.rays,reg)[1] < 1.-LIMIT['collar']
    r = updated.r if base.sha==item.sha else item.r + (updated.r - base.r)
    changed = r != item.r
    require(changed.any(), 'handle has no effect')
    require(not changed[fixed | ~ranges].any(), 'would move a protected point')
    require(abs(r-item.r).max() <= LIMIT['max_move_mm'], 'handle displacement out of range')
    return Shape(spec,item.level,r)
