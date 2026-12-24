"""Archive the r08/r09 same-camera comparisons with direct links.

Run from dv01: python3 -B qa/paired_views_r09.py OUT
The Markdown paths are relative to dv01/qa. Existing r08 files are read only.
"""
import argparse
import csv
from pathlib import Path

from paired_views_r08 import ROOT, SERIES, PEOPLE, pairs, label, require, read


def collect():
    with (ROOT / 'qa' / 'paired-views-r08.csv').open(encoding='utf-8', newline='') as f:
        previous = {(r['person'], r['file']): r for r in csv.DictReader(f)}
    results = []
    for pid in PEOPLE:
        for row in pairs(pid, 'r08', 'r09'):
            baseline = previous.pop((pid, row['file']))
            require(baseline['latest_png_sha256'] == row['previous_png_sha256'] and
                    baseline['camera_sha256'] == row['camera_sha256'], baseline)
            results.append(row)
    require(not previous and len(results) == 230, 'incomplete pairs')
    return results


def export(rows, dest):
    dest.mkdir(exist_ok=True, parents=True)
    with (dest / 'paired-views-r09.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    lines = ['# DV01　第8稿と第9稿の同じ画角', '',
             '同じ人物の前後を r08 ・ r09 の順で開く。1 は立位、2 は腕を広げた姿勢。'
             'R・L は本人の右・左。通常撮影各90対に、照明・撮影範囲などの補助を加えて230対。'
             '黒い切断部分は手前の体を除いた表示。白黒の窓は頭頸の表示範囲。', '',
             '[撮影条件](../CONTRACT.md)・[画像ハッシュと画素の記録](paired-views-r09.csv)'
             '・[前稿とその前の比較](paired-views-r08.md)', '']
    cameras = {pid: read(ROOT / pid / 'r09' / 'cameras.json') for pid in PEOPLE}
    names = sorted({r['file'] for r in rows})
    lookup = {(r['person'], r['file']) for r in rows}
    require(len(lookup) == 230 and {label(n)[0] for n in names} == set(SERIES), 'camera set')
    for section, title in SERIES.items():
        lines.extend(['## ' + title, '', '|画像名|部位|M01|F01|', '|---|---|---|---|'])
        for filename in names:
            prefix, view = label(filename)
            if section != prefix:
                continue
            item = [f'`{Path(filename).stem}`', cameras['M01'][view]['title']]
            for pid in PEOPLE:
                require(cameras[pid][view]['title'] == item[1], (pid, view))
                if (pid, filename) in lookup:
                    item.append(' ・ '.join(f'[{v}](../{pid}/{v}/{filename})' for v in ('r08', 'r09')))
                else:
                    require(pid == 'F01' and section == 'arms', filename)
                    item.append('標準の余白を確認')
            lines.append('|' + '|'.join(item) + '|')
        lines.append('')
    (dest / 'paired-views-r09.md').write_text('\n'.join(lines), encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    export(collect(), args.destination)
