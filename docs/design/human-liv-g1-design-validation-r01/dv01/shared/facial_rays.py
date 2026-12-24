"""Measure the visible eyeball boundary and the bridge in the fixed art camera.
Runs only against a verified, read-only study. No ID transfers or material thresholds.
"""
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from studio import objhash,readj,open_file,writej
from optic import DV,FACE_N,reg,face_ref,source_xy
from cut import table


class Rays:
    def __init__(self,root):
        self.meta=readj(root/'readback.json')
        m=self.meta
        assert objhash(root/'study.blend')==m['blend_sha256']
        assert objhash(root/'cameras.json')==m['cameras_sha256']
        self.pid=m['person']
        self.rev=m['revision']
        s=open_file(root/'study.blend')
        s.frame_set(1)
        layer=bpy.context.evaluated_depsgraph_get()
        self.objects={}
        self.cam=readj(root/'cameras.json')['art_head']
        assert self.cam==readj(root.parent/'r01/cameras.json')['art_head']
        assert self.cam['projection']=='PERSP'
        u,v,w=map(Vector,self.cam['uvw'])
        eye=(Vector(self.cam['center_mm'])+w*self.cam['d_mm'])*.001
        self.u,self.v=u*self.cam['width_mm']/FACE_N,v*(-self.cam['width_mm']/FACE_N)
        self.base=(-w*self.cam['d_mm'] + self.u*(FACE_N*self.cam['shift'][0]) -
                   self.v*(FACE_N*self.cam['shift'][1]))
        self.x0,self.y0=map(float,reg(self.pid)[0])
        for name in ('Body','Eye.R','Eye.L'):
            ob=s.objects[name].evaluated_get(layer)
            inv=ob.matrix_world.inverted()
            assert all(abs(a-1)<1e-5 for a in ob.matrix_world.to_scale())
            self.objects[name]=ob,inv@eye,inv.to_3x3()
        self.n=0
        self.error=0.

    def ray(self,x,y):
        return (self.base+self.u*(x-self.x0)+self.v*(y-self.y0)).normalized()

    def cast(self,d,name):
        self.n+=1
        ob,start,rot=self.objects[name]
        ok,p,n,i=ob.ray_cast(start,rot@d,distance=4.)
        if not ok:return float('inf'),None,None
        return (p-start).length*1000,ob.matrix_world@p,ob.matrix_world.to_3x3()@n

    def sample(self,x,y):
        ray=self.ray(x,y)
        _,p,n=self.cast(ray,'Body')
        assert p is not None,(x,y)
        xyz=np.asarray(p,dtype=float)*1000
        xy=source_xy(self.pid,self.cam,xyz,True)
        self.error=max(self.error,float(np.linalg.norm(xy-[x,y])))
        return xyz,n

    def aperture(self,x,side):
        def inside(y):
            d=self.ray(float(x),float(y))
            globe=self.cast(d,'Eye.'+side)[0]
            return globe!=float('inf') and globe<self.cast(d,'Body')[0]
        base=self.y0-20
        values=[inside(base+i*.5) for i in range(81)]
        intervals=[]
        for j in range(80):
            if values[j]==values[j+1]:continue
            lo=base+j*.5
            hi=lo+.5
            for _ in range(8):
                mid=.5*(lo+hi)
                if inside(mid)==values[j]:lo=mid
                else:hi=mid
            intervals.append(.5*(lo+hi))
        assert not values[0] and not values[-1] and len(intervals)%2==0
        start=intervals[::2]
        end=intervals[1::2]
        return [(i,j) for i,j in zip(start,end)]


def measure(root):
    q=Rays(root)
    dest=root/'visibility'
    dest.mkdir(exist_ok=True)
    f=face_ref(q.pid)
    apertures=[]
    for s,screen,k in [('R','left',-1),('L','right',1)]:
        px=float(f['pupil_screen_'+screen]['x_px'])
        for i in range(-48,65):
            u=px+k*i*.5
            runs=q.aperture(u,s)
            apertures.append(dict(person=q.pid,revision=q.rev,side=s,screen=screen,u_px=u,
                   outward_from_reference_pupil_px=i*.5,intervals=len(runs),
                   upper_v_px=round(runs[0][0],4) if runs else '',
                   lower_v_px=round(runs[-1][1],4) if runs else '',
                   visible_height_px=round(sum(b-a for a,b in runs),4)))
    table(dest/'eye-aperture.csv',apertures)
    profiles=[]
    for y in range(int(q.y0)-35,int(q.y0)+26):
        for col in range(-52,53):
            x=q.x0+.5*col
            a,n=q.sample(x,y)
            profiles.append(dict(person=q.pid,revision=q.rev,u_px=x,v_px=y,
                X_mm=round(a[0],5),Y_mm=round(a[1],5),Z_mm=round(a[2],5),
                nx=round(n[0],6),ny=round(n[1],6),nz=round(n[2],6)))
    assert q.error<.005
    table(dest/'bridge-surface.csv',profiles)
    spans=[]
    for y in range(int(q.y0)-35,int(q.y0)+26):
        band=[p for p in profiles if p['v_px']==y]
        c=int(len(band)//2)
        def avg(offset):
            return float(np.mean([b['Y_mm'] for b in band[c+offset-1:c+offset+2]]))
        spans.append(dict(person=q.pid,revision=q.rev,v_px=y,center_u=q.x0,Y_mid_mm=round(avg(0),5),
              mid_minus_screen_left_12px_mm=round(avg(0)-avg(-24),5),
              mid_minus_screen_right_12px_mm=round(avg(0)-avg(24),5)))
    table(dest/'bridge-lines.csv',spans)
    writej(dest/'coverage.json',dict(person=q.pid,revision=q.rev,study_sha256=q.meta['blend_sha256'],
           cameras_sha256=q.meta['cameras_sha256'],ray_tests=q.n,max_body_return_px=q.error,
           aperture='Natural pose. First hit on the eye vs Body in the art camera. Vertical step 0.5 original crop px, refine transitions by eight bisections. An interval below the sampling step may be missed. Includes iris and pupil. No brightness threshold.',
           bridge='First hits on Body from the same camera. Each profile uses an average of three Y readings at u-0.5, u, u+0.5. Larger Y is anterior. Screen positions are anchored to the reference pupils, not readjusted for the current version.',
           caveat='Unobserved depths are design proposals. No direct physical comparison with the illustration or interpretation of gray level as depth.'))
    print('APERTURE',q.pid,q.rev,len(apertures),sum(a['intervals']>1 for a in apertures),q.error)


if __name__=='__main__':
    for path in sys.argv[sys.argv.index('--')+1:]:
        measure(Path(path).resolve())
