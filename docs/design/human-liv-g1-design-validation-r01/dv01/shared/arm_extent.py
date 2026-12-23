"""Supplementary full-finger framing for the long-axis arm inspections. Preserves the originals."""
from pathlib import Path
import sys

import bpy
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio import open_file, readj, objhash, switchview, writej, cam_object


def run(root, dest, sides, snap):
    root, dest = root.resolve(), dest.resolve()
    dest.mkdir(exist_ok=True, parents=True)
    a = readj(root / 'readback.json')
    assert a['blend_sha256'] == objhash(root / 'study.blend')
    assert a['cameras_sha256'] == objhash(root / 'cameras.json')
    cs = readj(root / 'cameras.json')
    j = readj(root / 'landmarks.json')['joints_A']
    scene = open_file(root / 'study.blend')
    scene.frame_set(2)
    bpy.context.view_layer.update()
    o = scene.objects['Body'].evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = o.to_mesh()
    xyz = np.empty(len(m.vertices)*3, np.float32)
    m.vertices.foreach_get('co', xyz)
    mat = np.array(o.matrix_world)
    v = (xyz.reshape(-1,3) @ mat[:3,:3].T + mat[:3,3]) * 1000
    o.to_mesh_clear()
    info = {}
    scene.render.use_persistent_data = True
    for side in sides:
        # The 166 mm sphere includes distal forearm and all terminal points. Check extremes
        # separately to catch a finger that may have escaped this region of interest.
        palm = np.array(j['palm.' + side])
        sign = 1 if side == 'R' else -1
        distal = sign * v[:,0] >= abs(palm[0]) - 56
        assert distal.sum() > 1000
        sphere = np.linalg.norm(v-palm,axis=1) < 166.
        mask = distal | sphere
        for name in ('ventral','dorsal'):
            key = 'arm_' + side + '_' + name
            base = cs[key]
            assert base['projection'] == 'ORTHO' and base['frames'] == [2]
            c = dict(base, width_mm=896., n=896)
            uvw = (v[mask] - c['center_mm']) @ np.array(c['uvw']).T
            depth = c['d_mm'] - uvw[:,2]
            mm = uvw[:,:2]
            rec = dict(vertices=len(mm), xyz_filter='within 166 mm of palm or outward of palm minus 56 mm',
                       deepest_mm=float(depth.max()), nearest_mm=float(depth.min()),
                       depth_clipped=int(((depth<c['near_mm'])|(depth>c['far_mm'])).sum()))
            for label, cfg in [('fixed',base), ('wider',c)]:
                margins = (cfg['width_mm']/2 - np.abs(mm)) * cfg['n']/cfg['width_mm']
                rec[label] = dict(width_mm=cfg['width_mm'], size_px=cfg['n'],
                                  x_min_margin_px=float(margins[:,0].min()),
                                  y_min_margin_px=float(margins[:,1].min()),
                                  out_of_frame_vertices=int(np.sum(margins.min(axis=1)<0)))
            assert rec['wider']['out_of_frame_vertices'] == 0
            if snap:
                cam = cam_object(key + '.full', c, scene.collection)
                switchview(scene,cam,key,c)
                bpy.context.view_layer.update()
                image = dest / f'2-{key}.png'
                scene.render.filepath = str(image)
                bpy.ops.render.render(write_still=True)
                rec['png_sha256'] = objhash(image)
            info[key] = rec
            print('MARGINS',key,rec,flush=True)
    writej(dest/'margins.json',dict(person=a['person'], revision=a['revision'],
            study_sha256=a['blend_sha256'], cameras_sha256=a['cameras_sha256'], frame=2,
            samples=scene.cycles.samples, measurements=info,
            scope='One additional 896 mm square at 896 pixels. The frozen exposures are not replaced.'))


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('root',type=Path)
    ap.add_argument('dest',type=Path)
    ap.add_argument('--sides',nargs='+',default=['R','L'],choices=['R','L'])
    ap.add_argument('--measure-only',action='store_true')
    x = ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    run(x.root,x.dest,x.sides,not x.measure_only)
