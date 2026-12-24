"""Read the recorded neutral images at eye-r08/rays.csv locations, without rendering.

Images are checked against camera and study manifests. A 3x3 median is a local
description of display luminance and never a threshold for a visible artifact.
"""
from argparse import ArgumentParser
from csv import DictReader
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

from PIL import Image

QA = Path(__file__).resolve().parent
ROOT = QA.parent
VIEWS = {'art_head': ('regular', 'saved', 'mirror'),
         'eyes': ('regular',),
         'head_q35': ('regular', 'saved', 'mirror', 'field'),
         'eye_q': ('saved', 'mirror', 'field')}


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def digest(path):
    with path.open('rb') as f:
        return sha256(f.read()).hexdigest()


def checked(path, signature, n):
    assert digest(path) == signature, path
    with Image.open(path) as im:
        assert im.mode == 'RGBA' and im.size == (n, n)
        return im.copy()


def inventory(cache, person, revision, view, mode, study, cameras, expected):
    base = ROOT / person / revision
    if mode == 'regular':
        name = '1-' + view + '.png'
        with (base / 'renders.csv').open(encoding='utf-8', newline='') as f:
            entries = [r for r in DictReader(f) if r['file'] == name]
        if entries:
            obj, = entries
            path = base / 'renders' / name
        else:
            path = cache / revision / person / 'renders' / name
            obj = read(path.with_suffix('.json'))
        assert obj['study_sha256'] == study and obj['camera_sha256'] == cameras
        assert obj['person'] == person and obj['revision'] == revision
        assert int(obj['n']) == expected and int(obj['frame']) == 1
        assert obj['view'] == view and int(obj['samples']) == 48
        return checked(path, obj['png_sha256'], expected), obj['png_sha256']
    folder = base / 'relief' / mode
    info = read(folder / ('fields.json' if mode == 'field' else 'uniform.json'))
    assert info['study_sha256'] == study and info['cameras_sha256'] == cameras
    assert info['person'] == person and info['revision'] == revision
    if mode == 'field':
        key = '1-' + view
        name = key + '-bend.png'
        signature = info['images'][key][name]
        return checked(folder / name, signature, 640), signature
    entry = info['views'][view]
    assert entry['frame'] == 1 and entry['camera'] == view
    assert info['samples'] == 24 and entry['n'] == 704
    return checked(folder / entry['filename'], entry['sha256'], 704), entry['sha256']


def run(cache, rays):
    with rays.open(encoding='utf-8', newline='') as f:
        rows = list(DictReader(f))
    for person in ('F01', 'M01'):
        for revision in ('r07', 'r08'):
            base = ROOT / person / revision
            study, cameras = [digest(base / name) for name in ('study.blend', 'cameras.json')]
            specs = read(base / 'cameras.json')
            for view, modes in VIEWS.items():
                candidates = [r for r in rows if (r['person'], r['revision'], r['camera']) ==
                              (person, revision, view) and r['middle_covered_mm'] != 'out']
                for mode in modes:
                    expected = specs[view]['n']
                    im, signature = inventory(cache, person, revision, view, mode, study, cameras, expected)
                    n = im.width
                    luma = im.convert('L')
                    for r in candidates:
                        assert int(r['n']) == expected and float(r['middle_covered_mm']) <= 1.e-6
                        x, y = [int((float(r[k]) + .5) * n / expected) for k in ('x_px', 'y_px')]
                        assert 1 <= x < n-1 and 1 <= y < n-1
                        pos = [(x+i, y+j) for j in (-1, 0, 1) for i in (-1, 0, 1)]
                        opaque = sum(im.getpixel(p)[3] == 255 for p in pos)
                        # Invalid support is kept in the report but not measured.
                        # A nearby 3x3 may sample a different part of a steep rim.
                        shifts = []
                        if mode != 'field' and opaque == 9:
                            for dy in (-1, 0, 1):
                                for dx in (-1, 0, 1):
                                    q = [(u+dx, v+dy) for u, v in pos]
                                    if all(im.getpixel(t)[3] == 255 for t in q):
                                        shifts.append(median(luma.getpixel(t) for t in q))
                        field = mode == 'field'
                        unknown = [im.getpixel(p)[:3] == (161, 171, 171) for p in pos]
                        values = [luma.getpixel(p) for p in pos]
                        yield dict(person=person, revision=revision, view=view, mode=mode,
                                   probe=r['probe'], n=n, column=x, row=y,
                                   opaque_of_9=opaque,
                                   L_min='' if not shifts else min(values),
                                   L_median='' if not shifts else median(values),
                                   L_max='' if not shifts else max(values),
                                   L_shift_min=min(shifts) if len(shifts) == 9 else '',
                                   L_shift_max=max(shifts) if len(shifts) == 9 else '',
                                   bend_center_excluded=int(unknown[4]) if field and opaque == 9 else '',
                                   bend_excluded_of_9=sum(unknown) if field and opaque == 9 else '',
                                   png_sha256=signature)


if __name__ == '__main__':
    from csv import DictWriter
    p = ArgumentParser(description=__doc__)
    p.add_argument('cache', type=Path, help='build root, if regular images are not archived yet')
    p.add_argument('output', type=Path)
    p.add_argument('--rays', type=Path, default=QA / 'eye-r08' / 'rays.csv')
    args = p.parse_args()
    records = list(run(args.cache, args.rays))
    with args.output.open('w', encoding='utf-8', newline='') as f:
        writer = DictWriter(f, fieldnames=list(records[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)
