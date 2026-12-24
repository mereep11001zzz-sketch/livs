"""Read a frozen DV01 study in Blender. Use actual retessellation after every trial.

Writes temporary evaluation arrays to the indicated scratch directory only.
All settings are relative to the same neutral shape, never incremental poses.
"""
import argparse
import contextlib
import sys
from pathlib import Path
import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
DV=HERE.parent
sys.path[:0]=[str(HERE),str(DV/'shared'),str(DV/'qa')]
from studio import open_file,readj,writej,objhash,switchview,evaluation,signature
from uniform import lighting,clay
from finish_probe import shape
from lid_motion import eye,check_basis,DEFAULT
from lid_rim import design,deform,PROBES
import audit

CONDITIONS=('rest','right','left','lower','upper','raised','partial25','partial55',
            'partial78','partial90','close_test','combined')


def local_indices(v,t,pid):
    # Any triangle whose box intersects an open neighbourhood of the two eyes.
    # Every changed triangle and both globes must be strictly inside the box.
    z=eye(pid,'R')[3][2]
    lo=np.array([-76.,eye(pid,'R')[3][1]-52.,z-43.])
    hi=np.array([76.,eye(pid,'R')[3][1]+54.,z+43.])
    hit=np.ones(len(t),bool)
    for col in range(3):
        q=v[:,col][t]
        hit &= (np.min(q,1)<=hi[col])&(np.max(q,1)>=lo[col])
    return hit,lo,hi


def move(mesh,scene,v,expected_t):
    buf=np.ascontiguousarray(.001*v,dtype='<f4')
    mesh.vertices.foreach_set('co',buf.ravel())
    mesh.update()
    bpy.context.view_layer.update()
    w,t=evaluation(scene.objects['Body'],bpy.context.evaluated_depsgraph_get())
    assert np.array_equal(w,v) and expected_t.shape==t.shape
    return t


def frozen(scene,ref):
    graph=bpy.context.evaluated_depsgraph_get()
    ob=scene.objects['Body']
    assert not ob.modifiers and np.array_equal(np.asarray(ob.matrix_world),np.eye(4))
    neutral=shape(scene)
    data=bpy.data.meshes.new_from_object(ob.evaluated_get(graph),
                         preserve_all_data_layers=True,depsgraph=graph)
    ob.data=data
    assert data.shape_keys is None
    bpy.context.view_layer.update()
    assert shape(scene)==neutral
    geom={}
    for name,record in ref['frames']['1'].items():
        geom[name]=evaluation(scene.objects[name],graph)
        assert signature(*geom[name])['geometry_sha256']==record['geometry_sha256']
    return data,neutral,geom


def normals(v,tris):
    a,b,c=v[tris].transpose(1,0,2)
    n=np.cross(b-a,c-a)
    area=np.linalg.norm(n,axis=1)
    return n/np.maximum(area,1.e-30)[:,None],area*.5


def count_pairs(report):
    result={k:report[k]['pairs'] for k in audit.KIND}
    if audit.problem_counts(report):
        result['examples']=report
    return result


def inspect(lib,globes,pid,v,t,w,t2):
    moved=(w!=v).any(1)
    changed=moved[t2].any(1)|(t!=t2).any(1)
    assert np.array_equal(v[:,0],w[:,0])
    select,lo,hi=local_indices(w,t2,pid)
    assert not (changed&~select).any()
    def inside(p):
        if len(p):
            assert (p.min(0)>lo+.001).all() and (p.max(0)<hi-.001).all()
    inside(w[t2[changed]].reshape(-1,3))
    for obj in globes.values():
        inside(obj.p)
    # Retessellated quads are compared in new vertex order at both positions.
    # The physical intersection test always uses actual new triangles.
    tris=t2[changed]
    result=dict(changed_triangles=int(changed.sum()),local_triangles=int(select.sum()),
                retessellated_triangles=int((t!=t2).any(1).sum()),
                changed_vertices=int(moved.sum()),unchanged_vertices=int((~moved).sum()),
                changed_X=0,box_mm=[lo.tolist(),hi.tolist()])
    if changed.any():
        n0,a0=normals(v,tris)
        n1,a1=normals(w,tris)
        angle=np.degrees(np.arccos(np.sum(n0*n1,1).clip(-1,1)))
        result.update(max_face_turn_deg=float(angle.max()),face_turns_gt90=int((angle>90).sum()),
                      min_face_area_mm2=float(a1.min()),min_area_ratio=float((a1/a0).min()),
                      degenerate=int(np.count_nonzero(a1<=0)))
    with contextlib.closing(audit.Mesh(lib,w,t2[select])) as skin:
        result['body']=count_pairs(skin.inspect(skin))
        for side,globe in globes.items():
            pair=count_pairs(skin.inspect(globe))
            dist,ix=skin.distance(globe.p)
            pair['min_from_globe_vertex_mm']=float(dist.min())
            pair['globe_vertex']=int(np.argmin(dist))
            pair['body_triangle']=int(np.flatnonzero(select)[ix[dist.argmin()]])
            result[side]=pair
    result['problem_pairs']=sum(result[k][i] for k in ('body','R','L') for i in audit.KIND)
    return result


