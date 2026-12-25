"""Static G2a contact audit, Blender 4.3.2 CLI. No scene or generation dependencies.

blender -b --factory-startup --disable-autoexec -t 4 --python-exit-code 1 \
    -P tools/cloud/g2a/contact_audit.py -- geometry.npz new-contact.json
"""

from hashlib import sha256
from functools import cached_property
from itertools import combinations
import json
from pathlib import Path
import sys
from types import SimpleNamespace

from mathutils.bvhtree import BVHTree
import numpy as np


EPS = 1e-10  # m in the source float64 frame, not BVH precision
PARTS = {"head", "thorax", "waist", "pelvis"} | {
    p + "." + s for p in ("upper", "lower", "hand", "thigh", "shank", "foot") for s in "RL"
}


def dot(x, y):
    return np.einsum("...i,...i->...", x, y)


def unit(x):
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-30)


def cut_span(tri, d, axis):
    """Interval projected on the line of intersection of the two planes."""
    t = dot(tri, axis[:, None])
    d1, t1 = np.roll(d, -1, 1), np.roll(t, -1, 1)
    cut = ((d < -EPS) & (d1 > EPS)) | ((d > EPS) & (d1 < -EPS))
    u = np.where(cut, d / np.where(cut, d - d1, 1.), 0.)
    x = t + u * (t1 - t)
    hit = cut | (np.abs(d) <= EPS)
    return np.where(hit, x, np.inf).min(1), np.where(hit, x, -np.inf).max(1)


def intersection(a, b):
    """Signed length of overlap, or least in-plane overlap for coplanar faces."""
    a0 = a[:, :1]
    a, b = a - a0, b - a0
    na, nb = [unit(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])) for t in (a, b)]
    da, db = dot(a - b[:, :1], nb[:, None]), dot(b, na[:, None])
    line = unit(np.cross(na, nb))
    la, ha = cut_span(a, da, line)
    lb, hb = cut_span(b, db, line)
    width = np.minimum(ha, hb) - np.maximum(la, lb)
    flat = (np.abs(da).max(1) <= EPS) & (np.abs(db).max(1) <= EPS)
    if flat.any():
        x, y = a[flat], b[flat]
        edges = np.concatenate([np.roll(t, -1, 1) - t for t in (x, y)], axis=1)
        axes = unit(np.cross(na[flat, None], edges))
        u, v = [t @ axes.transpose(0, 2, 1) for t in (x, y)]
        width[flat] = np.minimum(u.max(1) - v.min(1), v.max(1) - u.min(1)).min(1)
    return width, flat


def orientation(v, f):
    """Separate vertex-connected components before testing outward flux signs."""
    labels = np.arange(len(v))
    work = f
    while len(work):
        group = labels[work]
        low = group.min(1)
        mixed = group.max(1) != low
        work = work[mixed]
        np.minimum.at(labels, group[mixed], low[mixed, None])
        while np.any(labels[labels] != labels):
            labels = labels[labels]
    _, component = np.unique(labels[f[:, 0]], return_inverse=True)
    a, b, c = v[f].transpose(1, 0, 2)
    normal = np.cross(b-a, c-a)
    flux = np.bincount(component, dot(normal, a-a.mean(0)))
    return dict(outward=int((flux > 0).sum()), inward=int((flux < 0).sum()),
                zero=int((flux == 0).sum()), degenerate=int((dot(normal, normal) == 0).sum()))


