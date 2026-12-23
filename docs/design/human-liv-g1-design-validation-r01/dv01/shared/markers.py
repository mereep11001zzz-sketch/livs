"""Separate, unoccluded fiducial render. No asset edits are saved."""
from pathlib import Path
import argparse, math, sys
import bpy
import numpy as np
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from studio import open_file, readj, writej, switchview, objhash
from optic import VIEWS, project, vec
from cut import table

def selected(lm,frame,spec,n):
    joints=dict(lm['joints'])
    if frame==2:joints.update(lm.get('joints_A',{}))
    face={k:v for k,v in lm['face'].items() if v is not None}
    data={**face,**joints} if (spec['width_mm']<550) else {**joints,**face}
    results=[]
    for k,p in data.items():
        x,z=project(spec,p,n,z=True)
        if (x<9).any() or (x>=n-9).any() or z<spec['near_mm']+1 or z>spec['far_mm']-1:continue
        if any(np.linalg.norm(x-prev[2])<14 for prev in results):continue
        results.append((k,vec(p),x,float(z)))
        if len(results)==24:break
    return results
def rgb(i):return np.array([.18+.34*((i//(3**k))%3) for k in (0,1,2)])
def palette(i):
    m=bpy.data.materials.new(f'DV.ID.{i}')
    m.use_nodes=True
    t=m.node_tree;t.nodes.clear()
    out=t.nodes.new('ShaderNodeOutputMaterial')
    em=t.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value=(*rgb(i),1.)
    t.links.new(em.outputs[0],out.inputs[0])
    return m
def draw(s,pts,spec,n,colors):
    u,v,w=vec(spec['uvw'])
    vv=[];ff=[]
    for key,pt,x,z in pts:
        radius=4.7*spec['width_mm']/n
        if spec['projection']=='PERSP':radius*=z/spec['d_mm']
        begin=len(vv)
        for a in np.linspace(0,2*np.pi,32,endpoint=False):
            vv.append((pt+radius*(math.cos(a)*u+math.sin(a)*v))*.001)
        ff.append(list(range(begin,len(vv))))
    m=bpy.data.meshes.new('DV.Markers')
    m.from_pydata(vv,[],ff)
    for i in range(len(pts)):
        m.materials.append(colors[i]);m.polygons[i].material_index=i
    m.update()
    o=bpy.data.objects.new('DV.Markers',m)
    s.collection.objects.link(o)
    bpy.context.view_layer.update()
    return o
def read_pixels(path,n):
    im=bpy.data.images.load(str(path),check_existing=False)
    im.colorspace_settings.name='Non-Color'
    im.alpha_mode='STRAIGHT'
    pixels=np.empty((n,n,4),dtype=np.float32)
    im.pixels.foreach_get(pixels.ravel())
    bpy.data.images.remove(im)
    im=pixels[::-1]
    y,x=np.where(im[:,:,3]>.98)
    return np.c_[x,y],im[y,x,:3]
def run(out,n=640):
    p=out/'study.blend'
    s=open_file(p)
    cs=readj(out/'cameras.json');lm=readj(out/'landmarks.json')
    assert objhash(out/'cameras.json')==s['dv_cameras_sha256']
    assert objhash(out/'landmarks.json')==s['dv_landmarks_sha256']
    dest=out/'calibration'
    dest.mkdir(exist_ok=True)
    for o in s.objects:
        if o.type!='CAMERA':o.hide_render=True
    s.view_settings.view_transform='Raw'
    s.view_settings.look='None'
    s.view_settings.exposure=0
    s.render.dither_intensity=0
    s.cycles.samples=3
    s.cycles.adaptive_min_samples=1
    s.cycles.max_bounces=0
    mats=[palette(i) for i in range(24)]
    rows=[];checks=[]
    for frame in (1,2):
        s.frame_set(frame)
        keys=['body_'+k for k in VIEWS]
        if frame==1:keys+=['head_'+k for k in VIEWS]+['art_head','art_body','head_q35','body_q']
        for k in keys:
            spec=cs[k]
            switchview(s,s.objects['DV.'+k],k,spec,n)
            pts=selected(lm,frame,spec,n)
            assert len(pts)>=3, (k,len(pts))
            o=draw(s,pts,spec,n,mats)
            fn=dest/f'{frame}-{k}.png'
            s.render.filepath=str(fn)
            bpy.ops.render.render(write_still=True)
            pos,color=read_pixels(fn,n)
            deviations=[]
            for i,(key,pt,xp,z) in enumerate(pts):
                sel=np.max(np.abs(color-rgb(i)),axis=1)<.035
                assert sel.sum()>15, (i,key,sel.sum(),color[:4])
                xy=pos[sel].mean(0)
                err=float(np.linalg.norm(xy-xp))
                deviations.append(err)
                rows.append(dict(frame=frame,view=k,n=n,id=i,landmark=key,x_mm=round(pt[0],4),
                    y_mm=round(pt[1],4),z_mm=round(pt[2],4),expected_u_px=round(xp[0],5),
                    expected_v_px=round(xp[1],5),actual_u_px=round(xy[0],5),actual_v_px=round(xy[1],5),
                    radial_error_px=round(err,5),pixels=int(sel.sum())))
            checks.append(dict(frame=frame,view=k,count=len(pts),max_error_px=max(deviations),png_sha256=objhash(fn)))
            bpy.data.objects.remove(o,do_unlink=True)
    table(dest/'markers.csv',rows)
    worst=max(x['max_error_px'] for x in checks)
    writej(dest/'summary.json',dict(person=s['dv_person'],revision=s['dv_revision'],blend_sha256=objhash(p),
        resolution=n,rendered_views=len(checks),markers=len(rows),checks=checks,max_error_px=worst,
        criterion_px=1.5,scope='unoccluded fiducial centroid only',passed=worst<=1.5))
    print('MARKERS',len(checks),len(rows),worst)
    assert worst<=1.5
if __name__=='__main__':
    run(Path(sys.argv[sys.argv.index('--')+1]).resolve())
