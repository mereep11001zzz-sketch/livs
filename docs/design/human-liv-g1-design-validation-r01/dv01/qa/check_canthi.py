"""Recheck and project r07/r08 canthus diagnostics from the evaluated meshes.

F01: same vertex pair, both poses, crossing the normal-angle >90 degree diagnostic.
M01: sagittal X=12, common Z, chords 3 mm apart, positive Y toward the camera.
Project the standing points against all study surfaces. No smoothing or fitting.
"""
from pathlib import Path
import argparse

import numpy as np

from jaw_visibility import project as depth_test, tests
from layer_replay import DV, readj, meta
from span_sections import geometry
from optic import project
from cut import table

CAMS = ('art_head', 'eyes', 'head_front', 'head_q35', 'head_q-35', 'eye_q',
        'head_right', 'head_left', 'head_low', 'head_high')
REVS = ('r07', 'r08')


def face_angles(vertices, tri, pair):
    start = vertices[tri[:, 0]]
    n = np.cross(vertices[tri[:, 1]]-start, vertices[tri[:, 2]]-start)
    n /= np.linalg.norm(n, axis=1)[:, None]
    dots = np.einsum('ij,ij->i', n[pair[:, 0]], n[pair[:, 1]])
    return np.degrees(np.arccos(np.clip(dots, -1, 1)))


def changes(cache, infos, frame):
    (a, t), (b, q) = [geometry(cache, m, frame, 'Body') for m in infos]
    assert np.array_equal(t, q) and a.shape == b.shape
    x, y = t.ravel(), np.roll(t, -1, 1).ravel()
    key = np.minimum(x, y).astype(np.int64)*len(a) + np.maximum(x, y)
    order = key.argsort().reshape(-1, 2)
    assert np.array_equal(key[order[:, 0]], key[order[:, 1]])
    assert np.all(np.diff(key[order[:, 0]]) > 0)
    pairs = order//3
    before = face_angles(a, t, pairs)
    after = face_angles(b, t, pairs)
    for rev, angle in zip(REVS, (before, after)):
        obj = readj(DV/'F01'/rev/'audit.json')['frames'][str(frame)]['objects']['Body']
        assert (angle > 90).sum() == obj['topology']['dihedral_over_90_deg']
    for k in np.flatnonzero((before > 90) != (after > 90)):
        lo, hi = divmod(int(key[order[k, 0]]), len(a))
        edge = b[[lo, hi]]
        mid = edge.mean(0)
        row = dict(frame=frame, change='new' if after[k] > 90 else 'resolved',
                   a=lo, b=hi, triangle_a=int(min(pairs[k])), triangle_b=int(max(pairs[k])),
                   before_deg=round(before[k], 6), after_deg=round(after[k], 6),
                   after_length_mm=round(np.linalg.norm(edge[1]-edge[0]), 6),
                   x_mm=round(mid[0], 6), y_mm=round(mid[1], 6), z_mm=round(mid[2], 6))
        yield row


def medial(v, t):
    """Frontmost Body point on each Y-parallel ray at the fixed sagittal level."""
    x = 12.
    q = v[t, 0]
    w = v[t[(q.min(1) <= x) & (q.max(1) >= x)]]
    z = np.arange(1677., 1727.25, .5)
    p = []
    for h in z:
        hits = []
        for f in w[(w[:, :, 2].min(1) <= h) & (w[:, :, 2].max(1) >= h)]:
            coords = f[:, (0, 2)]
            a = (coords[1:] - coords[0]).T
            if abs(np.linalg.det(a)) < 1.e-12:
                continue
            u, s = np.linalg.solve(a, [x, h] - coords[0])
            if u >= -1.e-9 and s >= -1.e-9 and u+s <= 1+1.e-9:
                hits.append(np.array([1-u-s, u, s]) @ f[:, 1])
        p.append([x, max(hits), h])
    p = np.array(p)
    slopes = np.arctan2(p[6:, 1] - p[:-6, 1], 3.)
    turns = np.degrees(abs(slopes[6:] - slopes[:-6]))
    return p[6:-6], turns


def all_meshes(cache, m):
    vertices, tris = [], []
    for name in ('Body', *sorted(set(m['frames']['1']) - {'Body'})):
        v, t = geometry(cache, m, 1, name)
        tris.append(t+sum(map(len, vertices)))
        vertices.append(v)
    return np.concatenate(vertices), np.concatenate(tris)