class Skin:
    def __init__(self, pack, key):
        self.key = key
        self.v = pack[key + "_v"]
        self.f = pack[key + "_f"]
        cap = pack[key + "_cap"] if key != "exterior" else np.empty((0, 3), int)
        self.full = np.vstack([self.f, cap])
        if not np.isfinite(self.v).all() or self.full.min() < 0 or self.full.max() >= len(self.v):
            raise ValueError("invalid geometry " + key)
        used = self.v[np.unique(self.full)]
        self.lo, self.hi = used.min(0), used.max(0)
        self.planes = {}
        prefix = key + "_port_"
        for k in pack.keys():
            if k.startswith(prefix):
                ring = self.v[pack[k][1:]]
                center = ring.mean(0)
                r = ring - center
                normal = unit(np.cross(r, np.roll(r, 1, axis=0)).sum(0))
                if (used.mean(0) - center) @ normal > 0:
                    normal = -normal
                if (np.linalg.norm(normal) < .99 or np.max(abs(r @ normal)) > EPS
                        or np.max((used-center) @ normal) > EPS):
                    raise ValueError("cut is not a supporting plane " + k)
                port = k[len(prefix):]
                # A foot's local "ankle" belongs to its own side only.
                if port == "ankle" and key.startswith("foot."):
                    port += key[4:6]
                if port in self.planes:
                    raise ValueError("duplicate local port " + port)
                self.planes[port] = (center, normal)
        # Choose a skin point away from shared cut planes for containment.
        sample = self.v[self.f].mean(1)
        clear = np.ones(len(sample))
        for center, normal in self.planes.values():
            clear = np.minimum(clear, abs((sample-center) @ normal))
        self.probe = sample[clear.argmax()]
        self.tree = BVHTree.FromPolygons(self.v.tolist(), self.f.tolist(),
                                         all_triangles=True, epsilon=2e-7)

    @cached_property
    def closed(self):
        if len(self.full) == len(self.f):
            return self
        tree = BVHTree.FromPolygons(self.v.tolist(), self.full.tolist(),
                                    all_triangles=True, epsilon=2e-7)
        return SimpleNamespace(key=self.key, v=self.v, f=self.full, tree=tree)

    def winding(self, point):
        """Oriented solid angle of the closed shell, including the cut caps."""
        if (point < self.lo-EPS).any() or (point > self.hi+EPS).any():
            return 0.
        a, b, c = unit(self.v[self.full] - point).transpose(1, 0, 2)
        angle = np.arctan2(dot(a, np.cross(b, c)), 1 + dot(a, b) + dot(b, c) + dot(c, a))
        return float(angle.sum() / (2*np.pi))


def contacts(a, b, stats, issues, poles=()):
    same = a is b
    ids = np.asarray(a.tree.overlap(b.tree), dtype=np.int64).reshape(-1, 2)
    if same and len(ids):
        ids.sort(axis=1)
        ids = ids[ids[:, 0] != ids[:, 1]]
        ids = np.array(divmod(np.unique(ids[:, 0]*len(a.f) + ids[:, 1]), len(a.f))).T
    stats["bvh_candidates"] += len(ids)
    for start in range(0, len(ids), 8192):
        part = ids[start:start+8192]
        fa, fb = a.f[part[:, 0]], b.f[part[:, 1]]
        x, y = a.v[fa], b.v[fb]
        width, flat = intersection(x, y)
        hit = width >= -EPS
        if same:
            common = (fa[:, :, None] == fb[:, None, :]).sum((1, 2))
            # A shared edge in distinct planes is itself their complete intersection.
            legal = ((common == 2) & ~flat) | ((common > 0) & (common < 3) & (width <= EPS))
            for p in poles:
                at_pole = [np.linalg.norm(t-p, axis=2).min(1) <= EPS for t in (x, y)]
                legal |= at_pole[0] & at_pole[1] & (width <= EPS)
            stats["incident_contacts"] += int((hit & legal).sum())
            hit &= ~legal
        stats["float64_rejected"] += int((width < -EPS).sum())
        if hit.any():
            lo = np.maximum(x[hit].min(1), y[hit].min(1)).min(0)
            hi = np.minimum(x[hit].max(1), y[hit].max(1)).max(0)
            issues.append(dict(kind="intersection", pair=[a.key,b.key], count=int(hit.sum()),
                               positive_extent=int((hit & (width > EPS)).sum()),
                               candidate_bounds_m=[lo.tolist(),hi.tolist()],
                               coplanar=int((hit & flat).sum()), face_examples=part[hit][:4].tolist()))


