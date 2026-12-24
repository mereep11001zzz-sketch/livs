"""Check a single temporary R09 lid pose, then render it using saved cameras.
Usage in Blender: -P evaluate.py -- path/to/dv01 new-output [--render]
"""
import argparse
import contextlib
import sys
from pathlib import Path
import bpy
import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
opts = argparse.ArgumentParser()
opts.add_argument('dv', type=Path)
opts.add_argument('out', type=Path)
opts.add_argument('--render', action='store_true')
opts.add_argument('--measure', action='store_true')
a = opts.parse_args(sys.argv[sys.argv.index('--')+1:])
dv, out = a.dv.resolve(), a.out.resolve()
folder = dv/'F01'
base, ref = dv/'parts/h02/r09', folder/'r09'
sys.path[:0] = list(map(str, [HERE, dv/'parts', dv/'shared', dv/'qa']))
from lid_test import (open_file, readj, writej, objhash, evaluation, signature,
                      shape, frozen, move, inspect, normals, lighting, switchview,
                      clay, audit, eye, check_basis)
from support_lid import pose

SOURCE = '678f8d3d7cc96bcfe1c5ccbe98c5d03ff7b4c1b74dc695182dcae18b3c68789b'
STUDY = '944ad3b0920d19d1d36d918f57d7701a17585bdf83116706553ab1be08705e4c'
CAMERAS = '564b509a2aecfeaed857afe42ac81cfe6f274b1127b12e709193a03b2c628198'
stamp = readj(ref/'readback.json')
assert stamp['person'] == 'F01' and stamp['revision'] == 'r09'
assert objhash(folder/'source.blend') == stamp['source_sha256'] == SOURCE
assert objhash(ref/'study.blend') == stamp['blend_sha256'] == STUDY
assert objhash(ref/'cameras.json') == stamp['cameras_sha256'] == CAMERAS
assert bpy.app.version_string == stamp['blender']


def input_state(s, frame):
    s.frame_set(frame)
    graph = bpy.context.evaluated_depsgraph_get()
    for name in ('Body', 'Eye.R', 'Eye.L'):
        v, t = evaluation(s.objects[name], graph)
        assert signature(v, t)['geometry_sha256'] == stamp['frames'][str(frame)][name]['geometry_sha256']
    return shape(s), tone(s)


def tone(scene):
    obj = scene.objects['Body']
    vals = np.empty(len(obj.data.vertices), dtype='<f4')
    obj.data.attributes['NeutralTone'].data.foreach_get('value', vals)
    return audit.array_digest(vals)


def bends(v, w, t, affected):
    # Include the facing unchanged triangle for every edge of a changed one.
    used = np.zeros(len(v), bool)
    used[np.unique(t[affected])] = True
    block = t[used[t].any(1)]
    faces = np.repeat(np.arange(len(block)), 3)
    edges = np.sort(block[:, [[0,1],[1,2],[2,0]]].reshape(-1, 2), axis=1)
    keys = edges[:,0].astype(np.int64)*len(v)+edges[:,1]
    order = np.argsort(keys)
    j = np.flatnonzero(np.diff(keys[order]) == 0)
    f0, f1 = faces[order[j]], faces[order[j+1]]
    focus = affected[used[t].any(1)]
    coupled = focus[f0] | focus[f1]
    f0, f1 = f0[coupled], f1[coupled]
    assert int(focus[f0].sum() + focus[f1].sum()) == int(3*affected.sum())
    def angle(p):
        normal = normals(p, block)[0]
        return np.degrees(np.arccos(np.sum(normal[f0]*normal[f1],axis=1).clip(-1., 1.)))
    a0, a1 = angle(v), angle(w)
    return dict(edge_count=len(f0), max_deg=[float(a0.max()), float(a1.max())],
                over90=[int((a0 > 90).sum()), int((a1 > 90).sum())],
                new_over90=int(((a0 <= 90) & (a1 > 90)).sum()),
                worst_after=edges[order[j][coupled][np.argmax(a1)]].tolist())


def disjoint(v, w, t):
    iv = np.flatnonzero((v != w).any(1))
    hit = (v != w).any(1)[t].any(1)
    changed = np.flatnonzero(hit)
    ring = np.setdiff1d(t[changed], iv)
    with np.load(folder/'connection-layer.npz', allow_pickle=False) as d:
        hinge = d['Body_ids'][d['H02.canthus_rows']]
        chin = d['Body_ids'][d['H05.chin_rows']]
        arch = d['Body_ids'][d['H02.arch_rows']]
    for sign in [-1, 1]:
        hs = hinge[v[hinge,0]*sign > 0.]
        print('HINGE', sign, len(hs),np.abs(v[hs,0]).min(), np.abs(v[hs,0]).max(),np.intersect1d(hs,iv).size, np.max(np.linalg.norm((w-v)[hs],axis=1)), flush=True)
    assert np.intersect1d(hinge, iv).size == np.intersect1d(chin, iv).size == 0
    summary = dict(fixed_ring=len(ring), fixed_hinge=len(hinge), fixed_labial=len(chin),
                   moved_arch_neighbourhood=int(np.intersect1d(arch, iv).size),
                   fixed_triangle_order=True, changed_X=False,
                   before=signature(v,t), after=signature(w,t))
    z = np.zeros_like(v)
    z[iv] = w[iv]-v[iv]
    assert np.array_equal(v+z,w) and np.array_equal(w-z,v)
    return iv, hit, changed, ring, summary


