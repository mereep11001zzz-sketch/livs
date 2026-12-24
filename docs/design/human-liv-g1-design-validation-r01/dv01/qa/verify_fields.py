"""Independent controls and file checks for the DV01 projected relief.

From dv01 use python3 -B qa/verify_fields.py r02 r03 r04 > /tmp/fields.json
Requires g++ and the same NumPy and Pillow dependencies as normal_field.py.
"""
import argparse
import csv
import json
from pathlib import Path
import re
import sys
import tempfile

import numpy as np
from PIL import Image

DV = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DV / 'shared'))
import normal_field as nf


def analytical(kernel):
    # A tilted quadratic with a mixed term. Compare against the closed-form
    # mean curvature of its graph rather than a second raster derivative.
    n, step = 129, .25
    x, y = np.meshgrid(np.arange(n)-n//2, n//2-np.arange(n))
    x, y = x*step, y*step
    cases = {}
    for label, a, b, c in [('bowl', .039, .011, .023), ('dome', -.039, -.011, -.023),
                           ('saddle', .043, -.012, -.039)]:
        f = .5*(a*x*x+c*y*y) + b*x*y + .08*x - .12*y
        dx, dy = a*x+b*y+.08, c*y+b*x-.12
        scale2 = 1+dx**2+dy**2
        exact = -((1+dy**2)*a - 2*dx*dy*b + (1+dx**2)*c) / (2*scale2**1.5)
        normals = np.stack((-dx, -dy, np.ones_like(x)), axis=-1) / np.sqrt(scale2[:, :, None])
        samples = np.dstack((np.ones_like(x), 100-f, normals))
        reflected = (samples[:, ::-1]*[1, 1, -1, 1, 1]).copy(order='C')
        cases[label] = []
        for radius in (1., 2., 5.):
            span = round(radius/step)
            h, _ = nf.curvature(kernel, samples, step, radius)
            hr, _ = nf.curvature(kernel, reflected, step, radius)
            valid = np.isfinite(h)
            assert valid.sum() == (n-2*span)**2
            assert np.allclose(h, hr[:, ::-1], equal_nan=True, atol=1e-13, rtol=0)
            err = np.abs(exact[valid]-h[valid])
            # Near-flat saddle samples may straddle zero under a finite stencil.
            stable = valid & (np.abs(exact) > .001)
            assert np.array_equal(np.sign(h[stable]), np.sign(exact[stable]))
            assert err.max() < .001
            _, image = nf.paint(samples, h, .12)
            red, _, blue = np.asarray(image)[:, :, :3].astype(int).transpose(2, 0, 1)
            if label == 'bowl':
                assert np.all(blue[valid] > red[valid])
            if label == 'dome':
                assert np.all(red[valid] > blue[valid])
            cases[label].append(dict(half_span_mm=radius, estimated=int(valid.sum()),
                                     sign_checked=int(stable.sum()), mirror_matches=True,
                                     max_abs_error_per_mm=round(float(err.max()), 9),
                                     p95_abs_error_per_mm=round(float(np.percentile(err, 95)), 9)))
    return cases


def coverage(kernel):
    # A raised overlapping patch, correctly rewound when reflected, plus a clipped patch.
    n, step, radius = 101, .5, 2.
    cam = dict(center_mm=[0.,0.,0.], uvw=np.eye(3), width_mm=step*n, d_mm=100.,
               near_mm=10., far_mm=200., projection='ORTHO', shift=[0.,0.])
    def patch(x0, z, sign):
        vertices = np.array([[x0,-30,z], [30,-30,z], [30,30,z], [x0,30,z]], dtype=float)
        faces = np.array([[0,1,2], [0,2,3]], np.int32)
        if sign < 0:
            vertices[:,0] *= -1
            faces = faces[:,::-1].copy()
        return nf.support(kernel, vertices, faces)
    for sign in [1, -1]:
        objs = dict(base=patch(-30, 0, sign), cover=patch(2.1, 2, sign), clipped=patch(-30, 92, sign))
        surface = nf.project(kernel, objs, cam, n)
        measured, _ = nf.curvature(kernel, surface, step, radius)
        p, h = surface[:,::sign], measured[:,::sign]
        assert np.all(p[:,:55,0]==1) and np.all(p[:,55:,0]==2)
        assert np.all(p[:,:55,1]==100) and np.all(p[:,55:,1]==98)
        assert np.all(np.isnan(h[4:-4,51:59]))
        assert np.all(h[4:-4,50]==0) and np.all(h[4:-4,59]==0)
        _, heat = nf.paint(p, h, .12)
        assert (np.asarray(heat)[4:-4,51:59]==[161,171,171,255]).all()
    # Isolate each rejection criterion on samples of one ID.
    base = np.zeros((n, n, 5))
    base[:, :, [0,1,4]] = [1.,100.,1.]
    def passes(offset=0, center_z=1., neighbour_z=1.):
        p = base.copy()
        p[50,50,2:] = [np.sqrt(1-center_z**2),0,center_z]
        p[50,52,1] += step*offset
        p[50,52,2:] = [np.sqrt(1-neighbour_z**2),0,neighbour_z]
        h, _ = nf.curvature(kernel, p, step, radius)
        return bool(np.isfinite(h[50,50]))
    assert passes(offset=2.9) and not passes(offset=4.2)
    assert passes(neighbour_z=.7) and not passes(neighbour_z=.4)
    # Align the surrounding normals when probing the two grazing-angle criteria.
    base[:,:,2:] = [np.sqrt(.75),0,.5]
    assert passes(center_z=.43,neighbour_z=.5) and not passes(center_z=.29,neighbour_z=.5)
    assert passes(center_z=.5,neighbour_z=.3) and not passes(center_z=.5,neighbour_z=.15)
    return dict(mirror_coverage=True, near_clipping=True, gray_seam_width_px=8,
                same_object_depth_guard=True, normal_turn_guard=True,
                grazing_center_guard=True, grazing_neighbour_guard=True)


def archive(person, revision):
    src = DV / person / revision
    fields = src / 'relief/field'
    manifest = json.loads((fields/'fields.json').read_text())
    cameras = json.loads((src/'cameras.json').read_text())
    assert manifest['study_sha256'] == nf.digest(src/'study.blend')
    assert manifest['cameras_sha256'] == nf.digest(src/'cameras.json')
    assert manifest['kernel_sha256'] == nf.digest(nf.CXX)
    assert (manifest['person'], manifest['revision']) == (person, revision)
    with (fields/'fields.csv').open() as f:
        rows = list(csv.DictReader(f))
    expected = {f'1-{name}' for name in nf.PORTRAIT+nf.BODY} | {'2-shoulder_R'}
    assert expected == set(manifest['images']) and len(rows) == len(expected)
    assert expected == {r['frame']+'-'+r['view'] for r in rows}
    visible = excluded = 0
    max_error = 0.
    for row in rows:
        view = row['view']
        key = row['frame']+'-'+view
        n = int(row['n'])
        assert (row['person'], row['revision']) == (person, revision)
        assert int(row['frame']) in cameras[view]['frames']
        assert abs(cameras[view]['width_mm']/n-float(row['mm_per_px'])) < 1e-6
        images = manifest['images'][key]
        maps = []
        for suffix in ('normal','bend'):
            name = key+'-'+suffix+'.png'
            assert nf.digest(fields/name) == images[name]
            with Image.open(fields/name) as im:
                assert im.size == (n,n) and im.mode == 'RGBA'
                maps.append(np.asarray(im))
        normals, heat = maps
        assert np.array_equal(normals[:,:,3],heat[:,:,3])
        mask = normals[:,:,3] == 255
        skipped = (heat[:,:,:3]==[161,171,171]).all(axis=-1) & mask
        assert mask.sum() == int(row['visible']) and skipped.sum() == int(row['excluded'])
        assert mask.sum()-skipped.sum() == int(row['estimated'])
        assert abs(1-skipped.sum()/mask.sum()-float(row['fraction_used'])) <= .0000051
        length = np.linalg.norm(normals[mask,:3]/127.5-1,axis=-1)
        max_error = max(max_error, float(np.max(abs(length-1))))
        visible += int(mask.sum())
        excluded += int(skipped.sum())
    assert max_error <= np.sqrt(3)/255 + 1e-10
    return dict(person=person, revision=revision, images=2*len(rows),
                manifest_sha256=nf.digest(fields/'fields.json'), table_sha256=nf.digest(fields/'fields.csv'),
                visible=visible, excluded=excluded, max_normal_length_error=round(max_error, 9))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('revisions', nargs='*')
    args = p.parse_args()
    if not __debug__ or any(not re.fullmatch(r'r[0-9]{2}', rev) for rev in args.revisions):
        p.error('enable assertions and supply rNN version IDs')
    with tempfile.TemporaryDirectory() as d:
        k = nf.compile_kernel(d)
        result = dict(kernel_sha256=nf.digest(nf.CXX), controls=analytical(k), masks=coverage(k),
                      archives=[archive(person, rev) for person in ['M01','F01'] for rev in args.revisions])
    print(json.dumps(result, indent=2, allow_nan=False))
