"""Assemble a self-contained, read-only viewer of actual plane cuts. No geometry fitting."""
from __future__ import annotations
import argparse
import base64
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image

PUB = Path(__file__).resolve().parent
DV = PUB.parent


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def rows(path):
    with path.open(encoding='utf-8') as f:
        return list(csv.DictReader(f))


def enc(data):
    return base64.b64encode(data).decode('ascii')


def front(path, frame):
    key = f'{frame}-body_front.png'
    p = path / 'renders' / key
    rr = next(r for r in rows(path / 'renders.csv') if key in r.values())
    assert sha(p) in rr.values()
    im = Image.open(p).convert('RGBA')
    assert im.width == im.height
    im = im.resize((520, 520), Image.Resampling.LANCZOS)
    c = Image.new('RGB', im.size, '#f5f5f0')
    c.paste(im, mask=im.getchannel('A'))
    c = c.crop((80, 0, 440, 520))
    stream = io.BytesIO()
    c.save(stream, 'JPEG', quality=92, subsampling=0)
    return enc(stream.getvalue())


def collect(revisions):
    raw = bytearray()
    book = {}
    cp = {}
    nc = np0 = 0

    def register(data):
        nonlocal np0
        at = len(raw) // 4
        assert data.dtype == np.dtype('<f4') and data.shape[1] == 2
        raw.extend(data.tobytes(order='C'))
        np0 += len(data)
        return [at, len(data)]

    for pid in ('M01', 'F01'):
        for rev in revisions:
            root = DV / pid / rev
            dim = load(root / 'measure/dimensions.json')
            assert sha(root / 'study.blend') == dim['study_sha256']
            if (root / 'internal/cp-index.csv').exists():
                for r in rows(root / 'internal/cp-index.csv'):
                    for name in r['planes'].split():
                        cp.setdefault(name, {})[r['id']] = {k: r[k] for k in (
                            'region', 'measured_or_proposed', 'not_verified')}
            for frame in (1, 2):
                prefix = root / f'measure/sections-{frame}'
                index = load(prefix.with_suffix('.json'))
                assert dim['frames'][str(frame)]['body_sha256'] == index['body_geometry_sha256']
                by_curve = {r['curve']: r for r in rows(prefix.with_suffix('.csv'))}
                planes = {}
                with np.load(prefix.with_suffix('.npz'), allow_pickle=False) as loops:
                    assert set(loops.files) == set(by_curve)
                    for p in index['planes']:
                        planes[p['id']] = p
                        p['curves'] = []
                        for i in range(p['loops']):
                            label = p['id'] + '__' + str(i)
                            r, xy = by_curve[label], loops[label]
                            sz = [float(r[key]) for key in ('width_u_mm', 'depth_v_mm', 'perimeter_mm',
                                                          'signed_area_mm2', 'min_u_mm', 'max_u_mm',
                                                          'min_v_mm', 'max_v_mm')]
                            assert len(xy) == int(r['points']) and np.isfinite(xy).all()
                            assert np.max(abs(np.ptp(xy.astype(float), axis=0) - sz[:2])) < .0003
                            p['curves'].append(dict(pos=register(xy), d=sz, role=r['role']))
                            nc += 1
                if frame == 1 and (root / 'internal/eye-sections.npz').exists():
                    with np.load(root / 'internal/eye-sections.npz', allow_pickle=False) as eyes:
                        for side in ('R', 'L'):
                            tag = side + '_pupil'
                            rec = next(r for r in rows(root / 'internal/eye-sections.csv') if r['id'] == tag)
                            p = planes['S_eye_' + side]
                            assert rec['plane_uv'] == 'YZ' and abs(float(rec['mm']) - p['center'][0]) < .002
                            assert p['u'] == [0, 1, 0] and p['v'] == [0, 0, 1]
                            p['eye'] = [register(eyes[tag + '__' + str(i)].astype('<f4'))
                                        for i in range(int(rec['loops']))]
                checks = rows(root / f'measure/placement-{frame}.csv')
                for r in checks:
                    planes[r['id']].setdefault('bands', []).append(
                        [float(r[k]) for k in ('delta_mm', 'width_mm', 'depth_mm', 'perimeter_mm', 'loops')])
                book[pid + rev + str(frame)] = dict(planes=planes, h=1800 if pid == 'M01' else 1700,
                                                   pic=front(root, frame), sha=dim['study_sha256'],
                                                   geom=index['body_geometry_sha256'])
    package = dict(editions=revisions, book=book, cp=cp, count=nc, points=np0,
                   digest=hashlib.sha256(raw).hexdigest())
    return package, raw


def assemble(out, revs):
    book, raw = collect(revs)
    compressed = gzip.compress(raw, compresslevel=6, mtime=0)
    assert gzip.decompress(compressed) == raw
    data = json.dumps(book, separators=(',', ':'), ensure_ascii=False).replace('</', '<\\/')
    html = (PUB / 'viewer.html').read_text(encoding='utf-8')
    html = html.replace('/*STYLE*/', (PUB / 'viewer.css').read_text(encoding='utf-8'))
    html = html.replace('/*APP*/', (PUB / 'viewer.js').read_text(encoding='utf-8'))
    html = html.replace('/*BOOK*/', data).replace('/*RAW*/', enc(compressed))
    out.parent.mkdir(exist_ok=True, parents=True)
    out.write_text(html, encoding='utf-8')
    print(out.name, out.stat().st_size, 'bytes', book['count'], 'body loops,',
          book['points'], 'points incl. eyes, raw SHA-256', book['digest'])


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('output', type=Path)
    ap.add_argument('--revisions', nargs='+', default=['r01', 'r02', 'r03'])
    a = ap.parse_args()
    assemble(a.output, a.revisions)
