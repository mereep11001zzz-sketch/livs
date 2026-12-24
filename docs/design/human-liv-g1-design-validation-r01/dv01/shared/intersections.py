"""Locate and check the intersections of the stored proposal polylines and Body sections.

The planes are finite-precision instructions. The polylines do not represent tissue volumes.
"""
import argparse
import csv
from pathlib import Path

import numpy as np
from checkpoint import profiles
from cut import table, json_save, inside
from identity import readj, digest

TOL = 0.000001


def route_cut(points, c, normal):
    """Retain vertices touching the plane once. Mark any coplanar spans separately."""
    gap = (points-c) @ normal
    on = np.abs(gap) <= TOL
    for i in np.nonzero(on)[0]:
        paired = (i > 0 and on[i-1]) or (i+1 < len(on) and on[i+1])
        yield float(i), points[i], ('coplanar_vertex' if paired else 'vertex')
    for i in np.nonzero((gap[:-1]*gap[1:] < 0) & ~on[:-1] & ~on[1:])[0]:
        f = -gap[i]/(gap[i+1]-gap[i])
        yield float(i+f), points[i]+f*(points[i+1]-points[i]), 'cross'


def gap_to_edge(uv, loop):
    v = loop-uv
    edge = np.roll(loop,-1,axis=0)-loop
    t = -np.sum(v*edge,axis=1)/np.maximum(1e-20,np.sum(edge*edge,axis=1))
    return float(np.min(np.linalg.norm(v+np.clip(t,0,1)[:,None]*edge,axis=1)))


def sweep(root, dest):
    d = root / 'internal'
    reading = readj(d/'readback.json')
    source = readj(d/'paths.json')
    geom = readj(root/'measure/sections-1.json')['body_geometry_sha256']
    assert digest(root/'study.blend') == reading['study_sha256']
    assert readj(root/'readback.json')['frames']['1']['Body']['geometry_sha256'] == geom
    assert digest(d/'paths.json') == reading['paths_sha256']
    routes = source['routes']
    sections = profiles(root)
    with (d/'path-clearance.csv').open(encoding='utf8') as f:
        record = {r['name']:r for r in csv.DictReader(f)}
    assert len(record)==len(routes)
    margins = []
    max_drift = np.sqrt(3.)*reading['max_component_error_mm']
    for r in routes:
        name = r['name']
        points = np.array(r['points'],dtype=float)
        steps = np.linalg.norm(np.diff(points,axis=0),axis=1)
        specs = record[name]
        count = np.maximum(1,np.ceil(steps/4.)).astype(int)
        assert count.sum()+1 == int(specs['n'])
        gap = float(specs['min_skin_clearance_mm'])
        longest = float(np.max(steps / count))
        half_max = longest*.5
        # Restrict the claim to a sensitivity estimate. The closest surface was evaluated
        # by Blender and is not exact arithmetic. Allow an additional 0.01 mm margin.
        lower = gap - half_max - max_drift - .00005 - .01
        margins.append(dict(name=name,layer=r['layer'],n=int(specs['n']),worst_sample_mm=gap,
                            max_distance_to_station_mm=round(half_max,6),readback_budget_mm=round(max_drift,7),
                            additional_guard_mm=.01005,conditional_bound_mm=round(lower,6)))
    dest.mkdir(parents=True,exist_ok=True)
    table(dest/'segment-margins.csv',margins)
    hits=[]
    for key,(plane,loops) in sections.items():
        o=np.array(plane['center'])
        uvn=np.array([plane['u'],plane['v'],plane['normal']])
        for r in routes:
            for t,p,kind in route_cut(np.array(r['points']),o,uvn[2]):
                a=(p-o) @ uvn.T
                u,v,z=a
                uu=a[:2]
                containers=[i for i,q in enumerate(loops) if inside(q,uu)]
                clearance=min(gap_to_edge(uu,q) for q in loops)
                hits.append(dict(plane=key,layer=r['layer'],name=r['name'],event=kind,
                              path_vertex_parameter=round(t,7),x_mm=round(p[0],5),y_mm=round(p[1],5),z_mm=round(p[2],5),
                              u_mm=round(u,5),v_mm=round(v,5),plane_offset_mm=round(z,8),
                              enclosing_set=' '.join(map(str,containers)),
                              in_body=len(containers)%2==1,nearest_planar_edge_mm=round(clearance,5)))
    table(dest/'crossings.csv',hits)
    failures=[r for r in hits if not r['in_body']]
    out=dict(study_sha256=reading['study_sha256'], geometry_sha256=geom,
             planes=len(sections), planes_with_crossing=len(set(r['plane'] for r in hits)),
             paths=len(routes),intersecting_paths=len(set(r['name'] for r in hits)),
             events=len(hits),coplanar_vertices=sum(r['event']=='coplanar_vertex' for r in hits),
             outside=failures,minimum_planar_edge_mm=min(r['nearest_planar_edge_mm'] for r in hits),
             lowest_segment_bound=min(margins,key=lambda v:v['conditional_bound_mm']),
             scope='Natural pose centreline proposals only. Coplanar spans are recorded by vertices. No tissue radii, mechanics or exclusion between paths.')
    json_save(dest/'summary.json',out)
    print(source['person'],out['events'],len(failures),out['lowest_segment_bound'])
    return out


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('root',type=Path)
    ap.add_argument('dest',type=Path)
    a=ap.parse_args()
    sweep(a.root,a.dest)
