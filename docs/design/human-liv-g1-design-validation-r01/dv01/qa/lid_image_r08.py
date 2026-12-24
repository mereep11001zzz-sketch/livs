"""Independent image checks for the DV01 r08 eyelid experiments. No model edits.

Run from dv01: python3 -B qa/lid_image_r08.py > lid-image.csv
"""
import csv
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

from initial_pair_r07 import digest, require

DV = Path(__file__).resolve().parents[1]
EYES = 'eyes'
FULL = ('eyes', 'eye_q', 'art_head')
PAIR = ('eyes', 'eye_q')
PLAN = {
    'test': {'rest': FULL, 'right': (EYES,), 'raised': FULL, 'partial25': (EYES,),
             'partial55': PAIR, 'partial90': PAIR, 'combined': (EYES,)},
    'rim': {'wider': FULL, 'rim55': PAIR, 'rim90': PAIR, 'rim98': PAIR},
}


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def pixels(path):
    with Image.open(path) as f:
        require(f.size == (704, 704) and f.mode == 'RGBA', path)
        return np.array(f, dtype=np.int16)


def series(pid, stage, metadata):
    root = DV / 'parts' / 'h02' / stage / pid
    folder = root / 'renders'
    log = read(folder / 'renders.json')
    model = read(root / 'check.json')
    proof = read(root / 'results.json')
    for file in ('aperture.csv', 'summary.csv', 'check.json', 'sections.npz', 'guides.csv'):
        require(digest(root / file) == proof['files'][file], file)
    require(log['audit_sha256'] == proof['files']['check.json'], root)
    for key, val in metadata.items():
        require(log[key] == val, (root, key))
    for key in ('person', 'revision', 'study_sha256'):
        require(proof[key] == metadata[key] == model[key], (root, key))
    require(log['cameras_sha256'] == model['cameras_sha256'] and
            model['all_layers_exact_after_reset'], root)
    reject = 'close_test' if stage == 'test' else 'rim100'
    require(model['cases'][reject]['audit']['problem_pairs'] > 0, reject)
    pairs = {(case, angle) for case, cameras in PLAN[stage].items() for angle in cameras}
    listed = {(r['case'], r['camera']): r for r in log['views']}
    require(set(listed) == pairs and len(listed) == len(log['views']), root)
    raw = {}
    for (case, angle), r in listed.items():
        item = model['cases'][case]
        path = folder / f'{case}-{angle}.png'
        require(not item['audit']['problem_pairs'] and r['file'] == path.name and
                r['geometry_sha256'] == item['geometry']['geometry_sha256'] and
                r['sha256'] == digest(path), path)
        lighting = ('mirror', 'uniform') if angle == 'eye_q' else ('saved', 'gray')
        require((r['mode'], r['layer']) == lighting, path)
        raw[case, angle] = pixels(path)
    with (root / 'aperture.csv').open(encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    with (root / 'summary.csv').open(encoding='utf-8', newline='') as f:
        summaries = {(x['case'], x['side']): x for x in csv.DictReader(f)}
    for side in 'RL':
        bad = summaries[reject, side]
        require(bad['status'] == 'reject-intersection' and not bad['max_opening_mm'], bad)
    return log, raw, rows, summaries


def eye_table(pid):
    home = DV / pid / 'r08'
    base = {'person': pid, 'revision': 'r08', 'frame': 1, 'n': 704, 'samples': 24, 'seed': 421,
            'study_sha256': digest(home / 'study.blend'), 'cameras_sha256': digest(home / 'cameras.json')}
    cam = read(home / 'cameras.json')[EYES]
    require(cam['uvw'] == [[-1, 0, 0], [0, 0, 1], [0, 1, 0]] and cam['shift'] == [0, 0]
            and cam['projection'] == 'ORTHO' and cam['width_mm'] == 158, pid)
    scale = base['n'] / cam['width_mm']
    controls = {}
    for stage in ('test', 'rim'):
        log, raw, samples, summaries = series(pid, stage, base)
        for key in ('lights', 'exposure', 'color_transform', 'look', 'blender'):
            require(log[key] == controls.setdefault(key, log[key]), (pid, key))
        if stage == 'test':
            for angle, path in [('art_head', 'finish/original-art_head.png'),
                                ('eye_q', 'relief/mirror/eye_q.png')]:
                require(np.array_equal(raw['rest', angle], pixels(home / path)), (pid, path))
            neutral = raw['rest', EYES]
            only_right = raw['right', EYES]
            require(np.array_equal(neutral[:, 352:], only_right[:, 352:]) and
                    not np.array_equal(neutral[:, :352], only_right[:, :352]), pid)
        for case in PLAN[stage]:
            img = raw[case, EYES]
            for side in 'RL':
                vals = [r for r in samples if r['case'] == case and r['side'] == side]
                summary = summaries[case, side]
                sweep = [r for r in vals if r['position'].isdecimal() and int(r['intervals'])]
                require(len(sweep) == int(summary['visible_stations']) and
                        summary['status'] == 'exposed', (pid, case, side))
                require(all(int(r['intervals']) == 1 for r in sweep), (pid, case, side))
                # First and last touched ray do not imply a fully lit pixel.
                widths = np.array([float(r['up_z_mm'])-float(r['low_z_mm']) for r in sweep])
                require(np.allclose(widths, [float(r['opening_mm']) for r in sweep], atol=1e-7, rtol=0)
                        and abs(widths.max()-float(summary['max_opening_mm'])) < 1e-7, case)
                largest = sweep[widths.argmax()]
                x = 352 - (float(largest['x_mm'])-cam['center_mm'][0])*scale
                z = (float(largest['up_z_mm'])+float(largest['low_z_mm']))/2
                y = 352 - (z-cam['center_mm'][2])*scale
                require((x < 352) == (side == 'R') and 0 < y < 704 and 0 < x < 704, side)
                band = slice(0, 352) if side == 'R' else slice(352, 704)
                delta = np.abs(img[:, band]-neutral[:, band]).max(axis=-1)
                # Fixed patches of saved monochrome lighting, not material or geometry labels.
                u, v, w, h = (205, 320, 60, 10) if pid == 'M01' else (116, 319, 40, 60)
                if side == 'L':
                    u = 704 - u - w
                patch = img[v:v+h, u:u+w]
                require(np.all(patch[:, :, 3] == 255), (case, side))
                shade = patch[:, :, :3] @ np.array([.2126, .7152, .0722])
                yield [pid, stage, case, side, len(sweep), int((widths * scale < 1).sum()),
                       round(widths.max(), 6), round(widths.max()*scale, 4),
                       round(x, 3), round(y, 3), int(delta.max()), int((delta > 8).sum()),
                       u, v, w, h, *(int((shade < k).sum()) for k in (80, 100, 120))]


def main():
    out = [row for person in ('M01', 'F01') for row in eye_table(person)]
    require(len(out) == 44, len(out))
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(('person stage case side visible_samples subpixel_samples max_open_mm max_open_px '
                     'max_center_u max_center_v max_channel_delta changed_over_8 '
                     'u v w h dark_under_80 dark_under_100 dark_under_120').split())
    writer.writerows(out)


if __name__ == '__main__':
    main()
