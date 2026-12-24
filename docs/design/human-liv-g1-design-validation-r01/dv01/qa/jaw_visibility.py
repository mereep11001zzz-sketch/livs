"""Trace fixed H05/N01 section probes to the nearest body surface of each R07 camera."""
from pathlib import Path
import argparse

import numpy as np

from jaw_trials import trials, unpack
from layer_replay import DV, readj, digest
from cut import table


# Samples within the displayed jaw chart, chosen after seeing the sections.
# U moves diagonally outward and forward. Different U at distinct stations
# means this is not an anatomical trace. Same U across poses at each station.
PROBES = {0: (-3,), 10: (-5,), 20: (-10,), 30: (-15,), 40: (-22,),
          60: (-25, -35, -45), 80: (-35, -45, -55), 100: (-50, -55, -60)}
JAW = DV / 'qa' / 'surface' / 'jaw'
VIEWS = ('head_q35', 'head_q-35', 'head_right', 'head_left', 'head_low')
EPS = 1.e-6


def intersect(paths, u):
    hits = []
    for poly in paths:
        end = np.roll(poly, -1, axis=0)
        inside = (poly[:, 0] <= u) != (end[:, 0] <= u)
        a, b = poly[inside], end[inside]
        h = a[:, 1] + (u - a[:, 0]) * (b[:, 1] - a[:, 1]) / (b[:, 0] - a[:, 0])
        hits.extend(h[(-46 < h) & (h < 20)])
    if len(hits) != 1:
        raise ValueError(f'Unresolved anatomical level at U={u}, V={hits}')
    return float(hits[0])


def section_probes(tag, archive, record):
    for side in 'RL':
        for station, offsets in PROBES.items():
            code = f'{side}{station:02d}'
            paths = unpack(archive, tag + '_' + code)
            frame = record['sections'][code]
            for u in offsets:
                height = intersect(paths, u)
                xyz = frame['center_mm'] + np.array([u, height, frame['shift_mm']]) @ frame['uvw']
                yield dict(stage=tag, side=side, forward_mm=station, u_mm=u,
                           v_mm=round(height, 5)), xyz


def project(vertices, triangles, points, cam):
    """Reproject rays through the exact cut, no dependence on raster rounding."""
    assert cam['projection'] == 'ORTHO' and cam['shift'] == [0, 0]
    frame = np.array(cam['uvw']).T
    p = (points - cam['center_mm']) @ frame
    q = (vertices - cam['center_mm']) @ frame
    # Strict broad phase over all triangles, including unexpected blockers.
    low, high = p[:, :2].min(0)-EPS, p[:, :2].max(0)+EPS
    for axis in (0, 1):
        t = q[:, axis][triangles]
        triangles = triangles[(t.max(1) >= low[axis]) & (t.min(1) <= high[axis])]
    tris = q[triangles]
    low = tris[:, :, :2].min(1) - EPS
    high = tris[:, :, :2].max(1) + EPS
    result = []
    for x, y, z in p:
        which = (low[:, 0] <= x) & (x <= high[:, 0]) & (low[:, 1] <= y) & (y <= high[:, 1])
        a, b, c = tris[which].transpose(1, 0, 2)
        d, e = b-a, c-a
        den = d[:, 0]*e[:, 1] - d[:, 1]*e[:, 0]
        nz = abs(den) > 1.e-12
        den, d, e, a = den[nz], d[nz], e[nz], a[nz]
        s = ((x-a[:, 0])*e[:, 1] - (y-a[:, 1])*e[:, 0]) / den
        t = ((y-a[:, 1])*d[:, 0] - (x-a[:, 0])*d[:, 1]) / den
        keep = (s >= -1.e-9) & (t >= -1.e-9) & (s+t <= 1+1.e-9)
        dz = (a[:, 2] + d[:, 2]*s + e[:, 2]*t)[keep] - z
        if not len(dz) or min(abs(dz)) > EPS:
            raise ValueError('No surface hit agrees with cut point')
        depth = float(dz.max())
        m = cam['n']
        pixel = m * (np.array([x, -y]) / cam['width_mm'] + .5)
        assert np.all((0 < pixel) & (pixel < m))
        result.append(dict(x_px=round(pixel[0], 3), y_px=round(pixel[1], 3),
                           covered_by_mm=round(max(0., depth), 6),
                           visibility='visible' if depth <= EPS else 'occluded'))
    return result


def tests():
    # Opposite windings, a narrow occluder and a shared edge in projection.
    v = np.array([[0, 0, 0], [2, 0, 0], [0, 2, 0], [2, 2, 0],
                  [0, 0, 1], [.7, 0, 1], [0, .7, 1]])
    t = np.array([[0, 1, 2], [1, 2, 3], [6, 5, 4]])
    p = np.array([[.1, .1, 0], [.2, .2, 1], [1., 1., 0.]])
    cam = dict(uvw=np.eye(3), projection='ORTHO', center_mm=[0]*3,
               width_mm=5, n=10, shift=[0, 0])
    r = project(v, t, p, cam)
    assert [q['covered_by_mm'] for q in r] == [1., 0., 0.]
    assert [q['visibility'] for q in r] == ['occluded', 'visible', 'visible']
    assert (r[2]['x_px'], r[2]['y_px']) == (7., 3.)


def run(build, output):
    tests()
    cameras = readj(DV / 'M01' / 'r07' / 'cameras.json')
    record = readj(JAW / 'next' / 'jaw.json')
    archive = JAW / 'next' / 'jaw.npz'
    assert digest(archive) == record['files'][archive.name]
    rows = []
    with np.load(archive, allow_pickle=False) as cuts:
        for tag, vertices, triangles, meta in trials(build, JAW, ['HB', 'HC', 'HD']):
            assert record['poses'][tag] == meta
            probes = list(section_probes(tag, cuts, record))
            pts = np.array([xyz for _, xyz in probes])
            for name in VIEWS:
                hits = project(vertices, triangles, pts, cameras[name])
                for (probe, _), hit in zip(probes, hits):
                    rows.append(dict(**probe, camera=name, **hit))
    table(output, rows)


if __name__ == '__main__':
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('build', type=Path)
    arg.add_argument('output', type=Path)
    opt = arg.parse_args()
    run(opt.build, opt.output)
