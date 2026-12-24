"""Read-only pairs from fully archived R07/R08 study images, including light variants.
Usage from dv01: python3 -B qa/paired_views_r08.py <report-folder>
"""
from pathlib import Path
import argparse
import csv
import json
import numpy as np

from initial_pair_r07 import digest, require
from whole_pair_r07 import index, bounds, load
from verify_lighting import run as lights, MODES

ROOT = Path(__file__).resolve().parents[1]
PEOPLE = ('M01', 'F01')
SERIES = {'renders': '通常撮影', 'relief/saved': '頭部単一材　保存した光',
          'relief/mirror': '頭部単一材　反転光', 'relief/clothed': '下着着用　反転光',
          'underside': '下面の補助照明', 'window': '高さで区切った表示範囲', 'arms': '男性の腕　広い画角'}


def read(file):
    return json.loads(file.read_text(encoding='utf-8'))


def items(person, revision):
    home = ROOT / person / revision
    camera_hash, files = index(person, revision)
    cameras = read(home / 'cameras.json')
    required = {f'renders/{frame}-{key}.png' for key, cam in cameras.items() for frame in cam['frames']}
    require(len(required) == 90 and required == {k for k in files if k.startswith('renders/')}, home)
    variants = list(lights(home, MODES))
    require(len(variants) == 16, home)
    for record in variants:
        prefix = '' if record['frame'] == 1 else '2-'
        key = f"relief/{record['mode']}/{prefix}{record['view']}.png"
        require(key not in files, key)
        files[key] = home / key
    require(len(files) == (117 if person == 'M01' else 113), home)
    return camera_hash, files


def compare(previous, latest):
    a, la = load(previous)
    b, lb = load(latest)
    require(a.shape == b.shape, previous)
    both = (a[..., 3] == 255) & (b[..., 3] == 255)
    require(both.any(), previous)
    delta = np.abs(la-lb)
    bright = both & (delta > 8)
    row = dict(n=len(a), rgba_identical=int(np.array_equal(a, b)),
               alpha_changes=int(np.count_nonzero(a[..., 3] != b[..., 3])),
               opaque_in_both=int(both.sum()), max_absolute_luma_change_on_opaque=int(delta[both].max()),
               opaque_luma_change_over8=int(bright.sum()), opaque_luma_over8_xyxy=bounds(bright))
    for level in (32, 128, 224):
        changed = (a[..., 3] >= level) != (b[..., 3] >= level)
        row[f'mask_changes_{level}'] = int(changed.sum())
        if level == 128:
            row['mask128_xyxy'] = bounds(changed)
    return row


def pairs(person, one, two):
    (ca, old), (cb, new) = (items(person, rev) for rev in (one, two))
    require(ca == cb and old.keys() == new.keys(), person)
    for name in sorted(old):
        a, b = old[name], new[name]
        yield dict(person=person, file=name, **compare(a, b),
                   camera_sha256=ca, previous_png_sha256=digest(a), latest_png_sha256=digest(b))


def label(name):
    prefix, _, filename = name.rpartition('/')
    key = filename[:-4]
    if len(key) > 2 and key[:2] in ('1-', '2-'):
        key = key[2:]
    return prefix, key


def export(rows, destination):
    pictures = read(ROOT / 'M01' / 'r08' / 'cameras.json')
    lines = ['# DV01　第7稿と第8稿の同じ画角を開く', '',
             '各セルは保存した画像。左が第7稿、右が第8稿。1 は立位、2 は腕を広げた姿勢。'
             'R・L は本人の右・左。頭部の上下斜めの表示範囲は白黒の窓。'
             '首や足首の黒い切断部は実際の穴の判定には用いない。', '',
             '[画素の比較](paired-views-r08.csv) と [撮影条件](../CONTRACT.md) を併読する。']
    lookup = {(r['person'], r['file']) for r in rows}
    require(len(lookup) == len(rows) == 230, 'pair count')
    names = sorted({k for _, k in lookup})
    require({label(name)[0] for name in names} == set(SERIES), 'folder selection')
    for folder, title in SERIES.items():
        subset = [k for k in names if label(k)[0] == folder]
        lines.extend(['', f'## {title}', '', '|画像名|部位|M01|F01|', '|---|---|---|---|'])
        for name in subset:
            key = label(name)[1]
            row = ['`'+Path(name).stem+'`', pictures[key]['title']]
            for who in PEOPLE:
                if (who, name) in lookup:
                    row.append(' ・ '.join(f'[{rev}](../{who}/{rev}/{name})' for rev in ('r07', 'r08')))
                else:
                    require(folder == 'arms' and who == 'F01', name)
                    row.append('余白のみ確認')
            lines.append('|'+'|'.join(row)+'|')
    destination.mkdir(parents=True, exist_ok=True)
    with (destination/'paired-views-r08.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=tuple(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    (destination/'paired-views-r08.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('destination', type=Path)
    args = ap.parse_args()
    export([r for who in PEOPLE for r in pairs(who, 'r07', 'r08')], args.destination)
