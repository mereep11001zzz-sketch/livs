"""Measure r08 -> r09 on the two archived Blender evaluations, in mm.

Run from dv01 with python3 -B qa/surface_changes_r09.py BUILD OUT [M01 F01].
The stored mesh order must agree. The analyses make no aesthetic acceptance test.
"""
import argparse
import csv
from pathlib import Path
import numpy as np

from check_canthi import face_angles, medial, visibility
from jaw_visibility import tests
from span_sections import meta, geometry, DV, readj
from initial_pair_r07 import require
from cut import table

QA = Path(__file__).resolve().parent
VERSIONS = ('r08', 'r09')


def extent(v, w, frame, name, group, pid, selected):
    idx = np.flatnonzero(selected)
    data = dict(person=pid, frame=frame, mesh=name, area=group, vertices=len(v), changed=len(idx))
    dst = w[idx]
    movement = np.linalg.norm(w[idx]-v[idx], axis=1)
    data['max_mm'] = round(float(movement.max()) if len(idx) else 0., 8)
    data['mean_among_changed_mm'] = round(float(movement.mean()), 8) if len(idx) else ''
    data['max_vertex'] = int(idx[np.argmax(movement)]) if len(idx) else ''
    for i, axis in enumerate('xyz'):
        for key, fn in [('min', np.min), ('max', np.max)]:
            data[f'r09_{axis}_{key}_mm'] = round(float(fn(dst[:, i])), 5) if len(idx) else ''
    return data


def displacements(cache, records):
    pid = records[0]['person']
    for frame in (1, 2):
        a, b = (m['frames'][str(frame)] for m in records)
        require(a.keys() == b.keys(), (pid, frame))
        for name in sorted(a):
            (v, t), (w, q) = [geometry(cache, m, frame, name) for m in records]
            require(v.shape == w.shape and np.array_equal(t, q), (pid, frame, name))
            changed = np.any(v != w, axis=1)
            yield extent(v, w, frame, name, 'all', pid, changed)
            if name == 'Body':
                threshold = 1550 if pid == 'F01' else 1500
                for group, condition in [('above', w[:, 2] >= threshold),
                                         ('below', w[:, 2] < threshold)]:
                    yield extent(v, w, frame, name, f'{group}_{threshold}', pid, changed & condition)


def same_edges(cache, records, frame):
    """Retain all ten previously flagged pairs, including those now below 90 degrees."""
    with (QA / 'eye-r08' / 'edges.csv').open(encoding='utf-8', newline='') as fp:
        old = {(int(r['a']), int(r['b'])): r for r in csv.DictReader(fp) if int(r['frame']) == frame}
    require(len(old) == 10, old)
    (v, t), (w, q) = [geometry(cache, m, frame, 'Body') for m in records]
    require(np.array_equal(t, q) and v.shape == w.shape, frame)
    a, b = t.ravel(), np.roll(t, -1, 1).ravel()
    key = np.minimum(a, b).astype(np.int64) * len(v) + np.maximum(a, b)
    order = key.argsort().reshape((-1, 2))
    unique = key[order[:, 0]]
    require(np.array_equal(unique, key[order[:, 1]]) and np.all(np.diff(unique)>0), frame)
    pairs = order // 3
    before, after = [face_angles(vertices, t, pairs) for vertices in (v, w)]
    for rev, angle in zip(VERSIONS, (before, after)):
        report = readj(DV / 'F01' / rev / 'audit.json')['frames'][str(frame)]['objects']['Body']
        require(np.isfinite(angle).all() and
                int((angle>90).sum()) == report['topology']['dihedral_over_90_deg'], rev)
    mask = (before > 90) != (after > 90)
    track = np.isin(unique, [x * len(v) + y for x, y in old])
    require(int(track.sum()) == len(old), frame)
    for index in np.flatnonzero(track | mask):
        x, y = divmod(int(unique[index]), len(v))
        if (x, y) in old:
            base = old[x, y]
            require(abs(float(base['after_deg'])-before[index]) < 1e-6, base)
            require(sorted(pairs[index]) == [int(base['triangle_a']), int(base['triangle_b'])], base)
        kind = 'fell_below' if mask[index] and before[index] > 90 else ('rose_above' if mask[index] else 'retained')
        yield dict(frame=frame, a=x, b=y, traced_from_r08=int(track[index]),
                   change=kind, r08_deg=round(float(before[index]), 6),
                   r09_deg=round(float(after[index]), 6),
                   length_mm=round(float(np.linalg.norm(w[x]-w[y])), 6))


def m01_samples(v, t, version, angles):
    # The r08 measurements traced x=12. Preserve the exact calculation by
    # translating both x=-12 and the secondary x=+/-13.30 onto the same axis.
    probes = []
    for x in (12., -12., 13.3, -13.3):
        transformed = v.copy()
        transformed[:, 0] += 12. - x
        xyz, values = medial(transformed, t)
        xyz[:, 0] = x
        for p, d in zip(xyz, values):
            angles.append(dict(revision=version, x_mm=x, y_mm=round(p[1], 6),
                               z_mm=p[2], turn_deg=round(d, 6)))
            if (abs(x) == 12. and p[2] in (1684., 1691.5)) or (abs(x) == 13.3 and p[2] == 1687.):
                probes.append((f'X{x}Z{p[2]}', np.array([p, p])))
    return probes


def run(cache, out, pid):
    out.mkdir(exist_ok=True, parents=True)
    records = [meta(pid, rev) for rev in VERSIONS]
    require(records[0]['cameras_sha256'] == records[1]['cameras_sha256'], pid)
    changes = list(displacements(cache, records))
    table(out / f'{pid}-displacement.csv', changes)
    angles, rays = [], []
    if pid == 'F01':
        edges = [r for frame in (1, 2) for r in same_edges(cache, records, frame)]
        table(out / 'F01-edges.csv', edges)
    for record in records:
        v, t = geometry(cache, record, 1, 'Body')
        if pid == 'F01':
            probes = [(f"{r['a']}-{r['b']}", v[[r['a'], r['b']]]) for r in edges if r['frame'] == 1]
        else:
            probes = m01_samples(v, t, record['revision'], angles)
        rays.extend(visibility(cache, record, probes))
    if pid == 'M01':
        with (QA / 'eye-r08' / 'turns.csv').open(encoding='utf-8') as fp:
            before = [r for r in csv.DictReader(fp) if r['revision'] == 'r08']
        now = [r for r in angles if r['revision'] == 'r08' and r['x_mm'] == 12.]
        require(len(before) == len(now) and all(float(x[k]) == y[k] for x, y in zip(before, now)
                                                for k in ('x_mm', 'y_mm', 'z_mm', 'turn_deg')), 'r08 check')
        table(out / 'M01-turns.csv', angles)
    table(out / f'{pid}-rays.csv', rays)
    print(pid, len(changes), len(rays), 'verified')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('cache', type=Path)
    ap.add_argument('output', type=Path)
    ap.add_argument('person', nargs='*')
    a = ap.parse_args()
    tests()
    for subject in (a.person or ('M01', 'F01')):
        require(subject in ('M01', 'F01'), subject)
        run(a.cache, a.output, subject)
