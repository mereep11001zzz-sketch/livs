"""臨時の支持面だけを検査する。前後の差分と可視面を同じ座標で採取。"""
import sys
from pathlib import Path
import csv
import contextlib
import tempfile

import numpy as np
import bpy
from mathutils import Vector

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import model
from model import BASE,studio,measure,read,digest,audit,lid_test,polygons,clearance
from orbit_audit import cast_art
from orbit_rays import sample


def cuts(ob,destination):
    xx=np.unique(np.r_[np.arange(-51.,51.01,1.),-13.3,13.3,-10.4,10.4])
    zz=np.arange(1680.,1731.,.5)
    samples=np.empty((len(xx),len(zz),5),dtype='f8')
    ray=Vector((0.,-1.,0.))
    for i,x in enumerate(xx):
        for j,z in enumerate(zz):
            hit,p,n,idx=ob.ray_cast(Vector((x,202.,z))*.001,ray,distance=.17)
            assert hit
            samples[i,j]=[p.y*1000.,*n,idx]
    np.savez_compressed(destination,x=xx,z=zz,values=samples)


def optical(s,folder):
    current=measure.frame(s,1)
    cuts(current['Body'],folder/'sections.npz')
    hit=cast_art(BASE,s,folder)
    sample(s,folder)
    return hit


def exposure_ref(sides,out):
    # 角膜の輪郭の0.25 mm刻みの検査。第9稿の独立測線を同じ位置で試す。
    import eye_sections as e
    source=BASE.parent/'parts'/'h02'/'r09'/'M01-sweep.csv'
    rows=list(csv.DictReader(source.open(encoding='utf-8')))
    skin=e.Mesh(*sides['Body'])
    eyes={k:e.Mesh(*sides['Eye.'+k]) for k in ('R','L')}
    data=[]
    for row in rows:
        side=row['side']
        x=float(row['x_mm'])
        intervals=e.opening(e.cut_at(skin,x),e.cut_at(eyes[side],x))
        opening=sum(hi-lo for lo,hi in intervals)
        lo,hi=max(intervals,key=lambda pair:pair[1]-pair[0]) if intervals else ('','')
        before=float(row['opening_mm'])
        data.append([side,x,before,opening,opening-before,lo,hi])
    with (out/'aperture.csv').open('w',encoding='utf-8',newline='') as f:
        t=csv.writer(f,lineterminator='\n')
        t.writerow(['side','x_mm','base_mm','trial_mm','delta_mm','bottom_z_mm','top_z_mm'])
        t.writerows(data)
    return {'reference_sha256':studio.objhash(source),'sections':len(data),
            'changed':int(sum(a[4]!=0. for a in data)),'max_abs_mm':float(max(abs(a[4]) for a in data))}


def geometry(s):
    dep=bpy.context.evaluated_depsgraph_get()
    return {key:studio.evaluation(s.objects[key],dep) for key in ('Body','Eye.R','Eye.L')}


def verify(lib,before,after,obj):
    with contextlib.ExitStack() as stack:
        eyes={k:stack.enter_context(contextlib.closing(audit.Mesh(lib,*after['Eye.'+k]))) for k in ('R','L')}
        for k in eyes:
            assert all(np.array_equal(a,b) for a,b in zip(before['Eye.'+k],after['Eye.'+k]))
        report=lid_test.inspect(lib,eyes,'M01',*before['Body'],*after['Body'])
        report['all_diagonals']=measure.angles(before['Body'][0],after['Body'][0],obj.data)
        q,t=polygons(obj.data)
        report['clearance_mm']={k:clearance(after['Body'][0],q,t,sign,after['Eye.'+k][0])
                                 for k,sign in (('R',1.),('L',-1.))}
        assert report['degenerate']==report['problem_pairs']==0
        assert report['all_diagonals']['turn_ge90']==0
    return report


def main(out):
    out.mkdir(exist_ok=True,parents=True)
    s,raw=model.open_raw()
    change,patch,record=model.derive(raw)
    print('FAN',record['limits'],flush=True)
    np.savez_compressed(out/'delta.npz',**patch)
    old={}
    old_hash=studio.readj(BASE/'junction-r09.json')['changes']
    evaluation=record['evaluated']={}
    for frame,label in model.POSES:
        s.frame_set(frame)
        bpy.context.view_layer.update()
        old[frame]=geometry(s)
        got=old[frame]['Body'][0]
        identity=digest((got*.001).astype('f4'))
        assert identity==old_hash[label]['evaluated']
        assert np.max(abs(got-raw[label].astype('f8')*1000.))<.0002
        evaluation[label]=dict(prior=identity)
    for key in ('prior','fan'):
        (out/key).mkdir(exist_ok=True)
        if key=='fan':
            model.apply(s,change)
        optical(s,out/key)
    checks=record['frames']={}
    with audit.kernel(out) as lib:
        for frame,label in reversed(model.POSES):
            obs=measure.frame(s,frame)
            new=geometry(s)
            trial=new['Body'][0]
            assert np.max(abs(trial-change[label].astype('f8')*1000.))<.0002
            assert np.array_equal(np.flatnonzero((old[frame]['Body'][0]!=trial).any(1)),patch['i'])
            evaluation[label]['trial']=digest((trial*.001).astype('f4'))
            checks[label]=verify(lib,old[frame],new,obs['Body'])
            print('FRAME',label,checks[label]['problem_pairs'],checks[label]['all_diagonals'],flush=True)
    record['openings']=exposure_ref(new,out)
    print('OPENING',record['openings'],flush=True)
    with np.load(out/'prior'/'art-hit.npz') as a,np.load(out/'fan'/'art-hit.npz') as b, \
         np.load(out/'prior'/'orbit-rays.npz') as c,np.load(out/'fan'/'orbit-rays.npz') as d:
        checks=record['rays']={}
        for side in ('R','L'):
            change_eyes=a[side][:,:,0]!=b[side][:,:,0]
            before,after=c[side],d[side]
            wall0=before[:,:,1]-before[:,:,5]
            wall1=after[:,:,1]-after[:,:,5]
            checks[side]=dict(n=change_eyes.size,changed=int(change_eyes.sum()),
                              cover_count=int(np.isfinite(wall0).sum()),cover_low_mm=float(np.nanmin(wall1)),
                              max_cover_delta_mm=float(np.nanmax(np.abs(wall1-wall0))),
                              invalid_delta=int(np.sum(np.isfinite(wall0)!=np.isfinite(wall1))))
    print('RAYS',record['rays'],flush=True)
    # 同じ配列へ戻し、各姿勢の評価後の全座標・順序付き三角形も照合。
    for k in change:
        backwards=change[k].copy()
        backwards[patch['i'],1]=patch['prior_m']
        assert np.array_equal(backwards,raw[k])
    model.apply(s,raw)
    for frame,label in model.POSES:
        s.frame_set(frame)
        bpy.context.view_layer.update()
        reset=geometry(s)
        for key in old[frame]:
            assert all(np.array_equal(x,y) for x,y in zip(reset[key],old[frame][key]))
    record['identical_after_restore']=True
    model.check()
    studio.writej(out/'checks.json',record)


if __name__=='__main__':
    main(Path(sys.argv[sys.argv.index('--')+2]).resolve())
