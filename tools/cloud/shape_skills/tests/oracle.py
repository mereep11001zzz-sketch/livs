"""Independent synthetic test inputs. All radii in mm, angles in degrees.

+Z is up, front camera at -Y. Sample on arbitrary unit rays, in any order.
Only the test harness should see the answer key or undamaged radii.
"""

import numpy as np


def spec(index):
    """Allocate the whole descriptor on each call, including nested lists."""
    if index == 0:
        return dict(version=1, id="Agate", seed=1937, axes=[49.5, 38.0, 31.25],
                    supports=[
                        dict(id="Larch", axis=[-0.79, -0.64, 0.19], span=40.0,
                             height=8.6, shoulder=0.64),
                        dict(id="Maple", axis=[0.82, -0.58, 0.23], span=34.0,
                             height=-4.7, shoulder=0.35),
                    ])
    if index == 1:
        return dict(version=1, id="Jasper", seed=6172, axes=[54.25, 35.25, 29.75],
                    supports=[
                        dict(id="Larch", axis=[-0.66, -0.72, 0.24], span=36.0,
                             height=-5.4, shoulder=0.57),
                        dict(id="Maple", axis=[0.88, -0.51, 0.17], span=38.0,
                             height=7.8, shoulder=0.46),
                        dict(id="Cedar", axis=[-0.72, 0.69, -0.29], span=32.0,
                             height=3.9, shoulder=0.26),
                    ])
    raise ValueError("expected fixture index 0 or 1")


def cases(index):
    """Answer key for held-out input codes, independent of execution order."""
    if index == 0:
        return {
            "K4T": dict(kind="step", region="Maple"),
            "N8H": dict(kind="clean", region=None),
            "X3J": dict(kind="dent", region="Larch"),
            "B6Q": dict(kind="loss", region="Larch"),
        }
    if index == 1:
        return {
            "U5P": dict(kind="loss", region="Maple"),
            "G7Y": dict(kind="dent", region="Maple"),
            "W2R": dict(kind="step", region="Larch"),
            "Q9A": dict(kind="clean", region=None),
        }
    raise ValueError("expected fixture index 0 or 1")


def _chart(rays, support):
    # Equidistant azimuthal projection centered on the support. The opposite
    # hemisphere is outside every patch, even at the antipode.
    axis = np.array(support["axis"])
    axis /= np.linalg.norm(axis)
    east = np.cross([0.0, 0.0, 1.0], axis)
    east /= np.linalg.norm(east)
    north = np.cross(axis, east)
    u, v, w = (np.sum(rays * a, axis=1) for a in (east, north, axis))
    h = np.hypot(u, v)
    scale = np.degrees(np.arctan2(h, w)) / np.maximum(h, 1e-15)
    return np.where(w > 0, u * scale, 180.0), np.where(w > 0, v * scale, 0.0)


def _rotate(u, v, angle):
    c, s = np.cos(angle), np.sin(angle)
    return c * u + s * v, c * v - s * u


def target(index, UNIT):
    """Evaluate a tapered ovoid with a swept dorsal crest and C2 relief."""
    cfg = spec(index)
    rays = np.asarray(UNIT, dtype=float)
    if rays.ndim != 2 or rays.shape[1] != 3:
        raise ValueError("UNIT must be an N x 3 array")
    if not np.all(np.abs(np.sum(rays * rays, axis=1) - 1) < 1e-5):
        raise ValueError("expected finite unit directions")
    x, y, z = rays.T
    phase = np.deg2rad(cfg["seed"] % 360)
    r = 1.0 / np.linalg.norm(rays / cfg["axes"], axis=1)
    r += 1.4 * np.cos(phase) * x**3 + 0.8 * y * z
    sweep = y + z * (0.34 * np.sin(phase) + 0.42 * x - 0.27 * x**2)
    r += 2.4 * np.maximum(z, 0)**3 * np.exp(-16.0 * sweep**2)
    for support in cfg["supports"]:
        a, b = _rotate(*_chart(rays, support), phase + support["height"] / 10)
        shoulder = support["shoulder"]
        q = (a**2 + (b / (0.72 + 0.32 * shoulder))**2) / support["span"]**2
        r += support["height"] * np.maximum(1 - q, 0)**3 * (1 + 2 * shoulder * q)
    return r


def _ramp(t):
    t = np.clip(t, 0.0, 1.0)
    return t**3 * (10.0 + t * (6.0 * t - 15.0))


def damaged(index, code, UNIT):
    """Inject one compact defect, or return a bit-identical clean control."""
    case = cases(index)[code]
    r = target(index, UNIT)
    if case["kind"] == "clean":
        return r
    region = next(s for s in spec(index)["supports"] if s["id"] == case["region"])
    u, v = _chart(np.asarray(UNIT, dtype=float), region)
    direction = 1 if index == 0 else -1
    if case["kind"] == "dent":
        a, b = _rotate(u - 2.6 * direction, v + 1.0, 0.54 * direction)
        d = np.hypot(a / 15.8, b / 12.6)
        delta = -(4.8 + 0.5 * index) * _ramp(1 - d)
    elif case["kind"] == "loss":
        d = np.hypot(u, v) / (32.0 - 3.0 * index)
        delta = -(6.1 - 0.55 * index) * _ramp(1 - d)
    else:
        # A rounded ledge with a short plateau. The shortest transition
        # from plateau to unchanged surface spans 10 degrees in this chart.
        a, b = _rotate(u, v, -0.38 * direction)
        d = ((a / 19.6)**4 + (b / 16.4)**4)**0.25
        delta = (3.45 + 0.25 * index) * _ramp((1 - d) * 16.4 / 10.0)
    return r + np.where(np.hypot(u, v) < 0.85 * region["span"], delta, 0.0)
