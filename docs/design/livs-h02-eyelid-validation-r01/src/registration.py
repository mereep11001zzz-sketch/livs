"""Measure projected vertex and material anchors against B, registered only by pupil pair."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from audit import *
from studio import load_source
from examine import extract

def landmarks(sc):
    person=sc['subject']
    src=json.loads((ROOT/'inputs/registration.json').read_text())
    assert hashlib.sha256((ROOT/src['path']).read_bytes()).hexdigest()==src['sha256']
    origin=np.array(src[person]['origin'])
    pp=src['scale']
    idx=pair(person)[1]
    surface=extract(sc.objects['H02.Surface'])
    cam=sc.objects['H02.front']
    w,h=1280,608
    sc.render.resolution_x=w
    sc.render.resolution_y=h
    sc.camera=cam
    bpy.context.view_layer.update()
    def project(position):
        pixel=world_to_camera_view(sc,cam,Vector(position))
        actual=np.array([pixel.x*w,(1-pixel.y)*h])
        direct=np.array([w/2,h/2])+np.array([position[0],-position[2]])*w/cam.data.ortho_scale
        return actual,origin+(actual-[w/2,h/2])*pp*cam.data.ortho_scale/w,norm(direct-actual)
    for (side,s),ix in zip(SIDES.items(),idx):
        g=surface[ix]
        me=sc.objects['Globe.'+side]
        pupil=np.asarray(me.matrix_world@me.data.vertices[-2].co)
        # A vertex at each nominal limbal radius. The shader feathers the boundary.
        vs=extract(me)[:-2].reshape(-1,192,3)
        radius=STUDY[person][side]['irisD']*.5
        limbal=vs[:68,0,0]
        i=int(np.argmin(np.abs(limbal-radius)))
        irispts=[np.asarray(me.matrix_world@Vector(vs[i,k])) for k in (0,96)]
        half=g.shape[1]//2
        current={'pupil':pupil,'inner':g[0,0],'outer':g[0,half]}
        for region,points in [('upper',g[0,:half+1]),('lower',g[0,np.r_[0,2*half-1:half-1:-1]])]:
            idx0=np.searchsorted(points[:,0]*s,pupil[0]*s)
            left,right=points[idx0-1],points[idx0]
            current[region]=lerp(left,right,(pupil[0]-left[0])/(right[0]-left[0]))
        brow=extract(sc.objects['Brow.'+side]).reshape(-1,13,3)[:,6]
        current['browHead']=brow[0]
        current['browTail']=brow[-1]
        current['browPeak']=brow[np.argmax(brow[:,2])]
        for key,rad in src['reading_radius_px'].items():
            ref=np.atleast_1d(src[person][side][key])
            if key=='irisDiameter':
                a,b=map(project,irispts)
                actual=[norm(a[0]-b[0])]
                reg=[norm(a[1]-b[1])]
                diff=max(a[2],b[2])
            else:
                actual,reg,diff=project(current[key])
            err=norm(np.array(reg)-ref)
            row=lambda arr,i:dec(arr[i]) if len(arr)>i else None
            yield dict(subject=person,side=side,landmark=key,kind='register' if key=='pupil' else 'compare',
                ref_x_or_d=row(ref,0),ref_y=row(ref,1),render_x_or_d=row(actual,0),render_y=row(actual,1),
                back_x_or_d=row(reg,0),back_y=row(reg,1),delta_px=dec(err),read_radius_px=rad,
                inside=int(err<=rad),camera_formula_error_px=dec(diff))

if __name__=='__main__':
    src,out=map(Path,sys.argv[sys.argv.index('--')+1:])
    rows=[row for p in SUBJECTS for row in landmarks(load_source(src/(p+'-base.blend')))]
    writecsv(out,rows)
    for p in SUBJECTS:
        r=[row for row in rows if row['subject']==p and row['kind']=='compare']
        print('PROJECT',p,sum(s['inside'] for s in r),len(r),'worst',max(s['delta_px'] for s in r),
              'outside',[(s['side'],s['landmark'],s['delta_px']) for s in r if not s['inside']])
