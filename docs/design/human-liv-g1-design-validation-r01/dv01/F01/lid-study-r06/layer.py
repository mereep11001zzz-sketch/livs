"""F01 DV01-05 only. Generate the lateral lid correction as a separate layer."""
from pathlib import Path
import argparse
import hashlib
import json
import sys
import numpy as np

BASE = 'aa6bf3b298eee6bb15338a3697643ee256fc9a269082730b499a3f59bab2bd74'
CAMERA = '564b509a2aecfeaed857afe42ac81cfe6f274b1127b12e709193a03b2c628198'
RECIPE = {
    'portrait.py': 'af806d2678c29106aaa9b9ea93a00b8f4277414b3ff55c00034c125c1e7828aa',
    'supports.py': 'b34ff1db6d1a7b0e23d52ea31477fa92473a21a9b5571c0e622bc95c1cc6b325'}
SURFACE = {
    'Body':'5a38a70a51dc591588ebcc54f5964d8f0ef47a0d59f73c0980299bdc29354161',
    'Body_A':'810ec6a0ebb2f5f85dcc1cfad807b1e77e1f2069ed95425e9264241727fcf09c',
    'Body_T':'71898fbb80e10aa2af90d7413cda94890f790640d2fde1286f12565182b3f23f',
    'Eye.R':'4ed82f197f8bc79ea21f21e10dc5a5874006f38242d05ccd781b1f9f3c248b6e',
    'Eye.L':'d60492aab9b1627acd80aa496d90adc30a4e5d82aaf8889a3c371657f94924ed',
    'Body_M':'ef4f9b02ba13b447155efb83807556400b9cafd4c7ba3f78ddcec4b281f4e36e',
    'Body_G':'3d0c3c6d8b5edcc26ec8501d7e1d5b43f671d06d89aaf627c9439172da64467e'}


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def array_hash(a):
    return hashlib.sha256(np.ascontiguousarray(a)).hexdigest()


def demand(ok, reason):
    if not ok:
        raise ValueError('Unsupported F01 layer input: '+reason)


def validate(key, data):
    demand(array_hash(data) == SURFACE[key], key)


def select(p, candidate):
    from portrait import eye_uv, aperture, HEAD_ADVANCE, plane, lens, RY, RZ
    from supports import globe
    from field import gate, g
    x,y,z = p.T
    ids = np.flatnonzero((np.abs(x)>38.) & (np.abs(x)<61.) & (y>89.) &
                         (z>1571.) & (z<1600.))
    x,y,z = p[ids].T
    u,v = eye_uv(x,z)
    y -= HEAD_ADVANCE
    h,l,r = aperture(u,np.sign(x))
    a = v-h
    d = y-globe(u,v)
    w = y-plane(u,v)-lens(u,v)
    if candidate == 'C':
        # Approach the existing endpoint proportionally to the remaining
        # height. The two eyes retain their distinct upper-arc slopes.
        tip = .77+.95*(x<0)
        turn = (.447+.098*(x<0))*np.maximum(h-tip,0.)*gate(r,.602,.996)
        window = gate(y,74.,84.)*gate(v-l,0.,2.45)*gate(a,10.,4.)*gate(a,-4.1,-.3)
        dv = -turn*window*g((a-.22)/6.14)*gate(w,.03,4.88)
    else:
        turn = gate(r,.589,.858)*gate(r,.989,.879)
        window = gate(y,74.,84.)*gate(v-l,0.,3.1)*gate(a,10.,4.)*gate(a,-3.1,-.3)
        dv = -(1.84+.38*(x<0))*turn*window*g((a-.22)/6.14)*gate(w,.03,5.04)
    # Hold the elliptical radius of the globe-facing wall, not just the
    # projected height. Fade out before the external skin reaches the brow.
    w2 = np.sqrt(np.maximum(0.,w*w+(RY/RZ)**2*(v*v-(v+dv)**2)))
    dy = (w2-np.abs(w)+plane(u,v+dv)-plane(u,v)+lens(u,v+dv)-lens(u,v))*gate(d,9.68,2.78)
    delta = np.column_stack((np.zeros_like(x),dy,dv))
    sel = np.linalg.norm(delta,axis=1)>1.e-5
    return ids[sel],delta[sel]


