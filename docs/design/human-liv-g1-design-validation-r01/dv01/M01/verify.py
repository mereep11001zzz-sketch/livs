"""保存原本を別プロセスで評価し、両姿勢、内部中心、眼窩間隔を確認する。"""
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ocular import clearance
from pose import rotate
import brow_control as bc
from brow_release import read, ANCHORS
import orbit_control as oc
from orbit_release import DESIGN
import support_release as support
import junction_release as junction
from junction_release import REVISION


def vertex_fans(m):
    """各頂点を囲む面が一周で閉じることを検査。辺を共有しない点接触を検出する。"""
    n = len(m.vertices)
    start = np.empty(len(m.polygons), 'i4')
    m.polygons.foreach_get('loop_start', start)
    end = np.r_[start[1:], len(m.loops)] - 1
    center = np.empty(len(m.loops), 'i4')
    m.loops.foreach_get('vertex_index', center)
    before = np.roll(center, 1)
    after = np.roll(center, -1)
    before[start] = center[end]
    after[end] = center[start]
    key = center.astype('i8') * n
    incoming = key + before
    outgoing = key + after
    i, j = np.argsort(incoming), np.argsort(outgoing)
    ordered = incoming[i]
    if np.any(ordered[1:] == ordered[:-1]) or not np.array_equal(ordered, outgoing[j]):
        raise RuntimeError(f'{m.name} に辺の重複または面の向きの不整合があります。')
    # ループの直後の辺を逆向きに使う隣の面を求め、頂点を一巡する。
    successor = np.empty(len(center), 'i4')
    successor[j] = i
    count = np.bincount(center, minlength=n)
    if np.any(count < 3):
        raise RuntimeError(f'{m.name} に面不足の頂点があります。')
    initial = i[np.cumsum(count)-count]
    current = initial.copy()
    degree = np.zeros_like(count)
    for step in range(1, int(count.max())+1):
        current = successor[current]
        done = (current == initial) & (degree == 0)
        degree[done] = step
    return int(np.count_nonzero(degree != count))


def evaluated(ob):
    m=ob.data
    assert not ob.hide_render
    coordinates=np.empty((len(m.vertices),3),'f4')
    m.vertices.foreach_get('co',coordinates.ravel())
    V=coordinates.astype('f8')*1000.
    assert np.isfinite(V).all()
    edge=np.empty(len(m.loops),'i4')
    m.loops.foreach_get('edge_index',edge)
    bad=int(np.sum(np.bincount(edge,minlength=len(m.edges))!=2))
    chi=len(V)-len(m.edges)+len(m.polygons)
    assert bad==0 and chi==(-2 if ob.name=='Trunks' else 2)
    endpoints=np.empty((len(m.edges),2),'i4')
    m.edges.foreach_get('vertices',endpoints.ravel())
    adjacency=coo_matrix((np.ones(len(endpoints),'i1'),endpoints.T),shape=(len(V),len(V)))
    count=int(connected_components(adjacency,directed=False,return_labels=False))
    assert count==1
    split=vertex_fans(m)
    assert split==0,(m.name,split)
    info={
        'vertices':len(V),'edges':len(m.edges),'faces':len(m.polygons),
        'non_two_face_edges':bad,'split_vertex_fans':split,'components':count,'euler':chi,
        'min_mm':V.min(axis=0).tolist(),'max_mm':V.max(axis=0).tolist(),
    }
    return V,info


def polygons(m):
    start=np.empty(len(m.polygons),'i4')
    m.polygons.foreach_get('loop_start',start)
    counts=np.diff(np.r_[start,len(m.loops)])
    assert np.isin(counts,(3,4)).all()
    index=np.empty(len(m.loops),'i4')
    m.loops.foreach_get('vertex_index',index)
    return tuple(index[start[counts==k,None]+np.arange(k)] for k in (4,3))


