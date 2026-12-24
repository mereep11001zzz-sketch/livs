"""Check the visible split at M01's right axilla. Optional argument: PD trial directory.

Run without PD for only the two archived reference frames. Output goes to stdout.
"""
import argparse
import csv
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

from initial_pair_r07 import digest, require

ARCHIVE = Path(__file__).resolve().parents[1] / 'M01' / 'r08'
CENTERS = [(385, 360), (405, 350), (425, 340)]


def read(p):
    return json.loads(p.read_text(encoding='utf-8'))


def lines(photo, stage, lamp):
    with Image.open(photo) as image:
        n = 704 if lamp == 'mirror' else 768
        require(image.mode == 'RGBA' and image.size == (n, n), photo)
        rgba = np.asarray(image)
    sig = digest(photo)
    for a, b in CENTERS:
        for radius in (3, 5, 7):
            samples = []
            for off in (-20, 0, 20, 40):
                x, y = round(a*n/768), round((b+off)*n/768)
                p = rgba[y-radius:y+radius+1, x-radius:x+radius+1]
                require(np.all(p[:, :, 3] == 255), (photo, x, y))
                samples.append(round(float(np.median(p[:, :, :3] @ [.2126, .7152, .0722])), 3))
            yield [stage, lamp, n, sig, a, b, round(a*n/768), round(b*n/768),
                   2*radius+1, *samples, round(samples[2]-samples[1], 3)]


def verify_trial(pd, key, camera):
    info = read(pd / 'views.json')
    view = info['views'][key]
    photo = pd / (key + '.png')
    require(info['design'] == 'PD' and view['camera'] == 'shoulder_R' and view['frame'] == 2
            and view['reflected_lamps'] == (key == 'reverseOpen') and not view['uniform']
            and digest(photo) == view['sha256'], key)
    require(all(camera[i] == view[i] for i in ('projection', 'shift', 'width_mm')), key)
    m = np.asarray(view['matrix_m'])
    axes = np.asarray(camera['uvw'])
    require(np.max(np.abs(m[:3, :3].T - axes)) < 1e-6, key)
    mid = 1000*m[:3, 3] - axes[-1]*camera['d_mm']
    require(np.max(np.abs(mid-camera['center_mm'])) < 0.001, key)
    return photo


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pd', type=Path, nargs='?')
    parser.add_argument('--renders', type=Path, default=ARCHIVE / 'renders')
    args = parser.parse_args()
    camera = read(ARCHIVE / 'cameras.json')['shoulder_R']
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow(('stage lamp n png_sha256 u768 v768 u v patch '
                  'above20 center below20 below40 return20').split())
    for lamp, key, folder in [('saved', 'open', args.renders),
                              ('mirror', 'reverseOpen', ARCHIVE / 'relief' / 'clothed')]:
        out.writerows(lines(folder / '2-shoulder_R.png', 'r08', lamp))
        if args.pd:
            out.writerows(lines(verify_trial(args.pd, key, camera), 'PD', lamp))


if __name__ == '__main__':
    main()
