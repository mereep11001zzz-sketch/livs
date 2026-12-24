"""Sample the same lower-orbit and sole sections in successive standing poses.

From dv01 run python3 -B qa/section_profile.py r02 r03 > result.csv
Run verify_sections.py first to check all section points against each study.
"""
import argparse
import csv
import json
from pathlib import Path
import re
import sys

import numpy as np

DV = Path(__file__).resolve().parents[1]


def upper_intercept(curves, axis, at):
    """Largest other coordinate where a line cuts the stored closed polygons."""
    maxima = []
    for p in curves:
        q = np.roll(p, -1, axis=0)
        # Half-open convention at a vertex. Parallel segments do not count twice.
        crosses = (p[:, axis] > at) != (q[:, axis] > at)
        if not crosses.any():
            continue
        a = p[crosses]
        direction = q[crosses] - a
        lam = (at - a[:, axis]) / direction[:, axis]
        maxima.append(float(np.max(a[:, 1-axis] + lam * direction[:, 1-axis])))
    if not maxima or not np.isfinite(maxima).all():
        raise ValueError(f"missing or non-finite intercept at {at}")
    return max(maxima)


def rows(person, rev):
    root = DV / person / rev
    path = root / 'measure' / 'sections-1.json'
    src = json.loads(path.read_text())
    audit = json.loads((root / 'audit.json').read_text())
    digest = audit['frames']['1']['objects']['Body']['geometry_sha256']
    if (src['person'], src['frame'], src['unit'], src['body_geometry_sha256']) != (
            person, 1, 'mm', digest):
        raise ValueError(f"body mismatch for {person} {rev}")
    planes = {p['id']: p for p in src['planes']}
    eye_z = planes['H04']['center'][2]
    with np.load(path.with_suffix('.npz'), allow_pickle=False) as archive:
        def curves(name):
            return [archive[f'{name}__{i}'].astype(np.float64)
                    for i in range(planes[name]['loops'])]

        for side, sign in [('R', 1), ('L', -1)]:
            key = 'S_eye_' + side
            eye = planes[key]
            if eye['u'] != [0, 1, 0] or eye['v'] != [0, 0, 1] or eye['center'][1:] != [0, 0]:
                raise ValueError(f"unexpected eye plane in {person} {rev} {key}")
            lines = curves(key)
            front = [upper_intercept(lines, 1, eye_z - dz) for dz in range(10, 25)]
            row = dict(person=person, revision=rev, side=side,
                       eye_x_mm=eye['center'][0], eye_z_mm=eye_z,
                       lower_lid_max_step_mm=round(float(np.abs(np.diff(front)).max()), 4))
            for ft in ['FT2', 'FT3']:
                key = ft + '_' + side
                foot = planes[key]
                if foot['v'] != [0, 0, -1] or foot['u'][0] <= 0 or foot['u'][2] != 0:
                    raise ValueError(f"unexpected foot plane in {person} {rev} {key}")
                lines = curves(key)
                for label, offset in [('medial16', -16), ('lateral21', 21)]:
                    z = foot['center'][2] - upper_intercept(lines, 0, sign * offset)
                    row[f'{ft}_{label}_z_mm'] = round(z, 4)
            yield dict(row, body_geometry_sha256=digest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('revisions', nargs='+')
    args = parser.parse_args()
    if any(not re.fullmatch(r'r[0-9]{2}', rev) for rev in args.revisions):
        parser.error("use rNN version IDs")
    result = [r for p in ('M01', 'F01') for v in args.revisions for r in rows(p, v)]
    writer = csv.DictWriter(sys.stdout, fieldnames=list(result[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(result)
