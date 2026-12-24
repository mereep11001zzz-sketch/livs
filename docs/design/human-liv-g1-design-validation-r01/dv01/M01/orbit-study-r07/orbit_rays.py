"""第6稿の両眼から頬骨へ渡る体表を実測。Body と Eye を別々に検査する。"""
from pathlib import Path
from hashlib import sha256
import numpy as np
import sys
import json

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from orbit_control import BASE,POSE,VERSION


def start(base):
    import bpy
    src=base/'source.blend'
    if sha256(src.read_bytes()).hexdigest()!=BASE:
        raise ValueError('M01 r06 input expected')
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    if scene['revision']!=VERSION:
        raise ValueError('Revision mismatch')
    scene.frame_set(1)
    sys.path[:0]=[str(base),str(base.parent/'shared'),str(base/'brow-study-r06')]
    return scene


def sample(s,dest):
    import bpy
    from mathutils import Vector
    graph=bpy.context.evaluated_depsgraph_get()
    body=s.objects['Body'].evaluated_get(graph)
    widths=np.arange(8.,68.01,.5)
    drops=np.arange(-4.,47.01,.25)
    direction=Vector((0.,-1.,0.))
    out=dict(x=widths,d=drops)
    for label,side in [('R',1.),('L',-1.)]:
        eye=s.objects['Eye.'+label].evaluated_get(graph)
        def one(x,d):
            y=204.
            origin=Vector((x*side,y,1691.+side*.16-d))*.001
            first,pt,n,fi=body.ray_cast(origin,direction,distance=.140)
            reached,front,_,_=eye.ray_cast(origin,direction,distance=.14)
            y_eye=front.y*1000. if reached else np.nan
            if not first:
                return [-1.,np.nan,np.nan,np.nan,np.nan,np.nan,y_eye]
            y0=pt.y*1000.
            exit_y=np.nan
            if reached and y0>y_eye:
                second,inside,bn,_=body.ray_cast(pt+direction*.00001,direction,
                                                distance=(y0-y_eye)*.001+.00002)
                if second and bn.y<0.:
                    exit_y=inside.y*1000.
            return [float(fi),y0,n.x,n.y,n.z,exit_y,y_eye]
        out[label]=np.array([[one(x,t) for x in widths] for t in drops])
    np.savez_compressed(dest/'orbit-rays.npz',**out)


def main(base,folder):
    scene=start(Path(base).resolve())
    dest=Path(folder).resolve()
    dest.mkdir(parents=True,exist_ok=False)
    sample(scene,dest)


if __name__=='__main__':
    main(*sys.argv[sys.argv.index('--')+1:])
