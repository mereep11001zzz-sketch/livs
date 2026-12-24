"""Read the same axilla and garment landmarks on the combined R08 and R09 images.

Run from dv01 as python3 -B qa/recheck_edges_r09.py OUT. When an archival
manifest is still in progress, pass --cache BUILD to use the render sidecars.
"""
import argparse
import csv
from pathlib import Path

import numpy as np
from PIL import Image

from axilla_r08 import lines, read, require, digest
from verify_lighting import run as check_lights

QA = Path(__file__).resolve().parent


def regular(d, frame, view, cache):
    name = f'{frame}-{view}.png'
    with (d / 'renders.csv').open(encoding='utf-8', newline='') as fp:
        items = [row for row in csv.DictReader(fp) if row['file'] == name]
    if items:
        entry, = items
        path = d / 'renders' / name
    else:
        require(cache is not None, name)
        path = cache / d.name / d.parent.name / 'renders' / name
        entry = read(path.with_suffix('.json'))
    require(entry['study_sha256'] == digest(d / 'study.blend') and
            entry['camera_sha256'] == digest(d / 'cameras.json') and
            entry['png_sha256'] == digest(path), path)
    require(entry['person'] == d.parent.name and entry['revision'] == d.name and
            int(entry['frame']) == frame and entry['view'] == view and
            int(entry['samples']) == 48 and int(entry['n']) == read(d / 'cameras.json')[view]['n'], entry)
    return path


def hem(path, revision, frame):
    with Image.open(path) as im:
        require(im.mode == 'RGBA' and im.size == (880, 880), path)
        alpha = np.asarray(im)[:, :, 3]
    signature = digest(path)
    for threshold in (32, 128, 224):
        for first, last, side in ((225, 249, 'R'), (635, 659, 'L')):
            y, x = np.where(alpha[362:372, first:last+1] >= threshold)
            require(len(x) and len(np.unique(y)) == 10, path)
            outer = first + int(x.min() if side == 'R' else x.max())
            require(first < outer < last, path)
            yield [revision, frame, signature, side, threshold, first, last, 362, 371, outer]


def run(out, cache):
    axilla, openings = [], []
    for pid in ('M01', 'F01'):
        old, new = (QA.parent / pid / r for r in ('r08', 'r09'))
        require(digest(old / 'cameras.json') == digest(new / 'cameras.json'), pid)
        for d in (old, new):
            if pid == 'M01':
                require(len(list(check_lights(d, ('clothed',)))) == 4, d)
                axilla.extend(lines(regular(d, 2, 'shoulder_R', cache), d.name, 'saved'))
                axilla.extend(lines(d / 'relief' / 'clothed' / '2-shoulder_R.png', d.name, 'mirror'))
            else:
                cam = read(d / 'cameras.json')['pelvis']
                require(cam['projection'] == 'ORTHO' and cam['width_mm'] == 740.0, cam)
                for frame in (1, 2):
                    openings.extend(hem(regular(d, frame, 'pelvis', cache), d.name, frame))
    with (QA / 'axilla-probe-r08.csv').open(encoding='utf-8', newline='') as fp:
        reader = csv.reader(fp)
        header = next(reader)
        require([r for r in reader if r[0] == 'r08'] ==
                [list(map(str, r)) for r in axilla if r[0] == 'r08'], 'axilla baseline')
    out.mkdir(parents=True, exist_ok=True)
    with (out / 'axilla-probe-r09.csv').open('w', encoding='utf-8', newline='') as fp:
        writer = csv.writer(fp, lineterminator='\n')
        writer.writerow(header)
        writer.writerows(axilla)
    with (out / 'hem-probe-r09.csv').open('w', encoding='utf-8', newline='') as fp:
        writer = csv.writer(fp, lineterminator='\n')
        writer.writerow('revision frame png_sha256 side alpha_min x0 x1 y0 y1 outer_x'.split())
        writer.writerows(openings)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    parser.add_argument('--cache', type=Path, default=None)
    args = parser.parse_args()
    run(args.out, args.cache)
