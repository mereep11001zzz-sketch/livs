"""H02. Actual front exposure and physical YZ / XY cuts of each independent adult.

Inputs are evaluated Body and Eye.R/L surfaces in mm. The R07 canthus guide
positions choose transverse abscissae only. They do not dictate the opening.
"""
import argparse
from pathlib import Path
import sys
import numpy as np
DV=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(DV/'qa'))
from span_sections import geometry,meta,readj,digest,Mesh,plane,pack,unpack
from cut import table,json_save
from arc_probe import segments

STATIONS=(('inner',.2),('middle',.5),('outer',.8))
SIDES={'R':'left','L':'right'}
STEP=.25
SHIFT=.000731


def intersects(lines,height):
    # Last visible point along a front orthographic ray. Perform the same
    # half-open test on all segments, allowing apertures and multiple loops.
    p=lines[:,:2]
    q=lines[:,2:]
    hit=(p[:,1]>height)!=(q[:,1]>height)
    if not hit.any():
        return -np.inf
    a=p[hit]
    b=q[hit]
    s=(height-a[:,1])/(b[:,1]-a[:,1])
    return float(np.max(a[:,0]+s*(b[:,0]-a[:,0])))


def extrema(loops):
    for a in loops:
        z=a[:,1]
        idx=np.nonzero((np.roll(z,1)-z)*(np.roll(z,-1)-z)>=0)[0]
        for i in idx:
            yield z[i]


def combine(areas):
    rows=[]
    for a,b in areas:
        if rows and a==rows[-1][1]:
            rows[-1][1]=b
        else:
            rows.append([a,b])
    return rows


def opening(skin,eye):
    if not skin or not eye:
        return []
    # A disjoint pair of closed polygonal sections can only change front order
    # at a tangency to a ray. Test between every pair of consecutive extrema.
    low,high=np.min(eye[0][:,1]),np.max(eye[0][:,1])
    assert len(eye)==1
    u,v=segments(skin),segments(eye)
    heights=sorted(set(z for z in [*extrema(skin),*extrema(eye)] if low<=z<=high))
    open_segments=[]
    for a,b in zip(heights,heights[1:]):
        if b-a<1.e-11:
            continue
        z=(a+b)/2
        if intersects(u,z)<intersects(v,z):
            open_segments.append((a,b))
    return combine(open_segments)


def edge_at(loops,z,upper):
    # A rim is the forefront Body turning vertex sharing the transition Z.
    # The distance to the eye in this slice is distinct from the full 3D gap.
    pts=[]
    for j,p in enumerate(loops):
        q=np.where(p[:,1]==z)[0]
        for i in q:
            dz=(p[[(i-1)%len(p),(i+1)%len(p)],1]-z)*(1 if upper else -1)
            if dz.min()>=0:
                pts.append((p[i,0],j,i))
    return max(pts) if pts else None


def distance_to_edges(point,edges):
    a=edges[:,:2]
    u=edges[:,2:]-a
    t=np.sum((point-a)*u,1)/np.maximum(np.sum(u*u,1),1.e-30)
    q=a+t.clip(0,1)[:,None]*u
    d=np.linalg.norm(q-point,axis=1)
    return float(d.min())


def edge_values(loops,eye,z,upper):
    rim=edge_at(loops,z,upper)
    if rim is None:
        return '','',''
    y,_,_=rim
    lines=segments(eye)
    return y,distance_to_edges([y,z],lines),float(y-intersects(lines,z))


def make_x(a,b):
    # Quarter-mm central samples plus exact 20,50,80% and supplementary
    # positions including the three-mm neighbourhood beyond each corner.
    ss=[(str(i),x) for i,x in enumerate(np.arange(min(a,b)-3,max(a,b)+3,STEP)+SHIFT)]
    return [(name,(1-t)*a+t*b+SHIFT) for name,t in STATIONS]+ss


def cut_at(mesh,x,vertical=True):
    origin=(x,0.,0.) if vertical else (0.,0.,x)
    n=(1.,0.,0.) if vertical else (0.,0.,1.)
    pl=plane('eye','eye','eye',origin,n)
    expected=np.eye(3)[[1,2,0]] if vertical else np.eye(3)
    assert np.array_equal(pl.axis,expected)
    loops,extra=mesh.lines(pl)
    if extra!=0:
        raise ValueError(('A section must move identically for both revisions',x,extra))
    return loops


