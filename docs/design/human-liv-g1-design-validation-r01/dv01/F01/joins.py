"""Check the two nape profiles and the visible right-hand outline of F01.

Blender arguments following -- are an unused JSON path and the camera table.
No frame, mesh, camera or scene change is saved in the source.
"""
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def posterior(frame):
    """Sample Y from the back of the head at half-millimetre height intervals."""
    scene.frame_set(frame)
    nodes = bpy.context.evaluated_depsgraph_get()
    body = scene.objects['Body'].evaluated_get(nodes)
    zz = np.arange(1527., 1559.01, .5)
    records = []
    for x in (-48, -40, -30, -20, -10, 0, 10, 20, 30, 40, 48):
        yy = []
        for z in zz:
            origin = Vector((x, -212., z))*.001
            hit, q, _, _ = body.ray_cast(origin, Vector((0., 1., 0.)), distance=.31)
            if not hit:
                raise ValueError(('No nape surface', frame, x, z))
            yy.append(q.y*1000.)
        slope = np.degrees(np.arctan(np.diff(yy)/.5))
        delta = np.diff(slope)
        central = np.abs(zz[1:-1]-1543.) <= 9.
        records.append(dict(
            x_mm=x, y_mm=np.round(yy, 6).tolist(),
            change_at_1543_deg=round(float(delta[31]), 6),
            peak_change_1534_1552_deg=round(float(np.abs(delta[central]).max()), 6),
            peak_change_1527_1559_deg=round(float(np.abs(delta).max()), 6)))
    return records


def camera_outline(cam):
    """The outermost hit is on the cheek below the lobe, not a tracked earpoint."""
    scene.frame_set(1)
    nodes = bpy.context.evaluated_depsgraph_get()
    body = BVHTree.FromObject(scene.objects['Body'], nodes)
    u, v, w = map(Vector, cam['uvw'])
    if cam['projection'] != 'PERSP' or max(map(abs, cam['shift'])) > 1.e-8:
        raise ValueError('Unexpected portrait projection')
    origin = (Vector(cam['center_mm'])+w*cam['d_mm'])*.001

    def hit_at(x, y):
        ray = ((u*(x-174.5)-v*(y-161.))*(cam['width_mm']/400)-w*cam['d_mm'])
        return body.ray_cast(origin, ray.normalized(), 2.5)[0] is not None

    rows = []
    for y in np.arange(209., 221.01, .25):
        # Search from the outside, so a contour with a notch cannot be
        # mistaken for the inner edge of the pinna.
        outside = 271.
        if hit_at(outside, y):
            raise ValueError('Outline starts beyond the comparison window')
        inside = next(x for x in np.arange(270.9, 235., -.1) if hit_at(x, y))
        outside = inside + .1
        for _ in range(6):
            mid = .5*(inside+outside)
            if hit_at(mid, y):
                inside = mid
            else:
                outside = mid
        rows.append([float(y), round(float((inside+outside)*.5), 3)])
    return rows


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


out, cameras = map(Path, sys.argv[sys.argv.index('--')+1:])
scene = bpy.context.scene
if scene.get('person') != 'F01':
    raise ValueError('Expected F01')
records = [posterior(frame) for frame in (1, 2)]
if records[0] != records[1]:
    raise ValueError('The measured nape changed with arm pose')
result = dict(person='F01', version=scene['version'],
              blend_sha256=digest(Path(bpy.data.filepath)),
              camera_sha256=digest(cameras),
              nape=dict(z0_mm=1527., z1_mm=1559., step_mm=.5,
                        frames_identical=[1, 2], rows=records[0]),
              right_outline_v_u_px=camera_outline(json.loads(cameras.read_text())['art_head']))
with out.open('x', encoding='utf-8') as f:
    json.dump(result, f, indent=2)
    f.write('\n')
print('Nape sagittal change in degrees', records[0][5]['change_at_1543_deg'])
print('Screen-right outline at v=214, 218', [row for row in result['right_outline_v_u_px']
                                             if row[0] in (214., 218.)])
