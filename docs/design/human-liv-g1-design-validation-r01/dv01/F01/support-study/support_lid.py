"""F01, static R09 comparison only. One joint lid design, measured against neutral."""
import numpy as np
from lid_motion import eye, origin, local, template, ramp


def ease(x, a, b):
    t = np.clip((x-a)/(b-a), 0., 1.)
    return t**3*(10.-15.*t+6.*t*t)


def trial(v, side, base):
    """Carry the inner wall on the actual globe and roll skin toward it.

    X stays fixed. The right and left eyes use their own neutral upper and
    lower section lines. No skin is borrowed from the opposite side.
    """
    g = eye('F01', side)
    _, _, k, c, r = g
    ref = template('F01', 'r09', side, base)
    first, last = sorted(abs(ref[[0, -1], 0]))
    idx = np.flatnonzero((v[:, 0]*k > first) & (v[:, 0]*k < last) &
                         (v[:, 1] > 96.) & (abs(v[:, 2]-c[2]) < 25.))
    p = v[idx]
    t = (k*p[:, 0]-first)/(last-first)
    q = local(g, p)
    u, f, z = q.T
    h = p[:, 2] - np.interp(p[:, 0], ref[:, 0], ref[:, 2])
    b = np.interp(p[:, 0], ref[:, 0], ref[:, 1]) - p[:, 2]
    # One continuous upper-to-lower field through the opening.
    up = ease(b/(h+b), .06, .94)
    zz = z*r[2]
    rad = np.linalg.norm(q, axis=1)
    d = (rad - 1.)*r[1]
    support = ease(t, .006, .142)*ease(t, .887 if side == 'R' else .876, .640)
    support *= ease(f, .125, .51)*ease(d, 12.7, 8.2)
    support *= ease(h, 9.1, .7)*ease(b, 8.6, 1.5)
    # Centred near the nasal side of each iris. The peak of the upper
    # sweep moves medially while the temporal return engages sooner.
    def weight(centre, width):
        return np.exp(-((t-centre)/width)**2)
    upper = (.99*weight(.104, .106) + .61*weight(.331, .214)
             - 1.53*weight(.713, .182) - .17*(side == 'L')*weight(.48, .18))
    lower = (1.52*weight(.127, .181) + (.47 if side == 'R' else .28)*weight(.384, .178)
             - .51*weight(.699, .185))
    # Raise the anterior crown relative to the contact wall. The two
    # edges pivot in opposite directions. Avoid cutting a second crease.
    turn = (.81*up - .27*(1.-up))*ease(d, 2.68, 7.40)
    # Keep the broad nose-side transition. Its pre-existing short arcs
    # lose tangent continuity if forced to follow the full crown roll.
    crown = ease(t, .10, .39)
    turn *= (.22+.78*crown)*ease(h, 6.41, .81)*ease(b, 5.1, .25)
    dz = support*(up*upper + (1.-up)*lower + turn)
    # For the deep surface solve the displaced Y on the same ellipsoidal
    # level set. Compress only the projecting free edge, less on the cheek.
    z1 = z+dz/r[2]
    front2 = f*f+z*z-z1*z1
    used = support > 0.
    if not (front2[used] > 0.).all():
        raise ValueError('Non-anterior point on the globe')
    shift_y = ((np.sqrt(np.maximum(front2, 0.))-f)*r[1] +
               origin(g, u*r[0], zz+dz)-origin(g, u*r[0], zz))
    roll = (up*(.105+.128*crown) + (1.-up)*.113)*np.maximum(d-.42, 0.)
    roll *= ease(d, .4, 1.65)*ease(h, 7.25, .12)*ease(b, 5.96, .51)
    shift_y -= support*roll
    new = p[used].copy()
    new[:, 1] += shift_y[used]
    new[:, 2] += dz[used]
    ids = idx[used]
    after = local(g, new)
    radius_change = np.linalg.norm(after, axis=1)-rad[used]
    wall = d[used] <= .40
    assert wall.any() and np.max(abs(radius_change[wall])) < 1.e-12
    # Match the evaluated coordinates Blender actually stores in metres.
    new = (new*.001).astype('<f4').astype(float)*1000.
    changed = np.any(new != v[ids], axis=1)
    ids, new = ids[changed], new[changed]
    delta = new-v[ids]
    assert np.all(delta[:, 0] == 0.)
    return ids, new, dict(side=side, vertices=len(ids), deep_samples=int(wall.sum()),
        chart_error_before_rounding=float(np.max(abs(radius_change[wall]))),
        span_reference_abs_X_mm=[float(first), float(last)], min_mm=delta.min(0).tolist(),
        max_mm=delta.max(0).tolist(), max_length_mm=float(np.linalg.norm(delta, axis=1).max()))


def pose(v, base, sides=('R', 'L')):
    if len(sides) != len(set(sides)) or not set(sides).issubset({'R', 'L'}):
        raise ValueError('No duplicate or unknown eyes')
    w, report = v.copy(), {}
    for side in sides:
        ids, result, report[side] = trial(w, side, base)
        w[ids] = result
    return w, report