def screen_hits(vertices, triangles, xyz, cam):
    """Return original camera depth to any occluder at each point, in mm."""
    # Transform to camera space first. In perspective, project xyz together,
    # so triangles remain planar. Convert resulting depths back to camera units.
    def local(points):
        q = (points-cam['center_mm']) @ np.array(cam['uvw']).T
        if cam['projection'] == 'PERSP':
            d = cam['d_mm']
            assert np.all(q[:, 2] < d)
            q *= d / (d-q[:, 2:3])
        return q

    pts = local(xyz)
    adjusted = dict(cam, center_mm=[0., 0., 0.], projection='ORTHO',
                    uvw=np.eye(3), shift=[0., 0.])
    q = local(vertices)
    # Re-use the all-triangle barycentric front-depth test. Cull only triangles
    # whose projected bounding boxes miss the entire set of sample points.
    for axis in (1, 0):
        xy = q[triangles, axis]
        triangles = triangles[(xy.max(1) >= pts[:, axis].min()-1.e-6) &
                              (xy.min(1) <= pts[:, axis].max()+1.e-6)]
    hits = depth_test(q, triangles, pts, adjusted)
    depth = np.array([h['covered_by_mm'] for h in hits])
    if cam['projection'] == 'PERSP':
        d, z = cam['d_mm'], pts[:, 2]
        depth = d*(z+depth)/(d+z+depth) - d*z/(d+z)
    return depth


def visibility(cache, m, points):
    v, t = all_meshes(cache, m)
    cams = readj(DV / m['person'] / m['revision'] / 'cameras.json')
    # One row per landmark or edge. For an edge, trace 10%, 50%, 90% locations.
    samples = []
    for tag, ends in points:
        a, b = ends
        samples.append(np.array([a+.1*(b-a), (a+b)/2, a+.9*(b-a)]))
    flat = np.concatenate(samples)
    for name in CAMS:
        cam = cams[name]
        assert np.max(np.abs(cam['shift'])) < 1.e-5
        pixels = project(cam, flat)
        valid = ((pixels >= 0) & (pixels < cam['n']-1)).all(axis=1)
        depth = np.full(len(flat), np.nan)
        if valid.any():
            depth[valid] = screen_hits(v, t, flat[valid], cam)
        for i, (tag, ends) in enumerate(points):
            idx = i*3 + 1
            d = depth[idx-1:idx+2]
            edge = np.linalg.norm(ends[1] - ends[0]) > 0
            out = dict(person=m['person'], revision=m['revision'], probe=tag,
                       camera=name, n=cam['n'], x_px=round(pixels[idx, 0], 3),
                       y_px=round(pixels[idx, 1], 3),
                       span_px=round(np.linalg.norm(np.diff(project(cam, ends), axis=0)), 5)
                       if edge else '')
            for j, k in enumerate(('near_a', 'middle', 'near_b')):
                out[k+'_covered_mm'] = (round(max(0., d[j]), 6) if np.isfinite(d[j]) else 'out') \
                    if edge or j == 1 else ''
            yield out


def run(cache, folder):
    tests()
    female = [meta('F01', rev) for rev in REVS]
    male = [meta('M01', rev) for rev in REVS]
    edges = [r for f in (1, 2) for r in changes(cache, female, f)]
    table(folder/'edges.csv', edges)
    angles, rays = [], []
    for m in female:
        v, _ = geometry(cache, m, 1, 'Body')
        probes = [(f"{e['a']}-{e['b']}", v[[e['a'], e['b']]]) for e in edges if e['frame'] == 1]
        rays.extend(visibility(cache, m, probes))
    for m in male:
        p, turn = medial(*geometry(cache, m, 1, 'Body'))
        probes = []
        for point, a in zip(p, turn):
            angles.append(dict(revision=m['revision'], x_mm=point[0], y_mm=round(point[1], 6),
                               z_mm=point[2], turn_deg=round(a, 6)))
            if point[2] in (1684., 1691.5):
                probes.append((f'X12Z{point[2]}', np.array([point, point])))
        rays.extend(visibility(cache, m, probes))
    table(folder/'turns.csv', angles)
    table(folder/'rays.csv', rays)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('cache', type=Path)
    ap.add_argument('folder', type=Path)
    a = ap.parse_args()
    a.folder.mkdir(parents=True, exist_ok=True)
    run(a.cache, a.folder)
