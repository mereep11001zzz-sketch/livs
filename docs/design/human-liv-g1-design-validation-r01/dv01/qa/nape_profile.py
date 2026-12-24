"""Locate changes in the rear silhouette on three sagittal section polylines.

Run after verify_sections.py. From dv01 use
python3 -B qa/nape_profile.py r02 r03 r04 > /tmp/nape-profile-r04.csv
"""
import argparse
import csv
import json
import re
import sys

import numpy as np

from section_profile import DV, upper_intercept


def sample(person, rev):
    folder = DV / person / rev
    path = folder / 'measure/sections-1.json'
    src = json.loads(path.read_text())
    geo = json.loads((folder / 'audit.json').read_text())['frames']['1']['objects']['Body']['geometry_sha256']
    if (src['person'], src['frame'], src['unit'], src['body_geometry_sha256']) != (person, 1, 'mm', geo):
        raise ValueError(f'body mismatch in {person} {rev}')
    planes = {p['id']: p for p in src['planes']}
    eye = planes['H04']['center'][2]
    z = np.arange(np.ceil(2*(eye-47)), np.floor(2*(eye-27))+1) * .5
    with np.load(path.with_suffix('.npz'), allow_pickle=False) as npz:
        for key in ['S00', 'S_ala_R', 'S_ala_L']:
            plane = planes[key]
            if (plane['u'], plane['v'], plane['center'][1:]) != ([0, 1, 0], [0, 0, 1], [0, 0]):
                raise ValueError(f'unexpected axes in {person} {rev} {key}')
            # Invert the horizontal axis to return the least Y (back), including all closed loops.
            paths = [npz[f'{key}__{i}'].astype(np.float64) * [-1, 1] for i in range(plane['loops'])]
            y = -np.array([upper_intercept(paths, 1, h) for h in z])
            turn = np.diff(np.degrees(np.arctan(np.diff(y) / .5)))
            i = np.argmax(np.abs(turn))
            yield dict(person=person, revision=rev, plane=key, x_mm=plane['center'][0],
                       min_z_mm=z[0], max_z_mm=z[-1], peak_z_mm=z[i+1],
                       y_below_mm=round(y[i], 6), y_at_mm=round(y[i+1], 6), y_above_mm=round(y[i+2], 6),
                       signed_turn_deg=round(turn[i], 6), body_geometry_sha256=geo)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('revisions', nargs='+')
    args = p.parse_args()
    if any(not re.fullmatch(r'r[0-9]{2}', rev) for rev in args.revisions):
        p.error('supply revision IDs of the form rNN')
    rows = [row for person in ['M01', 'F01'] for rev in args.revisions for row in sample(person, rev)]
    output = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]), lineterminator='\n')
    output.writeheader()
    output.writerows(rows)
