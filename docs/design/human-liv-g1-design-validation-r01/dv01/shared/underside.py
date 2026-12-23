"""Supplement to the fixed-light views. Same cameras, mesh and neutral surface under two low lamps."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from studio import open_file,readj,objhash,switchview,writej

def underside(folder,dest,keys,pixels=None,samples=32):
    root=Path(folder).resolve()
    dest=Path(dest).resolve();dest.mkdir(exist_ok=True,parents=True)
    s=open_file(root/'study.blend')
    sha=objhash(root/'study.blend')
    meta=readj(root/'readback.json')
    assert meta['blend_sha256']==sha and objhash(root/'cameras.json')==meta['cameras_sha256']
    cs=readj(root/'cameras.json')
    # Objects are untouched. Lights face the camera's inspection centre in the same
    # world-space directions for M/F, right/left, before/after and both postures.
    config=[((.67,.48,-1.18),62.,.93),((-.81,-.26,-1.10),24.,1.26)]
    lamps=[]
    for i,(offset,power,diameter) in enumerate(config):
        l=bpy.data.lights.new('DV.Aux.'+str(i),'AREA')
        o=bpy.data.objects.new(l.name,l)
        s.collection.objects.link(o)
        l.shape='DISK';l.size=diameter;l.energy=power;l.color=(1.,1.,1.)
        o.rotation_euler=(-Vector(offset)).to_track_quat('-Z','Y').to_euler()
        lamps.append((o,Vector(offset)))
    s.render.use_persistent_data=True
    s.cycles.samples=samples
    s.cycles.adaptive_min_samples=min(12,samples)
    photos={}
    for k in keys:
        c=cs[k]
        for lamp,offset in lamps:
            lamp.location=.001*Vector(c['center_mm'])+offset
        for frame in c['frames']:
            s.frame_set(frame)
            switchview(s,s.objects['DV.'+k],k,c,pixels)
            bpy.context.view_layer.update()
            dst=dest/(str(frame)+'-'+k+'.png')
            s.render.filepath=str(dst)
            bpy.ops.render.render(write_still=True)
            photos[dst.name]=dict(frame=frame,view=k,n=pixels or c['n'],sha256=objhash(dst))
    writej(dest/'lighting.json',dict(study_sha256=sha,cameras_sha256=meta['cameras_sha256'],
              person=meta['person'],revision=meta['revision'],samples=samples,lamps_offset_m_W_size_m=config,
              single_change='Two neutral disks below inspection centre. See original fixed-light set for comparisons.',
              renders=photos))
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('base',type=Path);p.add_argument('destination',type=Path)
    p.add_argument('--pixels',type=int);p.add_argument('--samples',type=int,default=32)
    p.add_argument('--views',nargs='+',default=['foot_R_bottom','foot_L_bottom','body_bottom','head_bottom'])
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    underside(a.base,a.destination,a.views,a.pixels,a.samples)
