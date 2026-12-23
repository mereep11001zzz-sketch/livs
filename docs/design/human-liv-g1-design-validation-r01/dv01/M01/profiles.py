"""保存原本で肩、腋、膝、土踏まず、鼻柱下の断面・投影を採取する。"""
from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector


def ray(body, xyz, direction, axis):
    hit, location, _, _ = body.ray_cast(Vector(xyz)*.001, Vector(direction), distance=.55)
    return location[axis] * 1000. if hit else float('nan')


def profile(abscissa, values):
    h = np.asarray(values)
    assert np.isfinite(h).all()
    turns = np.abs(np.diff(np.degrees(np.arctan(np.diff(h)/np.diff(abscissa)))))
    return {
        'axis_mm': abscissa.tolist(),
        'values_mm': h.round(5).tolist(),
        'max_turn_deg': round(float(turns.max()), 5),
        'max_turn_at_mm': float(abscissa[1+turns.argmax()]),
    }


def standing(body, sign):
    # 正面投影。各 x で Y 線上を 2 mm ずつ試し、肩の最高点を記録。
    x = np.arange(128.,234.,3.)
    y = np.arange(-55.,81.,2.)
    h = [np.nanmax([ray(body, (sign*a,b,1545.), (0,0,-1), 2) for b in y]) for a in x]
    shoulder = profile(x, h)
    shoulder['positive_rise_sum_mm'] = round(float(np.maximum(0.,np.diff(h)).sum()), 5)
    z = np.arange(448.,581.,4.)
    knee = profile(z, [ray(body, (sign*123.,255.,c), (0,-1,0), 1) for c in z])
    # 足首から 15.2 度外旋した足軸に沿う。足幅内で床に最も近い表面を記録。
    w = np.arange(0.,124.,4.)
    u = np.arange(-31.,36.,1.)
    sn, cs = np.sin(np.deg2rad(15.2)), np.cos(np.deg2rad(15.2))
    p = [[ray(body, (sign*(156.+a*cs+b*sn), b*cs-a*sn, -5.), (0,0,1), 2)
          for a in u] for b in w]
    minimum = np.nanmin(p, axis=1)
    assert np.isfinite(minimum).all()
    sole = {'axis_w_mm':w.tolist(), 'min_z_mm':minimum.round(5).tolist(),
            'min_z_at_w48_mm':round(float(minimum[12]),5),
            'z_at_u_minus14_w48_mm':round(p[12][17],5)}
    return {'shoulder_absX_to_upperZ':shoulder, 'knee_Z_to_frontY':knee,
            'sole_w_to_minZ':sole}


def abducted(body, sign):
    # 正面投影。胸側から上腕下面へ向かう下縁を記録。
    x = np.arange(175.,277.,3.)
    y = np.arange(-75.,95.,2.)
    h = [np.nanmin([ray(body, (sign*a,b,1145.), (0,0,1), 2) for b in y]) for a in x]
    return {'axilla_absX_to_lowerZ':profile(x,h)}


def main(folder, output):
    path = Path(folder).resolve() / 'source.blend'
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    result = {
        'revision': scene['revision'], 'source_sha256': sha256(path.read_bytes()).hexdigest(),
        'method': 'First ray hit on evaluated Body. Absolute angle between adjacent sampled secants. '
                  'Selected sections and projections only. Not curvature, load or appearance approval.',
    }
    for frame in (1,2):
        scene.frame_set(frame)
        body = scene.objects['Body'].evaluated_get(bpy.context.evaluated_depsgraph_get())
        sampler = standing if frame == 1 else abducted
        by_side = {k:sampler(body,sign) for k,sign in (('R',1.),('L',-1.))}
        if frame == 1:
            z = np.arange(1628.,1638.01,.5)
            by_side['subnasal_Z_to_frontY_at_X0'] = profile(
                z, [ray(body,(0.,219.,c),(0,-1,0),1) for c in z])
        result[str(frame)] = by_side
    Path(output).write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print('M01 PROFILES',result['revision'])


if __name__ == '__main__':
    main(*sys.argv[sys.argv.index('--')+1:])
