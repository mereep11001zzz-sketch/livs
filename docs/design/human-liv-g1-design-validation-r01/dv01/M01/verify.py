"""別プロセスで原本を開いて姿勢、閉鎖辺、外部参照、物体数を確認する。"""
import json
from pathlib import Path
import sys

import bpy
import numpy as np


def main():
    path = Path(bpy.data.filepath)
    marks = json.loads(path.with_name('landmarks.json').read_text(encoding='utf-8'))
    sc = bpy.context.scene
    assert sc['revision'] == marks['revision']
    assert not bpy.data.libraries and not list(bpy.utils.blend_paths(absolute=True))
    names = ('Body','Eye.R','Eye.L','Trunks')
    assert {o.name for o in sc.objects if o.type=='MESH'} == set(names)
    assert 'Trunks' in bpy.data.collections['Underwear'].objects
    report = {'revision': sc['revision'], 'external_paths':0, 'poses':{}}
    for frame in (1,2):
        sc.frame_set(frame)
        dg = bpy.context.evaluated_depsgraph_get()
        info = {}
        for name in names:
            ob = bpy.data.objects[name].evaluated_get(dg)
            mesh = ob.data
            assert not ob.hide_render
            V = np.empty((len(mesh.vertices),3),'f4')
            mesh.vertices.foreach_get("co",V.ravel())
            V *= 1000.
            assert np.all(np.isfinite(V))
            E = np.empty(len(mesh.loops),'i4')
            mesh.loops.foreach_get("edge_index",E)
            bad = int(np.sum(np.bincount(E,minlength=len(mesh.edges))!=2))
            chi = len(V)-len(mesh.edges)+len(mesh.polygons)
            assert bad==0 and chi==(-2 if name=='Trunks' else 2)
            info[name] = {
                'vertices':len(V),'edges':len(mesh.edges),'faces':len(mesh.polygons),
                'non_two_face_edges':bad,'euler':chi,
                'min_mm':V.min(axis=0).tolist(),'max_mm':V.max(axis=0).tolist(),
            }
            if name=='Body':
                assert abs(V[:,2].max()-1800.)<.005 and abs(V[:,2].min())<.005
                if frame==1:
                    base=V.copy()
                else:
                    assert np.abs(V[:,0]).max()>600.
                    assert np.allclose(base[base[:,2]>1520.],V[base[:,2]>1520.])
        report['poses'][str(frame)] = info
    if '--' in sys.argv:
        Path(sys.argv[sys.argv.index('--')+1]).write_text(json.dumps(report,indent=2)+'\n')
    print('M01 REOPEN OK',sc['revision'])


if __name__=='__main__':
    main()
