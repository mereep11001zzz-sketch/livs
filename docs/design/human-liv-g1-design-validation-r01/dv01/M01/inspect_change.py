"""第4稿と第5稿を別々に開き、鼻と唇の検討領域外を比較する。"""
from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from profiles import ray


def band_report(body):
    # 口角付近では上下唇の極と頬の境界が不明瞭。前面の点列の判定は |X|≤24 mm まで。
    x = np.arange(-24.,24.1,4.)
    z = np.arange(1595.,1631.01,.25)
    y = np.array([[ray(body,(u,219.,w),(0,-1,0),1) for w in z] for u in x])
    if not np.isfinite(y).all():
        raise ValueError('口唇部の断面に欠測')
    reports = {}
    for u,line in zip(x,y):
        groove = np.where((z>=1611.)&(z<=1617.))[0]
        i = groove[np.argmin(line[groove])]
        top = np.where((z>=z[i]+1.)&(z<=1625.))[0]
        k = top[np.argmax(line[top])]
        low = np.where((z>=1602.)&(z<=z[i]-1.))[0]
        w = low[np.argmax(line[low])]
        # 中央の 16〜76% を 5 ポイント刻みで採り、傾きを最小二乗近似。
        h = z[i]+np.arange(.16,.77,.05)*(z[k]-z[i])
        angle = np.rad2deg(np.arctan(np.polyfit(h-h[0],np.interp(h,z,line),1)[0]))
        stats = dict(seam_z=z[i],upper_z=z[k],rise=z[k]-z[i],seam_y=line[i],upper_y=line[k],
                     upper_deg=angle,lower_z=z[w],lower_y=line[w],upper_minus_lower_y=line[k]-line[w],
                     depth=line[k]-line[i])
        reports[str(int(u))] = {key:round(float(a),5) for key,a in stats.items()}
    nz = np.arange(1628.,1644.01,.5)
    ny = np.array([ray(body,(0.,219.,w),(0,-1,0),1) for w in nz])
    return dict(x_mm=x.tolist(),z_mm=z.tolist(),y_mm=y.round(5).tolist(),section=reports,
                nasal_center_z_mm=nz.tolist(),nasal_center_y_mm=ny.round(5).tolist())


def snapshot(mesh, is_skin):
    v = np.empty((len(mesh.vertices),3),'<f4')
    mesh.vertices.foreach_get('co',v.ravel())
    if is_skin:
        c = np.empty(len(v),'<f4')
        mesh.attributes['Clay'].data.foreach_get('value',c)
        v = np.column_stack([v,c])
        x,y,z = (v[:,:3]*1000.).T
        keep = ~((np.abs(x)<55.)&(y>120.)&(z>1585.)&(z<1668.))
    else:
        keep = np.ones(len(v),bool)
    # 形の変更で頂点番号がずれるため、領域外の座標と明度をソートし、その順位で面も照合。
    ids = np.flatnonzero(keep)
    order = ids[np.lexsort(v[ids].T)]
    ordered = v[order]
    if np.any(np.all(ordered[1:]==ordered[:-1],axis=1)):
        raise ValueError('領域外の点を座標順で区別できない')
    rank = np.full(len(v),-1,'<i4')
    rank[order] = np.arange(len(order))
    vertices = sha256(ordered.tobytes()).hexdigest()
    m = len(mesh.polygons)
    loops = np.empty(len(mesh.loops),'<i4')
    start = np.empty(m,'<i4')
    mat = np.empty(m,'<i4')
    mesh.loops.foreach_get('vertex_index',loops)
    mesh.polygons.foreach_get('loop_start',start)
    mesh.polygons.foreach_get('material_index',mat)
    counts = np.diff(np.append(start,len(loops)))
    result = dict(vertex_count=len(ids),vertex_sha256=vertices,polygons={})
    for n in np.unique(counts):
        valid = counts==n
        f = rank[loops[start[valid,None]+np.arange(n)]]
        take = np.all(f>=0,axis=1)
        f = f[take]
        # 最小順位を先頭に巡回し、面の向きと材質番号を保つ。
        idx = (np.argmin(f,axis=1)[:,None]+np.arange(n))%n
        f = np.column_stack([np.take_along_axis(f,idx,axis=1),mat[valid][take]])
        digest = sha256(f[np.lexsort(f.T)].tobytes()).hexdigest()
        result['polygons'][str(n)] = {'count':len(f),'sha256':digest}
    return result


def sample(path):
    sha = sha256(path.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    scene = bpy.context.scene
    result = dict(filename=path.name,sha256=sha,poses={})
    coords = {}
    for frame in (1,2):
        scene.frame_set(frame)
        graph = bpy.context.evaluated_depsgraph_get()
        objects = {}
        for name in ('Body','Trunks','Eye.L','Eye.R'):
            ob = scene.objects[name].evaluated_get(graph)
            if not np.allclose(np.array(ob.matrix_world),np.eye(4)):
                raise ValueError('座標系を確認 '+name)
            if name=='Body':
                uvw = np.empty((len(ob.data.vertices),3),'<f4')
                ob.data.vertices.foreach_get('co',uvw.ravel())
                coords[str(frame)] = uvw.astype(float)*1000.
            if frame==1 and name=='Body':
                result['lip'] = band_report(ob)
            objects[name] = snapshot(ob.data,name=='Body')
        result['poses'][str(frame)] = objects
    return result,coords


def fringe(src,dest):
    # 最初の |X| 40 mm までの見込みより、口角の起伏の裾がわずかに広い。
    # 範囲外の差を捨てず、40〜55 mm の両脇で最近傍「頂点」距離も両向きに報告する。
    x,y,z = src.T
    keep = (np.abs(x)>=40.)&(np.abs(x)<55.)&(y>120.)&(z>1585.)&(z<1668.)
    selected = src[keep]
    delta = cKDTree(dest).query(selected)[0]
    larger = {str(k):int(np.sum(delta>k)) for k in (0.,.0001,.001,.01,.1)}
    return dict(tested=len(selected),counts_above_mm=larger,max_mm=round(float(delta.max()),7),
                at_mm=selected[np.argmax(delta)].round(5).tolist())


def main(previous, current, output):
    (old,a),(new,b) = (sample(Path(p).resolve()) for p in (previous,current))
    edge = {f:dict(previous_to_current=fringe(a[f],b[f]),
                   current_to_previous=fringe(b[f],a[f])) for f in ('1','2')}
    if old['sha256']==new['sha256'] or old['lip']==new['lip']:
        raise ValueError('別々の稿を指定すること')
    if old['poses']!=new['poses']:
        raise ValueError('比較する領域の外にも差がある')
    result = dict(previous=old,current=new,match_outside=True,fringe=edge,
                  method='Frame 1 and 2. Body: exclude |X|<55, Y>120, 1585<Z<1668 mm. '
                         'Compare sorted vertex coordinates, Body Clay, oriented polygons with '
                         'all vertices retained and material indices. Whole eyes and trunks. '
                         'Lip: +Y first surface at 0.25 mm step, frame 1 only.')
    out = Path(output)
    out.write_text(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8')
    print('OUTSIDE MATCH',old['poses']['1']['Body']['vertex_count'],flush=True)


if __name__=='__main__':
    main(*sys.argv[sys.argv.index('--')+1:])
