"""眼窩内側の実際の可視性を判断する試写。原本は変更・再保存しない。"""
from pathlib import Path
import sys
import json
import numpy as np
import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(HERE.parent),str(HERE)]
import support_views
import support_release

CLOSE={
    'frontal':((0.,142.,1691.,76.,0.,0.),616,1,0,1),
    'turnedL':((-12.,141.,1687.,65.,-36.,4.),584,1,0,1),
    'reflectedL':((-12.,141.,1687.,65.,-36.,4.),584,1,1,1),
    'turnedR':((12.,141.,1687.,65.,36.,4.),584,1,0,1),
}


def position(obj,meta):
    rows={}
    for side,s,z in (('R',1.,1684.),('L',-1.,1683.5)):
        rows[side]=[]
        for h in np.arange(z-4.,z+4.01,.25):
            hit,point,n,idx=obj.ray_cast(Vector((s*12.,218.,h))*.001,Vector((0.,-1.,0.)),distance=.14)
            assert hit
            pos=np.asarray(point)*1000.
            result={'xyz_mm':pos.tolist(),'normal':list(n),'polygon':int(idx),'condition':{}}
            for key,value in meta.items():
                matrix=np.asarray(value['matrix_m'])
                u,v,w=matrix[:3,:3].T
                cam=matrix[:3,3]*1000.
                q=pos-cam
                factor=1.
                if value['projection']=='PERSP':
                    direction=q/np.linalg.norm(q)
                    factor=ART_DISTANCE/(-q@w)
                else:
                    direction=-w
                # 目標の80mm前方から発射。見えている点の交点距離は丸め誤差だけ。
                start=Vector(pos-direction*80.)*.001
                ok,p,_,poly=obj.ray_cast(start,Vector(direction),distance=.081)
                dx=pos-np.asarray(p)*1000.
                d=float(np.linalg.norm(dx)) if ok else None
                screen=(np.array([q@u,q@v])*factor/value['width_mm']-value['shift'])*[1.,-1.]
                pixel=(screen+.5)*value['n']-.5
                result['condition'][key]=dict(pixel=pixel.tolist(),same_surface=bool(ok and d<.001),
                        hit_diff_mm=d,local_direction=direction.tolist(),polygon=int(poly))
            rows[side].append(result)
    return rows


def main(r07,out,code):
    global ART_DISTANCE
    base=Path(r07).resolve()
    path=Path(out).resolve()/code
    path.mkdir(parents=True,exist_ok=True)
    scene=support_views.launch(base)
    cfg=json.loads((base/'r07'/'cameras.json').read_text())['art_head']
    ART_DISTANCE=cfg['d_mm']
    if code=='HD':
        edit=support_release.edit(scene,base,code,path)
        assert edit==json.loads((HERE/code/'edit.json').read_text())
    elif code!='R07':
        raise ValueError(code)
    meta=dict(design=code,views={})
    support_views.STUDY.update(CLOSE)
    support_views.photograph(base,scene,path,list(CLOSE),meta)
    checks={**meta['views'],**json.loads((HERE/code/'views.json').read_text())['views']}
    body=scene.objects['Body'].evaluated_get(bpy.context.evaluated_depsgraph_get())
    rows=position(body,checks)
    (path/'visibility.json').write_text(json.dumps(rows,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    main(*sys.argv[sys.argv.index('--')+1:])
