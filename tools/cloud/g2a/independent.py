"""G2a independent SI mass properties from Cartesian boundary flux.

Input is a closed, oriented triangle boundary of ONE uniform-density region.
Outward shells add and inward cavity shells subtract. No generation parameters,
target volumes, producer code or origin-based tetrahedra enter this calculation.
Edge checks use vertex IDs. They do not prove shell nesting, intersection freedom,
or exclusive ownership across regions. Those require separate geometric checks.
"""

import numpy as np


_EPS = np.finfo(np.float64).eps
_BLOCK = 16384


def physical(tensor):
    """Necessary principal-moment conditions for CoM inertia of extended matter."""
    try:
        a = np.asarray(tensor)
        if a.shape != (3, 3) or a.dtype.kind not in "fiu":
            return False
        a = a.astype(np.float64, copy=False)
        scale = np.max(np.abs(a))
        if not np.isfinite(scale) or scale <= 0:
            return False
        a = a / scale
        # Numerical roundoff only. Never repair an inadmissible input tensor.
        tol = 128 * _EPS
        if np.max(np.abs(a - a.T)) > tol:
            return False
        low, mid, high = np.linalg.eigvalsh(a)
        return bool(low >= -tol and high <= low + mid + tol)
    except (TypeError, ValueError, OverflowError, FloatingPointError, np.linalg.LinAlgError):
        return False


def _check_edges(f, n):
    """Require distinct triangles and one edge in each direction per edge ID."""
    if n >= 2**31:
        raise ValueError("vertex IDs exceed the checked edge encoding")
    if len(f) % 2:
        raise ValueError("odd triangle count cannot pair all edges")
    canonical = np.sort(f, axis=1)
    if np.any(canonical[:, 1:] == canonical[:, :-1]):
        raise ValueError("repeated vertex index within a face")
    canonical = canonical[np.lexsort(canonical.T)]
    if np.any(np.all(canonical[1:] == canonical[:-1], axis=1)):
        raise ValueError("duplicate triangle, regardless of winding")

    # Low bit is direction. Each undirected pair must occur exactly twice.
    u = f.ravel()
    v = np.roll(f, -1, axis=1).ravel()
    key = 2 * (np.minimum(u, v) * n + np.maximum(u, v)) + (u > v)
    key.sort()
    first, second = key[::2], key[1::2]
    if np.any(first % 2) or np.any(second != first + 1) or np.any(first[1:] == first[:-1]):
        raise ValueError("open, non-manifold or inconsistently oriented edge")


def _flux(points, faces):
    """Integrate volume, first and second moments without density in a local frame.

    For a coordinate i, integrate the primitive in i against n_i dA. The
    primitives for 1, x_i, x_i^2, x_i*x_j are x_i, x_i^2/2, x_i^3/3 and
    x_i^2*x_j/2 (i != j). The latter has a second evaluation using normal j.
    The area-weighted normal is constant per face. A symmetric cubic triangle
    rule uses barycentric centroid weight -27/48 and the three permutations
    of (3/5, 1/5, 1/5) at 25/48 each. No curved interpolation is assumed.
    """
    volumes = np.zeros(3)
    first = np.zeros(3)
    second = np.zeros((3, 3))
    area_bound = 0.0
    for start in range(0, len(faces), _BLOCK):
        # Last axis is contiguous for pairwise float64 reductions.
        triangles = points[faces[start:start + _BLOCK]].transpose(1, 2, 0).copy()
        a, b, c = triangles
        normal = np.cross(b - a, c - a, axis=0)
        twice_area = np.linalg.norm(normal, axis=0)
        longest2 = np.maximum.reduce([np.sum(d * d, axis=0) for d in (a-b, b-c, c-a)])
        if np.any(twice_area <= 64 * _EPS * longest2):
            raise ValueError("zero or numerically degenerate triangle area")
        area_bound += twice_area.sum() / 2
        area = np.ascontiguousarray(normal * 0.5)
        total = a + b + c
        volumes += (area * (total / 3)).sum(axis=1)
        for k in range(4):
            if k == 0:
                p, weight = total / 3, -27 / 48
            else:
                p, weight = (total + 2 * triangles[k - 1]) / 5, 25 / 48
            primitive = (weight / 2) * area * p * p
            first += primitive.sum(axis=1)
            second += (primitive[:, None, :] * p[None, :, :]).sum(axis=2)
    second[np.diag_indices(3)] *= 2 / 3  # x_i^3 / 3, not x_i^3 / 2

    # |x_i| <= 1. Bound roundoff against total area even for subtractive shells.
    tol = 4096 * _EPS * area_bound
    gap = np.max(np.abs(second - second.T))
    if np.any(volumes <= 0):
        raise ValueError("nonpositive signed volume or reversed boundary")
    if np.ptp(volumes) > tol or gap > tol:
        raise ValueError("Cartesian flux measures disagree")
    return volumes, first, (second + second.T) * 0.5, gap


