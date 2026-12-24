"""共通撮影した 1000 px の両版と原画で、瞳下の明度の位置と読取点を照合。"""
from pathlib import Path
from hashlib import sha256
import csv
import json
import sys
from statistics import median, mean
from math import sqrt

import numpy as np
from PIL import Image
from orbit_lightness import CROP, scan


def stamp(path):
    return sha256(path.read_bytes()).hexdigest()


def evaluate(path, reference):
    bands = {}
    for i in (0, -1, 1):
        values = scan(path, reference, i)
        bands[str(i)] = {
            key: {
                k: item[k] for k in ('columns', 'min_row_169_177', 'early_minus_late_Lstar')
            } for key, item in values.items() if key in ('106', '188')
        }
    result = {'sha256': stamp(path), 'eye_bands': bands}
    if reference:
        assert result['sha256'] == CROP
        return result
    with Image.open(path) as img:
        assert img.size == (1000, 1000)
        luma = np.asarray(img.convert('L'))
    rows = (528, 532, 536, 540)
    result['front_luma_8bit_x386_404'] = {
        str(r): int(np.median(luma[r - 1:r + 2, 386:405])) for r in rows
    }
    return result


def compare(art, home, out):
    home = Path(home)
    records = {'original': evaluate(Path(art), True)}
    coordinates = None
    settings = None
    for version in ('r06', 'r07'):
        folder = home / version
        record = evaluate(folder / 'renders' / '1-art_head.png', False)
        f = folder / 'comparison' / 'face.csv'
        report = json.loads((f.parent / 'face-summary.json').read_text())
        assert report['render_sha256'] == record['sha256']
        assert report['person'] == 'M01' and report['revision'] == version
        record['camera_sha256'] = stamp(folder / 'cameras.json')
        record['face_csv_sha256'] = stamp(f)
        with f.open(encoding='utf-8', newline='') as source:
            rows = list(csv.DictReader(source))
        projection = {r['feature']: [r['design_u'], r['design_v']] for r in rows}
        if coordinates is not None:
            assert projection == coordinates
            assert settings == record['camera_sha256']
        coordinates = projection
        settings = record['camera_sha256']
        for group in ('all', 'eye'):
            selected = [r for r in rows if r['status'] == 'compared'
                        and (group == 'all' or group == r['group'])]
            measured = [float(r['distance_px']) for r in selected]
            values = report['groups'][group]
            assert len(measured) == values['count']
            assert all(r['within_read_interval'] == 'True' for r in selected)
            assert values['within_interval'] == len(measured)
            assert abs(median(measured) - values['median_px']) <= .00051
            assert abs(max(measured) - values['max_px']) <= .00051
            assert abs(sqrt(mean(d*d for d in measured)) - values['rmse_px']) <= .00051
            record[group] = values
        records[version] = record
    records['design_uv_columns_identical'] = True
    Path(out).write_text(json.dumps(records, indent=2, allow_nan=False) + '\n', encoding='utf-8')


if __name__ == '__main__':
    compare(*sys.argv[1:])
