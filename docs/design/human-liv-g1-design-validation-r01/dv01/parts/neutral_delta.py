"""Measure the transfer to the next neutral surface. No blink motion is transferred.

Run after parts/eye_sections.py on the original study and the later revision.
The grid and the independently extracted eye curves must coincide.
"""
import argparse
import csv
from pathlib import Path

import numpy as np

from eye_sections import DV, STATIONS, opening, unpack, readj, digest, table, json_save
from lid_contact import fold


def rows(p, rev):
    with p.open() as f:
        return [r for r in csv.DictReader(f) if r['revision'] == rev]


def bundle(base, person, rev, refs):
    index = base / (person + '-index.json')
    contents = readj(index)
    sample, = [r for r in contents['samples'] if r['revision'] == rev]
    archive = base / sample['file']
    sweep = base / (person + '-sweep.csv')
    exposure = base / (person + '-exposure.csv')
    for p in (index, archive, sweep, exposure):
        refs[str(p.relative_to(DV))] = digest(p)
    assert sample['person'] == person and sample['sha256'] == digest(archive)
    meta = readj(DV/person/rev/'readback.json')
    assert sample['study'] == meta['blend_sha256']
    assert sample['cameras'] == meta['cameras_sha256']
    for part, h in sample['geometry'].items():
        assert meta['frames']['1'][part]['geometry_sha256'] == h
    return sample, archive, rows(sweep, rev), rows(exposure, rev), contents['step_mm']


def pair(person, root, target, refs):
    a, file_a, s, ea, step = bundle(root, person, 'r08', refs)
    b, file_b, t, eb, step_b = bundle(root/target, person, target, refs)
    assert a['guide_sha256'] == b['guide_sha256'] and a['cameras'] == b['cameras']
    assert a['geometry']['Body'] != b['geometry']['Body']
    assert len(s) == len(t) and step == step_b == 0.25
    for x, y in zip(s, t):
        assert all(x[k] == y[k] for k in ('side','position','x_mm','fraction','intervals'))
        assert x['intervals'] in ('0','1')
    out = []
    creases = []
    with np.load(file_a, allow_pickle=False) as q, np.load(file_b, allow_pickle=False) as r:
        for side in ('R', 'L'):
            assert a['geometry']['Eye.'+side] == b['geometry']['Eye.'+side]
            pairs = [(x,y) for x,y in zip(s,t) if x['side'] == side]
            d = np.array([float(y['opening_mm']) - float(x['opening_mm']) for x,y in pairs])
            index = np.argmax(np.abs(d))
            key = dict(person=person, side=side)
            first, = [x for x in ea if x['side'] == side]
            last, = [x for x in eb if x['side'] == side]
            item = dict(**key, samples=len(d), changed=int(np.count_nonzero(d)),
                        max_abs_delta_mm=abs(d[index]), signed_peak_mm=d[index],
                        at_x_mm=pairs[index][0]['x_mm'] if d[index] else '')
            for k in ['sampled_span_x_mm','max_opening_mm','sampled_visible_area_mm2']:
                item['old_'+k] = float(first[k])
                item['new_'+k] = float(last[k])
                item['delta_'+k] = float(last[k])-float(first[k])
            out.append(item)
            print(person, side, len(d), item['changed'], round(abs(d[index]),6),
                  round(item['delta_sampled_visible_area_mm2'],6))
            for station, u in STATIONS:
                k = side+'_'+station
                assert np.array_equal(q[k+'_Eye'],r[k+'_Eye'],equal_nan=True)
                old, new = [], []
                for data, dst in ((q,old),(r,new)):
                    body = unpack(data,k+'_Body')
                    eye = unpack(data,k+'_Eye')
                    (lo,hi), = opening(body,eye)
                    proposal = fold(body,hi)
                    assert proposal and proposal['observed_crease_width_mm'] == ''
                    assert proposal['surface_arc_mm'] >= proposal['chord_mm'] >= abs(proposal['projected_delta_z_mm'])
                    dst.append(dict(opening_mm=hi-lo, **proposal))
                changes = {'delta_'+f: new[0][f]-old[0][f] for f in
                           ('opening_mm','projected_delta_z_mm','surface_arc_mm','chord_mm')}
                creases.append(dict(**key, station=station, fraction=u, **new[0], **changes))
    return out, creases


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=DV/'parts/h02')
    args=p.parse_args()
    root=args.root.resolve()
    refs={}
    rows_a=[]
    rows_b=[]
    for person in ('M01','F01'):
        data, proposals=pair(person,root,'r09',refs)
        rows_a.extend(data)
        rows_b.extend(proposals)
    assert len(rows_a)==4 and len(rows_b)==12
    dst=root/'r09'
    table(dst/'exposure-delta.csv',rows_a)
    table(dst/'fold-candidates.csv',rows_b)
    json_save(dst/'delta-index.json',dict(inputs=refs, revisions=['r08','r09'],
        files={f:digest(dst/f) for f in ('exposure-delta.csv','fold-candidates.csv')},
        sweeps=sum(r['samples'] for r in rows_a), changed=sum(r['changed'] for r in rows_a),
        same_eye_geometry=True, same_guide=True, same_x=True, matched_interval_counts=True,
        scope='Standing neutral. No motion, blink or visible fold approval.'))


if __name__ == '__main__':
    main()