def inside(ob,p):
    rays=([1.,.182,.37],[-.31,1.,.13],[.21,-.23,1.])
    pos=Vector(p)*.001
    ok,hit,normal,_=ob.closest_point_on_mesh(pos)
    assert ok
    votes=0
    for direction in rays:
        u=Vector(direction).normalized()
        hit_ray,_,n,_=ob.ray_cast(pos,u,distance=4.)
        votes+=int(hit_ray and n.dot(u)>0.)
    return votes,(pos-hit).length*1000.


def centers(ob,marks,frame):
    pts=marks['joints'].copy()
    if frame==2:
        pts.update(marks['joints_A'])
    for group in ('fingers','toes'):
        for name,rows in marks['extra'][group].items():
            if frame==2 and group=='fingers':
                rows=rotate(np.asarray(rows),np.ones(len(rows)))
            pts.update({f'{group}.{name}.{k}':v for k,v in enumerate(rows)})
    results={key:inside(ob,pt) for key,pt in pts.items()}
    outside=[k for k,(votes,_) in results.items() if votes<2]
    if outside:
        raise RuntimeError(f'支持点が体表の外側 {outside}')
    nearest=min(results,key=lambda k: results[k][1])
    return {'tested':len(pts),'outside_by_exit_majority':outside,
            'nearest':nearest,'nearest_mm':round(results[nearest][1],5),
            'min_exit_votes':min(v for v,_ in results.values())}