def rejects(key, data):
    try:
        validate(key, data)
    except ValueError:
        return True
    raise RuntimeError('Incompatible input passed: '+key)


def create(f01, path, out, candidate):
    demand(digest(f01/'source.blend')==BASE,'source.blend')
    demand(digest(f01/'r04/cameras.json')==CAMERA,'camera')
    for name, expected in RECIPE.items():
        demand(digest(f01/name)==expected,name)
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(f01))
    lm = json.loads((f01/'landmarks.json').read_text())
    demand((lm['id'],lm['version'],lm['unit'])==('F01','DV01-05','mm'),'revision')
    with np.load(path, allow_pickle=False) as archive:
        for key in SURFACE:
            validate(key,archive[key])
        p,t,pose = (archive[key] for key in ('Body','Body_T','Body_A'))
    ids, delta = select(p,candidate)
    fixed = np.ones(len(p),bool)
    fixed[ids] = False
    faces = np.flatnonzero(~fixed[t].all(axis=1))
    boundary = np.unique(t[faces])
    boundary = boundary[fixed[boundary]]
    q = p.copy()
    q[ids] += delta
    pose2 = pose.copy()
    pose2[ids] += delta
    demand(np.array_equal(p[fixed],q[fixed]) and np.array_equal(pose[fixed],pose2[fixed]),'unrelated region')
    demand(np.all(delta[:,0]==0.),'lateral motion')
    demand(np.max(np.abs(pose[ids]-p[ids]))<1.e-9,'unsupported head pose')
    gap = {name:float(np.linalg.norm(p[ids]-v,axis=1).min()) for name,v in lm['face'].items()}
    demand(min(gap.values())>.1,'landmark moved')
    # Two independent size edits, an index permutation and missing faces
    # are intentionally unsupported. All take place on disposable arrays.
    neg = {}
    clone = p.copy()
    for axis,name in [(0,'width'),(2,'height')]:
        clone[:] = p
        clone[:,axis] *= 1.01
        neg[name] = rejects('Body',clone)
    clone[:] = p
    clone[ids[:2]] = p[ids[1::-1]]
    neg['permuted_vertices'] = rejects('Body',clone)
    neg['missing_face'] = rejects('Body_T',t[:-1])
    out.mkdir(parents=True,exist_ok=False)
    np.savez_compressed(out/'delta.npz',ids=ids,base=p[ids],delta=delta,
                        face_ids=faces,ring_fixed=boundary)
    meta = dict(source_sha256=BASE,source_commit='98349a1a16042ed172a0ca4c9a11f46871588a98',
                unit='mm',target='Body',poses=['Standing','A'],version='DV01-05',
                candidate=candidate,camera_sha256=CAMERA,indices=len(ids),triangles=len(faces),
                fixed_one_ring=len(boundary),raw_arrays_sha256=SURFACE,
                delta_archive_sha256=digest(out/'delta.npz'),
                layer_sha256=digest(Path(__file__)),delta_mm_sha256=array_hash(delta),
                body_after_sha256=array_hash(q),pose_after_sha256=array_hash(pose2),
                fixed_xyz_equal=True,nearest_edited_vertex_to_design_point_mm=gap,
                rejected_unsupported=neg,min_delta_mm=delta.min(axis=0).tolist(),
                max_delta_mm=delta.max(axis=0).tolist())
    (out/'layer.json').write_text(json.dumps(meta,indent=2)+'\n')
    print('Checked F01',candidate,len(ids),len(faces),len(boundary),neg)


if __name__=='__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('f01',type=Path)
    ap.add_argument('surface',type=Path)
    ap.add_argument('output',type=Path)
    ap.add_argument('--candidate',choices=['B','C'],default='C')
    cfg = ap.parse_args()
    create(cfg.f01.resolve(),cfg.surface,cfg.output,cfg.candidate)
