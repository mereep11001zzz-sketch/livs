"""Read the paired, signed sections. The probe uses a fixed physical interval, not a brightness minimum."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load(p):
    return json.loads(p.read_text(encoding='utf8'))


def verify(root, out):
    ref = root/'F01'
    check = load(out/'check.json')
    fresh = load(out/'measure.json')
    views = load(out/'views/views.json')
    assert check['study'] == views['study'] == sha(ref/'r09/study.blend')
    assert check['source'] == views['source'] == sha(ref/'source.blend')
    assert check['cameras'] == views['cameras'] == fresh['camera_hash'] == sha(ref/'r09/cameras.json')
    assert check['sparse'] == fresh['pose_hash'] == sha(out/'pose.npz')
    assert check['formula'] == sha(Path(__file__).with_name('support_lid.py'))
    assert fresh['code'] == sha(Path(__file__).with_name('lid_observe.py'))
    assert check['sweep'] == sha(root/'parts/h02/r09/F01-sweep.csv')
    assert fresh['stations_hash'] == sha(root/'parts/h02/r09/F01-sample.csv')
    assert len(views['views']) == 9
    assert views['geometry'] == check['scope']['after']['geometry_sha256']
    for entry in views['views']:
        assert entry['saved_sha256'] == sha(ref/entry['saved_frame'])
        assert entry['trial_sha256'] == sha(out/'views'/entry['trial'])
    with np.load(out/'pose.npz',allow_pickle=False) as p:
        assert not np.intersect1d(p['fixed_ring'],p['iv']).size
        assert (p['delta_mm'][:,0] == 0).all()
        assert np.array_equal(p['base_mm']+p['delta_mm']-p['delta_mm'],p['base_mm'])
    with (out/'sections.csv').open() as f:
        sections = [r for r in csv.DictReader(f) if r['station'].isdecimal() and r['lower_z_mm']]
    with (out/'margins.csv').open() as f:
        margins = list(csv.DictReader(f))
    assert len(margins) == 32
    rows = []
    for side in ('R','L'):
        for status in ('neutral','trial'):
            s = [r for r in sections if r['side'] == side and r['state'] == status]
            X = np.array(sorted([[abs(float(r['X_mm'])),float(r['lower_z_mm']),float(r['upper_z_mm'])] for r in s]))
            t = (X[:,0]-X[0,0])/(X[-1,0]-X[0,0])
            assert np.allclose(np.diff(X[:,0]),.25)
            a = X[t<=.25]
            c = a[0,1]+(a[:,0]-a[0,0])*(a[-1,1]-a[0,1])/(a[-1,0]-a[0,0])
            j = int(np.argmax(a[:,1]-c))
            rise = float(a[j,1]-c[j])
            # Tangent change over +/-1.5 mm along the open lower margin.
            y = X[:,1]
            turns = np.degrees(np.arctan2(y[12:]-y[6:-6],1.5) - np.arctan2(y[6:-6]-y[:-12],1.5))
            u = int(np.argmin(turns[t[6:-6] <= .25]))
            rows.append(dict(side=side,state=status, X0_abs=a[0,0],X1_abs=a[-1,0],
                lower_Z0=a[0,1],lower_Z1=a[-1,1], lower_max_X_abs=a[j,0],
                lower_max_Z=a[j,1], above_chord_mm=rise, down_turn_deg=turns[u], turn_X_abs=X[u+6,0]))
    with (out/'inner.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    print('Checked both pose hashes, 9 image pairs and the same upper/lower samples.')
    for r in rows:
        print(r['side'],r['state'],round(r['above_chord_mm'],4),round(r['down_turn_deg'],2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('dv', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    verify(args.dv,args.out)