def main():
    path=Path(bpy.data.filepath)
    marks=json.loads(path.with_name('landmarks.json').read_text(encoding='utf-8'))
    scene=bpy.context.scene
    assert scene['revision']==marks['revision']==REVISION
    log=json.loads(path.with_name('brow-r06.json').read_text())
    assert log['base_source_sha256']==bc.BASE and log['revision']==oc.VERSION
    with np.load(path.with_name('brow-r06.npz'),allow_pickle=False) as patch:
        ids,old,new=[patch[key] for key in ('id','old_m','new_m')]
    assert (bc.digest(ids),bc.digest(old),bc.digest(new))==(log['index_sha256'],log['before_sha256'],log['after_sha256'])
    local=json.loads(path.with_name('orbit-r07.json').read_text())
    assert local['revision']==support.VERSION and local['design']==DESIGN
    assert local['base_source_sha256']==oc.BASE and local['pose_keys_sha256_before']==oc.POSE
    with np.load(path.with_name('orbit-r07.npz'),allow_pickle=False) as patch:
        orbit_ids,orbit_before,orbit_after=[patch[key] for key in ('id','old_m','new_m')]
    assert (bc.digest(orbit_ids),bc.digest(orbit_before),bc.digest(orbit_after))==(
        local['index_sha256'],local['before_sha256'],local['after_sha256'])
    assert not np.intersect1d(ids,orbit_ids).size
    assert np.array_equal(orbit_before[:,::2],orbit_after[:,::2]) and np.all(orbit_before[:,1]!=orbit_after[:,1])
    m=scene.objects['Body'].data
    junction.topology(m,junction.EXPECTED['Clay'])
    final=json.loads(path.with_name('junction-r09.json').read_text())
    assert final['revision']==REVISION and final['base_revision']==support.REVISION
    assert final['base_sha256']==junction.BASE and final['applied']==list(junction.SELECTED)
    latest={key.name:read(key.data) for key in m.shape_keys.key_blocks}
    latest['Clay']=read(m.attributes['Clay'].data,'value',1)
    assert np.array_equal(latest['Standing'],read(m.vertices))
    with np.load(path.with_name('junction-r09.npz'),allow_pickle=False) as pack:
        stage8={key:junction.previous(v,key,pack,final) for key,v in latest.items()}
    current=json.loads(path.with_name('support-r08.json').read_text())
    assert current['revision']==support.REVISION and current['base']==support.BASE and current['design']==support.DESIGN
    with np.load(path.with_name('support-r08.npz'),allow_pickle=False) as source:
        delta={k:source[k] for k in source.files}
    shorts=read(scene.objects['Trunks'].data.vertices,expected=support.AFTER['Trunks'])
    support.previous(shorts,'Trunks',delta,current)
    stage7={'Standing':support.previous(stage8['Standing'],'Standing',delta,current)}
    faceids=final['face_vertex_ids_unchanged']
    assert faceids=={k:v['id'] for k,v in current['face_vertices'].items()}
    replay=junction.calc(stage7,stage8,faceids,junction.controls.weights(junction.SELECTED))
    assert all(np.array_equal(replay[key],latest[key]) for key in replay)
    for key in m.shape_keys.key_blocks:
        changed=stage8[key.name]
        a=support.previous(changed,key.name,delta,current)
        assert bc.digest(a)==local['pose_keys_sha256_after'][key.name]
        assert np.array_equal(a[orbit_ids],orbit_after)
        a[orbit_ids]=orbit_before
        assert bc.digest(a)==oc.POSE[key.name]==log['pose_keys_sha256_after'][key.name]
        if key.name=='Standing':
            recalculated,changed,guards=oc.patch(a,DESIGN)
            assert np.array_equal(changed,orbit_ids) and np.array_equal(recalculated[orbit_ids],orbit_after)
            assert guards==local['aperture_and_socket']
        assert np.array_equal(a[ids],new)
        a[ids]=old
        assert bc.digest(a)==bc.POSE[key.name]
    assert not bpy.data.libraries and not list(bpy.utils.blend_paths(absolute=True))
    names=('Body','Eye.R','Eye.L','Trunks')
    assert {o.name for o in scene.objects if o.type=='MESH'}==set(names)
    assert 'Trunks' in bpy.data.collections['Underwear'].objects
    record={'revision':scene['revision'],'external_paths':0,'poses':{},
            'eye_separation_lower_mm':{},'support_centers':{}}
    for frame in (1,2):
        scene.frame_set(frame)
        dg=bpy.context.evaluated_depsgraph_get()
        info,vertices={},{}
        for name in names:
            ob=bpy.data.objects[name].evaluated_get(dg)
            vertices[name],info[name]=evaluated(ob)
        V=vertices['Body']
        assert abs(V[:,2].max()-1800.)<.005 and abs(V[:,2].min())<.005
        if frame==1:
            base=V.copy()
        else:
            assert np.abs(V[:,0]).max()>600.
            assert np.allclose(base[base[:,2]>1520.],V[base[:,2]>1520.])
        body=scene.objects['Body'].evaluated_get(dg)
        tag='Standing' if frame==1 else 'A'
        coords=read(body.data.vertices,expected=final['changes'][tag]['evaluated'])
        assert np.max(np.abs(coords-read(m.shape_keys.key_blocks[tag].data)))<2.e-7
        assert np.array_equal(vertices['Trunks'],shorts.astype('f8')*1000.)
        for name,row in current['face_vertices'].items():
            assert np.max(abs(V[row['id']]-marks['face'][name]))<.001
        junction.topology(body.data,junction.EXPECTED['Clay'])
        for name,i in ANCHORS.items():
            assert np.max(abs(V[i]-marks['face'][name]))<.001
        Q,T=polygons(body.data)
        gaps={}
        for side,name in ((1.,'Eye.R'),(-1.,'Eye.L')):
            gaps[name]=clearance(V,Q,T,side,vertices[name])
            assert gaps[name]>.08,(name,gaps[name])
        record['eye_separation_lower_mm'][str(frame)]=gaps
        record['support_centers'][str(frame)]=centers(body,marks,frame)
        record['poses'][str(frame)]=info
    record['local_edit_verified']={k:final['changes'][k]['evaluated'] for k in ('Standing','A')}
    record['junction_r09_raw']=junction.EXPECTED
    record['reversed_to_r08']=junction.INITIAL
    record['junction_replayed']=True
    record['support_r08_raw']=support.AFTER
    record['reversed_to_r07']=support.POSE
    record['face_vertices_checked']=len(current['face_vertices'])
    if '--' in sys.argv:
        Path(sys.argv[sys.argv.index('--')+1]).write_text(json.dumps(record,indent=2)+'\n')
    print('M01 REOPEN OK',scene['revision'],record['eye_separation_lower_mm'])


if __name__=='__main__':
    main()