def properties(v,pid,rev,base):
    invalid=0
    for bad in ({'closure':-0.2},{'low_mm':[0,1,np.inf]},{'up_mm':[0,4,.3]},
                {'sides':['centre']},{'closure':1.1},{'sides':[]}):
        try:
            deform(v,pid,rev,bad,base)
        except ValueError:
            invalid+=1
    assert invalid==6
    a=deform(v,pid,rev,design('right'),base)[0]
    b=deform(v,pid,rev,design('left'),base)[0]
    ab=deform(a,pid,rev,design('left'),base)[0]
    ba=deform(b,pid,rev,design('right'),base)[0]
    both=deform(v,pid,rev,design('raised'),base)[0]
    assert np.array_equal(ab,ba) and np.array_equal(ab,both)
    assert np.array_equal(a[v[:,0]<=0],v[v[:,0]<=0]) and np.array_equal(b[v[:,0]>=0],v[v[:,0]>=0])
    assert ((a!=v).any(1)^(b!=v).any(1)).sum()==(both!=v).any(1).sum()
    assert np.array_equal(deform(v,pid,rev,design('rest'),base)[0],v)
    return dict(invalid_inputs_rejected=invalid,opposite_unchanged=True,
                bilateral_equals_both_orders=True,rest_exact_from_base=True)


def test(study,folder,cache,base,names,fold=None):
    r=readj(study/'readback.json')
    pid,rev=r['person'],r['revision']
    assert r['blend_sha256']==objhash(study/'study.blend')
    assert r['cameras_sha256']==objhash(study/'cameras.json')
    scene=open_file(study/'study.blend')
    scene.frame_set(1)
    mesh,neutral,geom=frozen(scene,r)
    v,t=geom['Body']
    info=dict(person=pid,revision=rev,blender=bpy.app.version_string,frame=1,
              study_sha256=r['blend_sha256'],cameras_sha256=r['cameras_sha256'],
              basis={s:check_basis(eye(pid,s),geom['Eye.'+s][0]) for s in ('R','L')},
              sweep_sha256=objhash(base/(pid+'-sweep.csv')),
              recipe_sha256=objhash(HERE/'lid_motion.py'),kernel_sha256=objhash(DV/'qa'/'mesh_check.cpp'),
              material_indices_and_neutral_geometry=neutral,
              isolation=(fold.properties if fold else properties)(v,pid,rev,base),cases={})
    if fold:
        info['fold_inputs']={f:objhash(base/f) for f in ('fold-candidates.csv',pid+'-sample.csv')}
        info['fold_sha256']=objhash(HERE/'fold_control.py')
    elif any(k in PROBES for k in names):
        info['alternative_sha256']=objhash(HERE/'lid_rim.py')
    folder.mkdir(parents=True,exist_ok=True)
    cache.mkdir(parents=True,exist_ok=True)
    with audit.kernel(None) as lib,contextlib.ExitStack() as stack:
        globes={s:stack.enter_context(contextlib.closing(audit.Mesh(lib,*geom['Eye.'+s]))) for s in ('R','L')}
        for name in names:
            controls=(fold.design if fold else design)(name)
            w,checks=(fold.deform if fold else deform)(v,pid,rev,controls,base)
            t2=move(mesh,scene,w,t)
            report=inspect(lib,globes,pid,v,t,w,t2)
            if name=='rest':
                assert not report['changed_triangles'] and not report['changed_vertices']
            ix=np.flatnonzero((w!=v).any(1))
            it=np.flatnonzero((t2!=t).any(1))
            # Scratch sparse result includes the Blender tessellation. The
            # report identifies the complete mesh for subsequent reconstruction.
            np.savez_compressed(cache/(name+'.npz'),iv=ix,p=w[ix],it=it,t=t2[it])
            info['cases'][name]=dict(controls=controls,checks=checks,audit=report,
                  geometry=signature(w,t2),vertices_sha256=audit.array_digest(w),
                  triangles_sha256=audit.array_digest(t2))
            print('PROBE',pid,name,len(ix),len(it),report['problem_pairs'],
                  report.get('face_turns_gt90',0),round(report.get('min_area_ratio',1),5),
                  round(report['R']['min_from_globe_vertex_mm'],6),flush=True)
    assert np.array_equal(t,move(mesh,scene,v,t)) and shape(scene)==neutral
    for k,(a,b) in geom.items():
        c,d=evaluation(scene.objects[k],bpy.context.evaluated_depsgraph_get())
        assert np.array_equal(a,c) and np.array_equal(b,d)
    info['all_layers_exact_after_reset']=True
    assert r['blend_sha256']==objhash(study/'study.blend')
    writej(folder/'check.json',info)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('study',type=Path)
    ap.add_argument('folder',type=Path)
    ap.add_argument('cache',type=Path)
    ap.add_argument('--template',type=Path,default=DEFAULT)
    ap.add_argument('--cases',nargs='+')
    ap.add_argument('--fold',action='store_true')
    opt=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    fold=None
    if opt.fold:
        import fold_control as fold
    names=opt.cases or (list(fold.PROBES) if fold else CONDITIONS)
    test(opt.study.resolve(),opt.folder.resolve(),opt.cache.resolve(),opt.template.resolve(),names,fold)
