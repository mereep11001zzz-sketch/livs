"""Repeat the r08 local display checks, retaining hidden and off-screen cases.

Read PNGs and images at registered probes only. An absent row, a hidden ray or
partial pixel coverage is never a zero measurement. Run after the archive is complete.
"""
import argparse
import csv
from pathlib import Path
from statistics import median

from canthus_pixels import VIEWS, ROOT, digest, read, inventory
from initial_pair_r07 import require

CAMS = {**VIEWS, 'head_high': ('regular',), 'head_low': ('regular',)}


def sample_luma(image, luma, ray, is_field):
    n = image.width
    size = int(ray['n'])
    row = dict(n=n, state='out', u='', v='', opaque9='', median3='', shift_min='',
               shift_max='', bend_excluded9='')
    depth = ray['middle_covered_mm']
    if depth == 'out':
        return row
    u, v = [int((float(ray[k])+.5)*n/size) for k in ('x_px', 'y_px')]
    row.update(u=u, v=v)
    if float(depth) > 1e-6:
        row['state'] = 'covered'
        return row
    if min(u, v) < 2 or max(u, v) >= n-2:
        row['state'] = 'border'
        return row
    around = [(u+i, v+j) for i in (-1, 0, 1) for j in (-1, 0, 1)]
    count = sum(image.getpixel(p)[3] == 255 for p in around)
    row.update(state='partial' if count < 9 else 'visible', opaque9=count)
    if count < 9:
        return row
    if is_field:
        row['bend_excluded9'] = sum(image.getpixel(p)[:3] == (161, 171, 171) for p in around)
        return row
    row['median3'] = median(luma.getpixel(p) for p in around)
    shifted = []
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            q = [(x+dx, y+dy) for x, y in around]
            if all(image.getpixel(p)[3] == 255 for p in q):
                shifted.append(median(luma.getpixel(p) for p in q))
    if len(shifted) == 9:
        row.update(shift_min=min(shifted), shift_max=max(shifted))
    return row


def run(pid, cache, source, cameras=CAMS):
    with (source / f'{pid}-rays.csv').open(encoding='utf-8', newline='') as f:
        rays = list(csv.DictReader(f))
    for rev in ('r08', 'r09'):
        folder = ROOT / pid / rev
        study, spec = [digest(folder / name) for name in ('study.blend', 'cameras.json')]
        settings = read(folder / 'cameras.json')
        for camera, modes in cameras.items():
            size = settings[camera]['n']
            chosen = [r for r in rays if r['revision']==rev and r['camera']==camera]
            require(chosen and len({r['probe'] for r in chosen}) == len(chosen), camera)
            for mode in modes:
                image, sig = inventory(cache, pid, rev, camera, mode, study, spec, size)
                luma = image.convert('L')
                for r in chosen:
                    require(r['person'] == pid and int(r['n']) == size, r)
                    yield dict(person=pid, revision=rev, camera=camera, mode=mode, probe=r['probe'],
                               **sample_luma(image, luma, r, mode == 'field'), png_sha256=sig)


def save(rows, dest):
    with dest.open('w', encoding='utf-8', newline='') as f:
        out = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        out.writeheader()
        out.writerows(rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache', type=Path)
    parser.add_argument('measurements', type=Path)
    args = parser.parse_args()
    for who in ('M01', 'F01'):
        data = list(run(who, args.cache, args.measurements))
        save(data, args.measurements / f'{who}-pixels.csv')