def evaluate():
    if a.render or a.measure:
        record = readj(out/'check.json')
        assert record['formula'] == objhash(HERE/'support_lid.py')
    else:
        out.mkdir(parents=True,exist_ok=False)
        record = {}
    src = open_file(folder/'source.blend')
    original = {str(f):input_state(src, f) for f in (1,2)}
    scene = open_file(ref/'study.blend')
    assert all(input_state(scene, f) == original[str(f)] for f in (1,2))
    v2, t2 = evaluation(scene.objects['Body'], bpy.context.evaluated_depsgraph_get())
    scene.frame_set(1)
    mesh, neutral, geo = frozen(scene, stamp)
    v,t = geo['Body']
    assert np.array_equal(t, t2)
    w, detail = pose(v, base)
    iv, hit, changed, ring, scope = disjoint(v,w,t)
    # The identical head patch in the A pose does not require a new full study.
    near = ((v[:,2] > 1536.) | (v2[:,2] > 1536.)) & ((v[:,1] > 54.) | (v2[:,1] > 54.))
    print('A-POSE', np.abs(v[near]-v2[near]).max(), np.abs(v[iv]-v2[iv]).max(),flush=True)
    assert np.array_equal(v[near],v2[near])
    assert np.array_equal(v2[iv],v[iv]) and np.array_equal(v2[ring],v[ring])
    assert np.array_equal(t,move(mesh,scene,w,t))
    assert tone(scene) == original['1'][1] and all(shape(scene)[key] == neutral[key] for key in ['Eye.R','Eye.L'])
    if a.render or a.measure:
        assert signature(w,t) == record['scope']['after']
        assert record['sparse'] == objhash(out/'pose.npz')
        with np.load(out/'pose.npz',allow_pickle=False) as data:
            assert np.array_equal(data['iv'],iv)
            assert np.array_equal(data['base_mm'],v[iv])
            assert np.array_equal(data['delta_mm'],w[iv]-v[iv])
        assert record['audit']['problem_pairs'] == 0 and record['bends']['new_over90'] == 0
        if a.render:
            from photo import render
            render(scene, ref, out, record)
        if a.measure:
            from lid_observe import measure
            measure(scene, mesh, geo, w, ref, base, out)
    else:
        right = pose(v,base,('R',))[0]
        left = pose(v,base,('L',))[0]
        assert np.array_equal(right[v[:,0]<0],v[v[:,0]<0])
        assert np.array_equal(left[v[:,0]>0],v[v[:,0]>0])
        assert np.array_equal(w,pose(right,base,('L',))[0])
        assert np.array_equal(w,pose(left,base,('R',))[0])
        assert np.array_equal(w,pose(v,base,('L','R'))[0])
        error = {s:check_basis(eye('F01',s),geo['Eye.'+s][0]) for s in ('R','L')}
        with audit.kernel(out) as lib, contextlib.ExitStack() as stack:
            globes = {s:stack.enter_context(contextlib.closing(audit.Mesh(lib,*geo['Eye.'+s]))) for s in ('R','L')}
            tests = inspect(lib,globes,'F01',v,t,w,t)
        angle = bends(v,w,t,hit)
        np.savez_compressed(out/'pose.npz', iv=iv, base_mm=v[iv], delta_mm=w[iv]-v[iv],
                            affected=changed, fixed_ring=ring)
        record = dict(person='F01', revision='r09', frame=1, source=SOURCE, study=STUDY,
                      cameras=CAMERAS, blender=bpy.app.version_string, formula=objhash(HERE/'support_lid.py'),
                      sparse=objhash(out/'pose.npz'), sweep=objhash(base/'F01-sweep.csv'),
                      neutral_and_tone=original, analytic_error=error, unilateral_and_order=True,
                      A_same_head_points=int(near.sum()), scope=scope, detail=detail, bends=angle,
                      audit=tests)
    assert np.array_equal(t,move(mesh,scene,v,t))
    assert shape(scene) == neutral and tone(scene) == original['1'][1]
    for key, (p,f) in geo.items():
        x,y = evaluation(scene.objects[key],bpy.context.evaluated_depsgraph_get())
        assert np.array_equal(x,p) and np.array_equal(y,f)
    assert objhash(folder/'source.blend') == SOURCE and objhash(ref/'study.blend') == STUDY
    if not (a.render or a.measure):
        record['all_layers_exact_after_reset'] = True
        writej(out/'check.json',record)
        print('CHECKED',record['detail'],record['audit'],record['bends'],flush=True)


if __name__ == '__main__':
    evaluate()