def subject(cache,rev,pid,folder):
    d=meta(pid,rev)
    lm=readj(DV/pid/'r07/landmarks.json')
    skin=Mesh(*geometry(cache,d,1,'Body'))
    layers={};sweep=[];metrics=[];slices=[]
    for side,label in SIDES.items():
        eye=Mesh(*geometry(cache,d,1,'Eye.'+side))
        def f(k):
            return np.asarray(lm['face'][k+'_screen_'+label])
        a=f('inner_canthus')[0]
        b=f('outer_canthus')[0]
        row=dict(person=pid,revision=rev,side=side)
        full=[]
        for name,x in make_x(a,b):
            eye_loops=cut_at(eye,x)
            body_loops=cut_at(skin,x)
            areas=opening(body_loops,eye_loops)
            width=sum(hi-lo for lo,hi in areas)
            lo,hi=max(areas,key=lambda x:x[1]-x[0]) if areas else ('','')
            current={**row,'position':name,'x_mm':x,'fraction':(x-a)/(b-a),'intervals':len(areas),
                     'opening_mm':width,'bottom_z_mm':lo,'top_z_mm':hi}
            sweep.append(current)
            if name.isdecimal():
                full.append(current)
                continue
            assert len(areas)==1
            for kind,loops in [('Body',body_loops),('Eye',eye_loops)]:
                layers[side+'_'+name+'_'+kind]=pack(loops)
            for edge,z in [('up',hi),('low',lo)]:
                y,gap,depth=edge_values(body_loops,eye_loops,z,edge=='up')
                current[edge+'_Y_mm']=y
                current[edge+'_YZ_clearance_mm']=gap
                current[edge+'_front_gap_mm']=depth
            slices.append(current.copy())
        for label_z,dz in (('above',5.),('pupil',0.),('below',-5.)):
            z=f('pupil')[2]+dz+SHIFT
            key=side+'_xy_'+label_z
            for kind,surface in [('Body',skin),('Eye',eye)]:
                layers[key+'_'+kind]=pack(cut_at(surface,z,False))
            layers[key+'_Z_mm']=np.asarray([z])
        seen=sorted((r for r in full if r['intervals']),key=lambda p:p['fraction'])
        assert seen and len(seen)<len(full) and 0.<seen[0]['fraction']+.1
        left,right=seen[0],seen[-1]
        first=min(seen,key=lambda x:x['bottom_z_mm'])
        last=max(seen,key=lambda x:x['top_z_mm'])
        tallest=max(seen,key=lambda x:x['opening_mm'])
        mid=lambda p:(p['bottom_z_mm']+p['top_z_mm'])/2
        w=abs(right['x_mm']-left['x_mm'])
        dz=mid(right)-mid(left)
        metrics.append({**row,'guide_span_x_mm':abs(a-b),
                'first_visible_x_mm':left['x_mm'],'last_visible_x_mm':right['x_mm'],
                'sampled_span_x_mm':w,'delta_z_mm':dz,'tilt_deg':np.degrees(np.arctan2(dz,w)),
                'max_opening_mm':tallest['opening_mm'],'at_x_mm':tallest['x_mm'],
                'max_top_z_mm':last['top_z_mm'],'x_at_top_mm':last['x_mm'],
                'min_bottom_z_mm':first['bottom_z_mm'],'x_at_bottom_mm':first['x_mm'],
                'sampled_visible_area_mm2':STEP*sum(x['opening_mm'] for x in seen),
                'non_single_spans':sum(r['intervals']!=1 for r in seen),
                'largest_sampling_gap_mm':max(abs(np.diff([r['x_mm'] for r in seen])))})
        print(pid,rev,side,len(full),len(seen),round(w,3),round(tallest['opening_mm'],3),flush=True)
    path=folder/(pid+'-'+rev+'.npz')
    np.savez_compressed(path,**layers)
    with np.load(path,allow_pickle=False) as archive:
        for key,r in layers.items():
            assert np.array_equal(r,archive[key],equal_nan=True)
    spec=dict(person=pid,revision=rev,study=d['blend_sha256'],cameras=d['cameras_sha256'],
              geometry={k:d['frames']['1'][k]['geometry_sha256'] for k in ('Body','Eye.R','Eye.L')},
              file=path.name,sha256=digest(path),guide_sha256=digest(DV/pid/'r07/landmarks.json'))
    return sweep,slices,metrics,spec


def test():
    # A flat shell with a recessed opening and a disjoint lens behind it.
    p=np.array([[-3,-9],[4,-9],[4,-2],[1,-2],[1,-5],[-2,-5],[-2,5],[1,5],[1,2],[4,2],[4,9],[-3,9]],float)
    eye=np.array([[-1,-4],[0,-4],[0,4],[-1,4]],float)
    assert opening([p],[eye])==[[-2.,2.]]
    assert edge_values([p],[eye],2.,True)==(4.,4.,4.)
    assert opening([eye],[p])!=[]
    assert not opening([p],[])


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('cache',type=Path)
    ap.add_argument('dest',type=Path)
    ap.add_argument('person',choices= ['M01','F01'])
    ap.add_argument('--revisions',nargs='+',default=['r07','r08'])
    opt=ap.parse_args()
    test()
    opt.dest.mkdir(exist_ok=True,parents=True)
    sweep=[];slices=[];exposure=[];spec=[]
    for rev in opt.revisions:
        a,b,c,d=subject(opt.cache,rev,opt.person,opt.dest)
        sweep.extend(a)
        slices.extend(b)
        exposure.extend(c)
        spec.append(d)
    assert len({(r['geometry']['Eye.R'],r['geometry']['Eye.L']) for r in spec})==1
    prefix=opt.person+'-'
    table(opt.dest/(prefix+'exposure.csv'),exposure)
    table(opt.dest/(prefix+'sample.csv'),slices)
    table(opt.dest/(prefix+'sweep.csv'),[r for r in sweep if r['position'].isdecimal()])
    json_save(opt.dest/(prefix+'index.json'),dict(samples=spec,stations=STATIONS,step_mm=STEP,
              uniform_plane_shift_mm=SHIFT,view='standing orthographic front, +Y to -Y; side = subject'))


if __name__=='__main__':
    main()
