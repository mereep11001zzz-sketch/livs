"""布端の面積が大きく変わった全ての候補三角形を抽出し、実際の面と分ける。"""
from pathlib import Path
import csv
import json
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(HERE.parent),str(HERE)]
from control_sweep import read_values
from brow_release import read
from stance import shift
from anatomy import boundaries


def area(p,t):
    a,b,c=(p[t[:,i]] for i in range(3))
    return np.linalg.norm(np.cross(b-a,c-a),axis=1)*.5


def candidates(mesh):
    start=read(mesh.polygons,'loop_start',1,'i4').ravel()
    loop=read(mesh.loops,'vertex_index',1,'i4').ravel()
    sizes=np.diff(np.r_[start,len(loop)])
    assert np.isin(sizes,(3,4)).all()
    for size,choices in ((3,[(0,1,2)]),(4,[(0,1,2),(0,2,3),(1,2,3),(1,3,0)])):
        ids=np.flatnonzero(sizes==size)
        for j,sel in enumerate(choices):
            yield ids,j,loop[start[ids,None]+sel]


def main(current,out):
    out=Path(out)
    out.mkdir(exist_ok=True,parents=True)
    raw,latest=read_values(Path(current).resolve())
    a=raw['Trunks'].astype('f8')*1000.
    b=latest['Trunks'].astype('f8')*1000.
    scene=bpy.context.scene
    scene.frame_set(1)
    deps=bpy.context.evaluated_depsgraph_get()
    cloth=scene.objects['Trunks'].evaluated_get(deps)
    body=scene.objects['Body'].evaluated_get(deps)
    mesh=cloth.data
    mesh.calc_loop_triangles()
    m=read(mesh.loop_triangles,'vertices',3,'i4')
    obj=read(mesh.loop_triangles,'polygon_index',1,'i4').ravel()
    flagged=[]
    for ids,j,t in candidates(mesh):
        area_a=area(a,t)
        area_b=area(b,t)
        ratio=area_b/area_a
        for k in np.flatnonzero((ratio<.5)|(ratio>2.)):
            tri=t[k]
            old=a[tri].mean(axis=0)
            x,y,z=old
            lo,hi=boundaries(x,y-shift(x,z),z)
            flagged.append(dict(polygon=int(ids[k]),split=int(j),triangle=tuple(int(v) for v in sorted(tri)),
                                old_mm2=area_a[k],new_mm2=area_b[k],ratio=ratio[k],
                                old_hem_mm=lo,old_waist_mm=hi))
    ids=sorted({r['polygon'] for r in flagged})
    flagged_triangles={r['triangle'] for r in flagged}
    records=[]
    actual=set()
    for j in np.flatnonzero(np.isin(obj,ids)):
        tri=m[j]
        code=tuple(int(v) for v in sorted(tri))
        actual.add(code)
        p=b[tri]
        normal=Vector(np.cross(p[1]-p[0],p[2]-p[0])).normalized()
        point=p.mean(0)
        center=Vector(point)*.001
        ok,pos,n,_=cloth.ray_cast(center-normal*.00001,-normal,distance=.031)
        distance=(pos-center).length*1000. if ok else None
        hit,near,_,_=body.closest_point_on_mesh(center)
        assert hit
        records.append(dict(index=int(j),polygon=int(obj[j]),x=point[0],y=point[1],z=point[2],
                            flagged=int(code in flagged_triangles),triangle=code,inward_exit_mm=distance,
                            exit_dot=float(n.dot(normal)) if ok else None,body_gap_mm=(near-center).length*1000.))
    # 折り返し面の法線は布の端に沿って走る場合がある。体表法線に沿う横断を別に調べる。
    rim={r['polygon']:('hem' if r['old_hem_mm']<r['old_waist_mm'] else 'belt') for r in flagged}
    for row in records:
        row['rim']=rim[row['polygon']]
        for mm in (4,10):
            z=row['z']+(mm if row['rim']=='hem' else -mm)
            point=Vector((row['x'],row['y'],z))*.001
            ok,inside,n,_=body.closest_point_on_mesh(point)
            assert ok
            # 両腿が近い内側では遠方からの線が反対側の布に先に当たる。肌側から始める。
            ok1,q,inner,_=cloth.ray_cast(inside+n*.00001,n,distance=.018)
            ok2,p,outer,_=cloth.ray_cast(q+n*.00001,n,distance=.012) if ok1 else (False,None,None,None)
            if ok1 and ok2 and inner.dot(n)<0. and outer.dot(n)>0. and (p-point).length<.010:
                row[f'through_{mm}_mm']=(q-p).length*1000.
                row[f'inner_to_body_{mm}_mm']=(q-inside).length*1000.
            else:
                row[f'through_{mm}_mm']=None
                row[f'inner_to_body_{mm}_mm']=None
    for row in flagged:
        row['used']=int(row['triangle'] in actual)
    def save(key,rows):
        with (out/(key+'.csv')).open('w',encoding='utf-8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
            w.writeheader()
            w.writerows(rows)
    save('fabric-candidates',flagged)
    save('fabric-used',records)
    def extent(rows,key):
        values=[r[key] for r in rows if r[key] is not None]
        return [min(values),max(values)] if values else None
    result={'below_half_or_above_double':len(flagged),'unique_polygons':len(ids),
            'warning_used_in_current_split':len(actual & flagged_triangles),'used_on_those_polygons':len(records),
            'flagged_range':{k:extent(flagged,k) for k in ('old_mm2','new_mm2','ratio','old_hem_mm','old_waist_mm')},
            'triangulated_range':{k:extent(records,k) for k in ('x','y','z','inward_exit_mm','exit_dot','body_gap_mm')},
            'inward_misses':sum(r['inward_exit_mm'] is None for r in records)}
    result['edge_position_counts']={k:sum(v==k for v in rim.values()) for k in ('hem','belt')}
    result['normal_to_body']={f'{mm}_mm':{'misses':sum(r[f'through_{mm}_mm'] is None for r in records),
                                          'thickness_mm':extent(records,f'through_{mm}_mm'),
                                          'gap_mm':extent(records,f'inner_to_body_{mm}_mm')}
                              for mm in (4,10)}
    (out/'fabric.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(result)


if __name__=='__main__':
    main(*sys.argv[sys.argv.index('--')+1:])
