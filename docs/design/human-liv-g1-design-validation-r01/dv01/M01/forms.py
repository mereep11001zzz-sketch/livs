"""M01 の断面と隆起・陥凹を構成する関数。"""
from functools import lru_cache
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator


@lru_cache(None)
def spline(data, monotonic):
    q = np.asarray(data)
    if monotonic:
        return PchipInterpolator(q[:, 0], q[:, 1:])
    return CubicSpline(q[:, 0], q[:, 1:], bc_type='natural')


def at(t, table, monotonic=False):
    return spline(table, monotonic)(np.clip(t, table[0][0], table[-1][0])).T


def ease(x, a, b):
    v = np.clip((x - a) / (b - a), 0., 1.)
    return v * v * (3. - 2. * v)


def softmin(a, b, r):
    return np.minimum(a, b) - np.maximum(r - np.abs(a - b), 0.)**2 / (4. * r)


def softmax(a, b, r):
    return -softmin(-a, -b, r)


def hypot(x, y):
    return np.sqrt(x*x + y*y)


def sq(x):
    return x * x


def G(x, w):
    return np.exp(-sq(x / w))


def B(x, z, w, h):
    return np.exp(-sq(x / w) - sq(z / h))


def band(x, lo, hi, edge=1.):
    return ease(x, lo-edge, lo) * ease(x, hi+edge, hi)


def section(x, dy, rx, ry, power=2.):
    """左右または前後で異なる断面と曲率を使う。"""
    rx = np.maximum(rx, .12)
    ry = np.maximum(ry, .12)
    u, v = np.abs(x)/rx, dy/ry
    d = np.sqrt(u**power + v*v) - 1.
    m = np.maximum(u*u + v*v, 1.e-6)
    q = np.sqrt((u*u*ry*ry + v*v*rx*rx) / m)
    return d * rx * ry / np.maximum(q, .5 * np.minimum(rx, ry))


def loft(x, y, z, rows, monotonic=False, power=2.):
    """各行に高さ、断面中心x、半幅、最前、最奥を記す。"""
    cx, w, front, rear = at(z, rows, monotonic)
    cy = (front + rear) * .5
    d = section(x - cx, y - cy, w, front - cy, power)
    return np.maximum(d, np.maximum(rows[0][0] - z, z - rows[-1][0]))
