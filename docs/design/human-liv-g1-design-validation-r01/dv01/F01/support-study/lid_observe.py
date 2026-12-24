"""The same F01 two-eye sections and true perspective aperture, in the pose held in memory."""
import csv
from pathlib import Path
from math import atan2, degrees
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np
from eye_sections import Mesh, cut_at, opening, edge_at, edge_values, pack
from lid_test import move, readj, writej, objhash

HERE = Path(__file__).resolve()


def write(path, rows):
    with path.open('x', newline='', encoding='utf8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def sections(geom, p, source, base, archive):
    """Repeat R09 section abscissae; do not measure an adjusted landmark instead."""
    skin = Mesh(p, geom['Body'][1])
    with (base/'F01-sweep.csv').open() as f:
        positions = list(csv.DictReader(f))
    with (base/'F01-sample.csv').open() as f:
        positions += list(csv.DictReader(f))
    rows, rim, report = [], [], {}
    for side, pup in [('R',35.02),('L',-35.38)]:
        eye = Mesh(*geom['Eye.'+side])
        samples = [r for r in positions if r['side'] == side]
        assert {r['position'] for r in samples if not r['position'].isdecimal()} == {'inner','middle','outer'}
        samples += [dict(position='pupil', x_mm=pup+.000731)]
        exposed = []
        for r in samples:
            name = r['position']
            x = float(r['x_mm'])
            eye_path = cut_at(eye,x)
            paths = cut_at(skin,x)
            intervals = opening(paths,eye_path)
            if len(intervals)>1:
                raise ValueError(('Split aperture', source, side, x, intervals))
            lo, hi = intervals[0] if intervals else ('','')
            size = hi-lo if intervals else 0.
            row = dict(state=source, side=side, station=name, X_mm=x, lower_z_mm=lo,
                       upper_z_mm=hi, span_mm=size)
            rows.append(row)
            if source == 'neutral' and name != 'pupil':
                assert abs(size-float(r['opening_mm'])) < 1.e-7
                if size:
                    assert abs(hi-float(r['top_z_mm'])) < 1.e-7
            if name.isdecimal():
                if size:
                    exposed.append(row)
                continue
            assert size
            for layer, loops in [('body',paths), ('eye',eye_path)]:
                archive['_'.join([source, side, name, layer])] = pack(loops)
            for top, z in [(True,hi),(False,lo)]:
                y, clearance, gap = edge_values(paths,eye_path,z,top)
                _, j, k = edge_at(paths,z,top)
                poly = paths[j]
                # Walk the rim toward the skin, independent of winding.
                inc = 1 if poly[(k+1)%len(poly),0] > poly[k-1,0] else -1
                path = poly[(k+inc*np.arange(130))%len(poly)]
                arc = np.r_[0., np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
                turns = np.flatnonzero((np.diff(path[:,0]) < 0.) & (arc[:-1] > .5) & (arc[:-1] <= 9.5))
                # A smooth cheek may continue forward without a separate
                # local crest. Never force an extremum or give it width zero.
                f_y, f_z, angle, dist = '', '', '', ''
                if len(turns):
                    at = turns[0]
                    f_y, f_z = path[at]
                    dist = arc[at]
                    angle = degrees(atan2((f_z-z)*(1 if top else -1),f_y-y))
                rim.append(dict(**row, edge='upper' if top else 'lower', rim_Y_mm=y,
                    YZ_nearest_globe_mm=clearance, depth_to_globe_mm=gap,
                    crest_Y_mm=f_y, crest_Z_mm=f_z, crest_arc_mm=dist,
                    wall_direction_deg=angle))
        maxspan = max(exposed, key=lambda r:r['span_mm'])
        crown = max(exposed, key=lambda r:r['upper_z_mm'])
        report[side] = dict(visible_mm2=sum(r['span_mm'] for r in exposed)*.25,
                            max_opening_mm=maxspan['span_mm'], max_at_X_mm=maxspan['X_mm'],
                            high_Z_mm=crown['upper_z_mm'], high_at_X_mm=crown['X_mm'],
                            high_temporal_of_pupil_mm=abs(crown['X_mm'])-abs(pup),
                            visible_samples=len(exposed), sample_step_mm=.25)
    return rows, rim, report


def image(scene, spec, source):
    """Sample first hits and eye material assignments, not image brightness."""
    C = np.asarray(spec['center_mm'])
    U,V,N = np.asarray(spec['uvw'])
    D = spec['d_mm']
    root = Vector((C+D*N)*.001)
    size = spec['width_mm']/400.
    assert spec['projection'] == 'PERSP' and max(abs(np.asarray(spec['shift']))) < 1.e-8
    deps = bpy.context.evaluated_depsgraph_get()
    body = BVHTree.FromObject(scene.objects['Body'], deps)
    report, rows = {}, []
    for side, sign in [('R',-1),('L',1)]:
        obj = scene.objects['Eye.'+side]
        gl = BVHTree.FromObject(obj,deps)
        mesh = obj.data
        assert mesh.materials[0].name == 'Sclera'
        material = np.empty(len(mesh.polygons),np.int32)
        mesh.polygons.foreach_get('material_index',material)
        # First pole is the designed centre on this subject's globe.
        eye = np.array(mesh.vertices[0].co)*1000.-C
        u = 174.5 + (eye@U)*D/(D-eye@N)/size
        v = 161.  - (eye@V)*D/(D-eye@N)/size
        def code(x,y,check_skin=True):
            beam = Vector(((x-174.5)*U-(y-161.)*V)*size - D*N).normalized()
            point, _, face, depth = gl.ray_cast(root,beam,2.5)
            if point is None:
                return 0
            if check_skin:
                front = body.ray_cast(root,beam,2.5)[3]
                if front is not None and front < depth:
                    return 0
            return 1 if material[face] == 0 else 2
        def edge(x, anchor, step, iris_only=False):
            a, b = anchor, anchor+step
            def seen(y):
                return code(x,y,False)==2 if iris_only else code(x,y)>0
            assert seen(a) and not seen(b)
            for _ in range(16):
                m = (a+b)/2.
                if seen(m):
                    a = m
                else:
                    b = m
            return (a+b)*.5
        hi,lo = edge(u,v,-17.), edge(u,v,17.)
        i_hi,i_lo = edge(u,v,-17.,True),edge(u,v,17.,True)
        # Lateral offset and vertical coordinate in source-crop pixel units.
        # Cells are 0.25 x 0.25 px, centered either side of the two axes.
        area = np.zeros((2,2,2),np.int64)
        for i in range(-112,112):
            dx = (i+.5)*.25
            x = u + sign*dx
            for j in range(-60,60):
                dy = (j+.5)*.25
                hit = code(x,v+dy)
                if hit:
                    area[int(i>=0),int(j>=0),hit-1] += 1
        q = area / 16.
        report[side] = dict(pupil_px=[u,v], top_px=hi, bottom_px=lo, middle_span_px=lo-hi,
            visible_origin='left and upper crop edge per R09 camera, x outward from each pole',
            bare_iris_interval_px=[i_hi,i_lo], upper_cover_px=hi-i_hi, lower_white_gap_px=lo-i_lo,
            area_grid_step_px=.25, area_px2=float(q.sum()), iris_px2=float(q[:,:,1].sum()),
            sclera_px2=float(q[:,:,0].sum()), sclera_nasal_above_px2=float(q[0,0,0]),
            sclera_nasal_below_px2=float(q[0,1,0]), sclera_temporal_above_px2=float(q[1,0,0]),
            sclera_temporal_below_px2=float(q[1,1,0]))
        for dx in range(-18,23,2):
            x = u+sign*dx
            y = [v+t*.25 for t in range(-60,61) if code(x, v+t*.25)]
            top = edge(x,y[0],-17.) if y else ''
            bottom = edge(x,y[-1],17.) if y else ''
            rows.append(dict(state=source,side=side,lateral_px=dx,u_px=x,top_px=top,
                             bottom_px=bottom,height_px=bottom-top if y else ''))
    return rows,report


def measure(scene, mesh, geo, w, ref, base, out):
    v, t = geo['Body']
    sections_out, margins, projections = [], [], []
    result, archive = {}, {}
    for name, pts in [('neutral',v),('trial',w)]:
        assert np.array_equal(t,move(mesh,scene,pts,t))
        sec, rim, prop = sections(geo, pts, name, base, archive)
        sections_out += sec
        margins += rim
        rows, visible = image(scene,readj(ref/'cameras.json')['art_head'],name)
        projections += rows
        result[name] = dict(front_mm=prop, registered_crop=visible)
        print('EYE',name,prop,visible,flush=True)
    np.savez_compressed(out/'cuts.npz', **archive)
    write(out/'sections.csv', sections_out)
    write(out/'margins.csv', margins)
    write(out/'rays.csv', projections)
    writej(out/'measure.json',dict(results=result,code=objhash(HERE),cut_hash=objhash(out/'cuts.npz'),
          stations_hash=objhash(base/'F01-sample.csv'),
          camera_hash=objhash(ref/'cameras.json'),pose_hash=objhash(out/'pose.npz')))