def audit(pack):
    parts = pack["parts"].tolist()
    if len(parts) != 16 or set(parts) != PARTS:
        raise ValueError("unexpected part IDs")
    issues, signs, outer, poles = [], {}, {}, []
    counts = dict(self_tests=0, nested_pairs=0, interpart_pairs=0, aabb_separated=0,
                  shared_planes=0, wrist_poles=0, winding_probes=0, bvh_candidates=0,
                  incident_contacts=0, float64_rejected=0)
    def check_skin(skin, n=1, allowed=()):
        out = signs[skin.key] = orientation(skin.v, skin.full)
        if out != dict(outward=n, inward=0, zero=0, degenerate=0):
            issues.append(dict(kind="component_or_orientation", skin=skin.key))
        contacts(skin, skin, counts, issues, allowed)
        counts["self_tests"] += 1

    def check_point(a, b, expected):
        w = b.winding(a.probe)
        counts["winding_probes"] += 1
        if abs(w-expected) > 1e-6:
            issues.append(dict(kind="containment", point_on=a.key, in_shell=b.key,
                               point_m=a.probe.tolist(), winding=w, expected=expected))

    for name in parts:
        shells = [Skin(pack, name+"_"+str(i)) for i in range(4)]
        outer[name] = shells[-1]
        for s in shells:
            check_skin(s)
        for a, b in combinations(shells, 2):
            counts["nested_pairs"] += 1
            contacts(a, b, counts, issues)
            check_point(a, b, 1)
            check_point(b, a, 0)
            if np.any(a.lo < b.lo-EPS) or np.any(a.hi > b.hi+EPS):
                issues.append(dict(kind="nested_bounds", inner=a.key, outer=b.key))

    for left, right in combinations(parts, 2):
        a, b = outer[left], outer[right]
        counts["interpart_pairs"] += 1
        # The only legal interpart volume separators are opposing verified
        # supporting planes at named ports and the tangent wrist pole.
        shared = (set(a.planes) & set(b.planes)) - {"sole"}
        if shared:
            for key in sorted(shared):
                x, u = a.planes[key]
                y, v = b.planes[key]
                if np.linalg.norm(u+v) > EPS or abs((x-y) @ u) > EPS:
                    issues.append(dict(kind="nonopposing_cut", port=key))
                else:
                    counts["shared_planes"] += 1
            continue
        if left.startswith("hand."):
            left, right, a, b = right, left, b, a
        if left.startswith("lower.") and right == "hand."+left[-1]:
            pole, axis = a.planes["wrist."+left[-1]]
            points = b.v[np.unique(b.f)]
            close = points[(points-pole) @ axis <= EPS]
            if len(close) == 1 and np.linalg.norm(close[0]-pole) <= EPS:
                counts["wrist_poles"] += 1
                poles.append(pole)
            else:
                issues.append(dict(kind="wrist_pole", pair=[left,right], contacts=len(close)))
            continue
        if (a.hi+EPS < b.lo).any() or (b.hi+EPS < a.lo).any():
            counts["aabb_separated"] += 1
            continue
        contacts(a.closed, b.closed, counts, issues)
        check_point(a, b, 0)
        check_point(b, a, 0)
    # Body, two arm proxies and two hand proxies are distinct closed components.
    check_skin(Skin(pack, "exterior"), 5, poles)
    if counts["shared_planes"] != 11 or counts["wrist_poles"] != 2:
        issues.append(dict(kind="missing_expected_separators"))
    return dict(passed=not issues, counts=counts, orientation=signs, findings=issues,
                limits=["Blender float32 BVH candidates, float64 intersection test at 1e-10 m.",
                        "Grazing, coplanar or sub-resolution pairs may evade the BVH.",
                        "One winding probe per connected skin per relevant direction.",
                        "Self/nested tests omit coincident cuts. Other interpart BVHs include caps.",
                        "Port identity and directed edges checked separately."])


if __name__ == "__main__":
    src, dst = map(Path, sys.argv[sys.argv.index("--")+1:])
    try:
        with np.load(src, allow_pickle=False) as data:
            result = audit(data)
    except Exception as e:
        result = dict(passed=False, incomplete=True, error=f"{type(e).__name__}: {e}")
    result.update(geometry_sha256=sha256(src.read_bytes()).hexdigest(),
                  checker_sha256=sha256(Path(__file__).read_bytes()).hexdigest())
    with dst.open("x", encoding="utf-8") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")
    print("G2a contacts", result.get("counts", result.get("error")), "passed", result["passed"])
    if not result["passed"]:
        raise RuntimeError("Contact audit failed or incomplete. See " + str(dst))
