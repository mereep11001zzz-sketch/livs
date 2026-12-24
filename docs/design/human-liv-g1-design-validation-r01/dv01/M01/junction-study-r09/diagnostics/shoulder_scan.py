"""R08前腋の陰を切る。投影位置と元の立位の面を同じ頂点番号で比較。"""
from pathlib import Path
import csv
import json
import sys
import numpy as np
import bpy
from mathutils import Vector

sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
base08,base07,out,design=sys.argv[sys.argv.index('--')+1:]
base08,base07,out=map(lambda d: Path(d).resolve(),(base08,base07,out))
root=out/design
root.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(here),str(base08),str(base08/'support-study-r08'),str(base07.parent/'shared'),
              str(base07/'brow-study-r06'),str(base07/'orbit-study-r07')]
import support_views as views
import surface_check as audit
from brow_release import read
from brow_control import digest
from forms import ease,B
from body_planes import torso,upper_limb
from stance import shift
from control_sweep import read_values

def perpendicular(o,stand_old,stand_new,pose_old,pose_new,config,slot):
    u,v,w=np.array(config['uvw'])
    target=np.array(config['center_mm'])
    scale=config['width_mm']/config['n']
    offset=.5*(config['n']-1)
    assert np.array_equal(config['shift'],[0.,0.])
    records=[]
    for index,q1,q2 in (('open',(385,356),(487,307)),('rest',(435,396),(508,313))):
        if index!=slot:
            continue
        axis=np.subtract(q2,q1).astype('f8')
        axis/=np.linalg.norm(axis)
        cross=np.array([-axis[1],axis[0]])
        for frac in [0.,.1,.2,.3,.4,.5,.6,.7,.8,.9,1.]:
            origin=(1.-frac)*np.asarray(q1)+frac*np.asarray(q2)
            for d in np.arange(-48.,48.01,1.):
                sx,sy=origin+cross*d/scale
                front=target+scale*((sx-offset)*u-(sy-offset)*v)
                hit,p,n,idx=o.ray_cast(Vector(front+400*w)*.001,Vector(-w),distance=.8)
                if not hit: continue
                pt=np.array(p)*1.e3
                depth=(pt-front)@w
                vertices=np.array(o.data.polygons[idx].vertices)
                vtx=vertices[np.argmin(np.linalg.norm(pose_new[vertices]-pt,axis=1))]
                nearest=pose_new[vtx]
                base=stand_old[vtx]
                x,y,z=base
                g=x-189.
                h=z-1325.+.66*(x-202.)
                records.append([slot,frac,d,sx,sy,idx,int(vtx),*pt,depth,*n,np.array(n)@w,*base,
                                *(stand_new[vtx]-base),*(nearest-pose_old[vtx]),g,h])
    return records

def save(rows):
    header='pose frac cross_mm pixel_x pixel_y polygon nearest_vertex x y z depth_mm nx ny nz front nx0 ny0 nz0 dx dy dz pose_dx pose_dy pose_dz g h'
    with (root/'axilla.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(header.split())
        for r in rows:
            w.writerow([round(float(v),6) if isinstance(v,(float,np.floating)) else v for v in r])

def main():
    current=base08/'source.blend'
    original=json.loads((base08/'support-study-r08'/'joined.json').read_text())['current_sha256']
    views.check(current,original)
    views.check(base07/'r07'/'cameras.json',views.CAMERA)
    views.check(base07.parent/'shared'/'lighting.py',views.LAMP)
    cfg=json.loads((base07/'r07'/'cameras.json').read_text())['shoulder_R']
    raw,now=read_values(base08)
    b=base07 if design=='R07' else base08
    if design=='R07':
        views.check(base07/'source.blend',views.ORIGINAL)
        bpy.ops.wm.open_mainfile(filepath=str(base07/'source.blend'),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    if design not in ('R07','R08'):
        from shoulder_trial import diagnose
        diagnose(raw,now,scene,root,base08,design)
    shape=scene.objects['Body'].data
    keys={k.name:read(k.data).astype(float)*1.e3 for k in shape.shape_keys.key_blocks}
    rows=[]
    for i,slot,key in ((1,'rest','Standing'),(2,'open','A')):
        body=audit.frame(scene,i)['Body']
        coords=audit.vertex(body.data)
        if design in ('R07','R08'):
            ref=json.loads((base08/'support-study-r08'/design/'geometry.json').read_text())[str(i)]['identity']['Body']['co']
            assert digest(coords)==ref
        rows+=perpendicular(body,raw['Standing'].astype('f8')*1.e3,keys['Standing'],
                            raw[key].astype('f8')*1.e3,coords.astype('f8')*1.e3,cfg,slot)
    save(rows)
    if design not in ('R07','R08'):
        from shoulder_trial import shoot
        shoot(base07,scene,root,design)
    views.check(current,original)

if __name__=='__main__':
    main()