def measure(vertices, faces, density):
    """Return volume, mass, world CoM and CoM inertia in the input XYZ axes.

    vertices: N x 3 real metres, faces: M x 3 zero-based integer IDs,
    density: scalar kg/m^3. Invalid input or numerical failure raises ValueError.
    """
    xyz, f, rho = map(np.asarray, (vertices, faces, density))
    if xyz.ndim != 2 or xyz.shape[1] != 3 or len(xyz) < 4 or xyz.dtype.kind not in "fiu":
        raise ValueError("expected real N x 3 vertices")
    if f.ndim != 2 or f.shape[1] != 3 or len(f) < 4 or f.dtype.kind not in "iu":
        raise ValueError("expected integer M x 3 triangle indices")
    if rho.ndim or rho.dtype.kind not in "fiu" or not np.isfinite(rho) or rho <= 0:
        raise ValueError("density must be a finite positive scalar")
    if f.min() < 0 or f.max() >= len(xyz):
        raise ValueError("triangle index out of range")
    f = f.astype(np.int64, copy=False)
    _check_edges(f, len(xyz))
    try:
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            xyz = xyz.astype(np.float64, copy=False)
            rho = np.float64(rho)
            if not np.isfinite(xyz).all() or not np.isfinite(rho):
                raise ValueError("nonfinite vertices or density")
            # A region may index a larger mesh. Ignore unrelated vertices for
            # frame selection. Centre before integration to avoid offset loss.
            used = np.bincount(f.ravel(), minlength=len(xyz)) > 0
            subset = xyz[used]
            lo, hi = subset.min(axis=0), subset.max(axis=0)
            origin = 0.5 * lo + 0.5 * hi
            scale = np.max(np.maximum(hi - origin, origin - lo))
            if scale <= 0:
                raise ValueError("zero extent")
            points = np.empty_like(xyz)
            points[used] = (subset - origin) / scale
            volumes, first, second, gap = _flux(points, f)
            volume = volumes[0]  # x flux, checked separately against y and z
            center = first / volume
            com = origin + scale * center
            if np.any(com < lo - 128 * _EPS * scale) or np.any(com > hi + 128 * _EPS * scale):
                raise ValueError("CoM outside the bounding box")
            volume_m3 = volume * scale**3
            mass = rho * volume_m3
            central = (second - volume * np.outer(center, center)) * (rho * scale**5)
            inertia = -central
            xx, yy, zz = central.diagonal()
            np.fill_diagonal(inertia, [yy + zz, zz + xx, xx + yy])
            if volume_m3 <= 0 or mass <= 0 or not np.isfinite(mass) or not physical(inertia):
                raise ValueError("invalid integrated mass or unphysical CoM inertia")
            return {
                "volume_m3": float(volume_m3),
                "mass_kg": float(mass),
                "com_m": com.tolist(),
                "inertia_kg_m2": inertia.tolist(),
                "volume_axes_m3": (volumes * scale**3).tolist(),
                "max_mixed_flux_gap_m5": float(gap * scale**5),
                "triangle_count": len(f),
            }
    except (FloatingPointError, OverflowError) as exc:
        raise ValueError("nonfinite or unrepresentable SI measurement") from exc
