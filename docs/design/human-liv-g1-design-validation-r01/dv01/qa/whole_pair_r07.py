"""Extend the initial r06/r07 camera audit to all 90 views and supplements.

Run at dv01 with python3 -B qa/whole_pair_r07.py > "$WORK/whole-pair-r06-r07.csv"
"""
import csv
import json
import sys

import numpy as np
from PIL import Image

from initial_pair_r07 import KEYS, VERSIONS, inventory, digest, require


def index(person, version):
    root, camera_sha, _ = inventory(person, version)
    study_sha = digest(root / 'study.blend')
    spec = json.loads((root / 'cameras.json').read_text())
    files = {}

    def add(folder, name, sha):
        key = folder + '/' + name
        path = root / key
        require(key not in files and path.name == name and digest(path) == sha, path)
        files[key] = path

    def extra(folder, name):
        src = root / folder / name
        d = json.loads(src.read_text())
        require(d['study_sha256'] == study_sha and d['cameras_sha256'] == camera_sha, src)
        return d

    with (root / 'renders.csv').open(encoding='utf-8', newline='') as f:
        for r in csv.DictReader(f):
            frame, view = int(r['frame']), r['view']
            require(r['person'] == person and r['revision'] == version and
                    r['study_sha256'] == study_sha and r['camera_sha256'] == camera_sha and
                    frame in spec[view]['frames'] and r['samples'] == '48' and
                    int(r['n']) == spec[view]['n'] and r['file'] == f'{frame}-{view}.png', r)
            add('renders', r['file'], r['png_sha256'])
    require(len(files) == 90, root)
    for key, item in extra('window', 'window.json')['masks'].items():
        add('window', key + '.png', item['mask_sha256'])
    for key, item in extra('underside', 'lighting.json')['renders'].items():
        add('underside', key, item['sha256'])
    arms = extra('arms', 'margins.json')['measurements']
    if person == 'M01':
        for key, item in arms.items():
            add('arms', '2-' + key + '.png', item['png_sha256'])
    for folder, n in [('renders', 90), ('window', 2), ('underside', 5),
                      ('arms', 4 if person == 'M01' else 0)]:
        saved = {str(f.relative_to(root)) for f in (root / folder).glob('*.png')}
        require(len(saved) == n and saved == {k for k in files if k.startswith(folder + '/')}, folder)
    return camera_sha, files


def load(path):
    with Image.open(path) as img:
        require(img.width == img.height and img.format == 'PNG', path)
        return np.asarray(img.convert('RGBA')), np.asarray(img.convert('L'), dtype=np.int16)


def bounds(mark):
    y, x = np.nonzero(mark)
    if not len(x):
        return ''
    return ' '.join(map(str, (x.min(), y.min(), x.max(), y.max())))


def compare(person):
    (c, old), (d, new) = (index(person, r) for r in VERSIONS)
    require(c == d and old.keys() == new.keys(), person)
    initial = {f'renders/1-{key}.png' for key in KEYS}
    for key in sorted(old):
        a, ga = load(old[key])
        b, gb = load(new[key])
        require(a.shape == b.shape, key)
        common = (a[:, :, 3] == 255) & (b[:, :, 3] == 255)
        counts = [np.count_nonzero((a[:, :, 3] >= t) != (b[:, :, 3] >= t)) for t in (32, 128, 224)]
        mask = (a[:, :, 3] >= 128) != (b[:, :, 3] >= 128)
        luma = abs(ga-gb)
        mark = common & (luma > 8)
        yield [person, key, 'initial' if key in initial else 'extra', len(a),
               int(np.array_equal(a, b)), np.count_nonzero(a[:, :, 3] != b[:, :, 3]),
               *counts, np.count_nonzero(common), int(luma[common].max()), bounds(mask),
               np.count_nonzero(mark), bounds(mark)]


if __name__ == '__main__':
    rows = [row for name in ('M01', 'F01') for row in compare(name)]
    w = csv.writer(sys.stdout, lineterminator='\n')
    w.writerow(['person', 'file', 'subset', 'n', 'rgba_identical', 'alpha_changes',
                'mask_changes_32', 'mask_changes_128', 'mask_changes_224',
                'opaque_in_both', 'max_absolute_luma_change_on_opaque',
                'mask128_xyxy', 'opaque_luma_change_over8', 'opaque_luma_over8_xyxy'])
    w.writerows(rows)
