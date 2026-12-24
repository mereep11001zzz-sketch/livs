"""Probe unconnected closed curves in a fixed section without assuming vertex correspondence."""
from pathlib import Path
from ctypes import CDLL,c_int
import subprocess,tempfile
import numpy as np
from numpy.ctypeslib import ndpointer
from layer_replay import digest
from cut import json_save,bounds

SOURCE=Path(__file__).with_name('arc_distance.cpp')
F64=ndpointer(dtype=np.float64,flags='C_CONTIGUOUS')


def compile_kernel(folder):
    output=Path(folder)/'arc_distance.so'
    subprocess.run(['g++','-O3','-std=c++17','-fPIC','-Wall','-Wextra','-Werror',
                    '-shared',str(SOURCE),'-o',str(output)],check=True)
    obj=CDLL(str(output))
    obj.nearest.argtypes=(c_int,F64,c_int,F64,F64)
    obj.nearest.restype=c_int
    return obj


def segments(polys):
    return np.ascontiguousarray(np.vstack([np.c_[p,np.roll(p,-1,axis=0)] for p in polys]),float)


def nearest(k,seg,points):
    points=np.ascontiguousarray(points,float)
    assert points.shape[1:]==(2,) and seg.shape[1:]==(4,) and len(points) and len(seg)
    assert np.isfinite(points).all() and np.isfinite(seg).all()
    out=np.empty((len(points),4))
    if k.nearest(len(seg),seg,len(points),points,out)!=0:
        raise ValueError('No nearest segment')
    return out


def sample(poly,step,phase):
    diff=np.roll(poly,-1,axis=0)-poly
    effort=np.r_[0.,np.cumsum(np.linalg.norm(diff,axis=1))]
    length=float(effort[-1])
    if not length>0:
        raise ValueError('Collapsed contour')
    n=max(8,int(np.ceil(length/step)))
    h=length/n
    s=(np.arange(n)+phase)*h
    ix=np.searchsorted(effort,s,side='right')-1
    t=(s-effort[ix])/(effort[ix+1]-effort[ix])
    return poly[ix]+diff[ix]*t[:,None],h


def worst(d2,h,width):
    # Midpoint quadrature over a circular window. A loop shorter than the
    # requested width is included once, never repeated.
    w=max(1,min(int(round(width/h)),len(d2)))
    seq=np.r_[0.,np.cumsum(np.r_[d2,d2[:w-1]])]
    avg=(seq[w:]-seq[:-w])/w
    start=int(np.argmax(avg))
    return np.sqrt(max(0.,float(avg[start]))),start,w


def directed(k,source,target,widths,step,phase=.5):
    ext=[sample(poly,step,phase) for poly in source]
    pts=np.vstack([a[0] for a in ext])
    out=nearest(k,segments(target),pts)
    labels=np.searchsorted(np.cumsum([len(p) for p in target]),out[:,3],side='right')
    peak={};n=0
    for i,(points,h) in enumerate(ext):
        length=len(points)
        d2=out[n:n+length,0]
        for width in widths:
            rms,start,count=worst(d2,h,width)
            if width in peak and rms<=peak[width]['rms_mm']:
                continue
            win=(np.arange(count)+start)%length
            loc=int(win[np.argmax(d2[win])])
            ids=labels[n+win]
            peak[width]=dict(rms_mm=float(rms),arc_mm=float(h*count),spacing_mm=h,
                loop_source=i,loop_target=int(labels[n+loc]),loop_length_mm=h*length,
                start_sample=start,samples=count,targets_in_arc=int(len(np.unique(ids))),
                arc_peak_mm=float(np.sqrt(d2[loc])),location=points[loc].tolist(),foot=out[n+loc,1:3].tolist())
        n+=length
    return dict(queries=len(pts),furthest_mm=float(np.sqrt(out[:,0].max())),peak=peak)


def both(k,a,b,widths=(3.,5.,10.),step=.25,phase=.5):
    if not a or not b:
        return {}
    return {'before_to_after':directed(k,a,b,widths,step,phase),
            'after_to_before':directed(k,b,a,widths,step,phase)}


def highest(res,width):
    name=max(res,key=lambda tag:res[tag]['peak'][width]['rms_mm'])
    return dict(direction=name,**res[name]['peak'][width])


def synthetic():
    # A mathematical test fixture only. No artwork or human data.
    out={'kernel':digest(SOURCE)}
    rng=np.random.default_rng(426514)
    with tempfile.TemporaryDirectory() as tmp:
        k=compile_kernel(tmp)
        seg=rng.normal(size=(1023,4))*100.
        seg[::17,2:]=seg[::17,:2]
        q=rng.normal(size=(336,2))*150.
        q[:16]=seg[:16,2:]
        u=seg[:,2:]-seg[:,:2]
        a=q[:,None]-seg[None,:,:2]
        uu=np.sum(u*u,axis=1)
        t=np.sum(a*u,axis=2)/np.where(uu==0,1,uu)
        d=np.linalg.norm(a-u*np.clip(t,0,1)[:,:,None],axis=2).min(1)
        b=nearest(k,seg,q)
        delta=np.max(abs(d-np.sqrt(b[:,0])))
        assert delta<1e-10
        out['direct_projection']={'segments':len(seg),'including_collapsed_segments':len(seg[::17]),
                                  'queries':len(q),'max_distance_error_mm':float(delta)}
        s=np.arange(2048)*2*np.pi/2048
        base=40*np.c_[np.cos(s),np.sin(s)]
        def dent(size):
            offset=np.abs(s-np.pi/4)
            w=np.clip(1.-(offset/.47)**2,0,1)**3
            return base*(1-size*w[:,None]/40)
        challenge=[]
        for size in (0.,.1,3.,10.):
            later=dent(size)
            bbox=lambda x:np.r_[np.min(x,axis=0),np.max(x,axis=0)]
            assert np.array_equal(bbox(later),bbox(base))
            shift=float(np.linalg.norm(later-base,axis=1).max())
            assert np.isclose(shift,size)
            rows=[]
            for hh,pp in [(.25,.5),(.25,.0),(.125,.5),(.0625,.5)]:
                got=both(k,[base],[later],step=hh,phase=pp)
                h=highest(got,5.)
                assert h['rms_mm']<=size+1e-10
                if size:assert h['rms_mm']>.5*size
                rows.append(dict(spacing_cap=hh,phase=pp,
                      rms_5mm=h['rms_mm'],actual_arc_mm=h['arc_mm'],direction=h['direction']))
            challenge.append(dict(displacement_mm=shift,axial_extents_mm=bbox(base).tolist(),samples=rows))
        out['analytic_radial_change']=challenge
        # Translation and change of sampling of a square, plus a tiny isolated loop.
        box=np.array([[0.,0.],[12,0],[12,12],[0,12]])
        extra=(box*.04+20.)
        dense=np.stack([box,(box+np.roll(box,-1,axis=0))*.5],axis=1).reshape(-1,2)
        h=highest(both(k,[box,extra],[extra,dense]),5.)
        assert h['rms_mm']<1e-12
        out['reordered_and_split_mm']=h['rms_mm']
        h=highest(both(k,[box],[box+[0.,2.25]]),5.)
        assert abs(h['rms_mm']-2.25)<1e-12
        out['translation_mm']=h['rms_mm']
        h=highest(both(k,[box,extra],[box]),5.)
        assert h['direction']=='before_to_after' and h['arc_mm']<5.
        out['unmatched_tiny_loop']=h
        assert not both(k,[],[box])
        out['missing_curve_is_not_zero']=True
    return out


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    opt=parser.parse_args()
    json_save(opt.output,synthetic())
