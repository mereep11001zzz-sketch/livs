"""Independent CPU audit of visible shape in the registered orthographic cameras.

Requires the evaluation cache collected from the actual saved scene by studio.py.
No third-party mesh reader, model, inference, material or image-to-geometry conversion.
"""
from pathlib import Path
from ctypes import CDLL, c_int, c_double
import argparse
import hashlib
import json
import subprocess
import tempfile
import numpy as np
from numpy.ctypeslib import ndpointer
from PIL import Image
from cut import json_save, table

HERE=Path(__file__).resolve().parent
CXX=HERE/'normal_field.cpp'
F64=ndpointer(dtype=np.float64, flags='C_CONTIGUOUS')
I32=ndpointer(dtype=np.int32, flags='C_CONTIGUOUS')
PORTRAIT=['head_front','head_q35','head_right','eye_q','nose_q','ear_rear_R']
BODY=['shoulder_R','knee','hand_R_front','foot_R_q']


def digest(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def compile_kernel(temp):
    path=Path(temp)/'normal_field.so'
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror',
                    '-shared','-fPIC',str(CXX),'-o',str(path)],check=True)
    lib=CDLL(str(path))
    lib.vertex_normals.argtypes=(c_int,F64,c_int,I32,F64)
    lib.vertex_normals.restype=c_int
    lib.project_triangles.argtypes=(c_int,F64,F64,c_int,I32,F64,c_int,c_int,F64)
    lib.project_triangles.restype=c_int
    lib.bend.argtypes=(c_int,F64,c_double,c_int,F64)
    lib.bend.restype=None
    return lib


def support(k,v,t):
    assert v.shape[1:]==(3,) and t.shape[1:]==(3,)
    assert v.ndim==t.ndim==2 and np.isfinite(v).all()
    normal=np.zeros_like(v,order='C')
    assert k.vertex_normals(len(v),v,len(t),t,normal)==0
    return (v,normal,t)


def load(k,frame,cache):
    objects={}
    for name,report in frame.items():
        with np.load(cache/report['cache'],allow_pickle=False) as z:
            v,t=[np.ascontiguousarray(z[n]) for n in ('v','t')]
        h=hashlib.sha256()
        h.update(np.ascontiguousarray(np.rint(v*10000),dtype='<i4'))
        h.update(np.ascontiguousarray(t,dtype='<i4'))
        assert h.hexdigest()==report['geometry_sha256'],name
        objects[name]=support(k,v,t)
    return objects


def project(k,objects,cam,n):
    assert cam['projection']=='ORTHO' and cam['shift']==[0.,0.]
    view=np.ascontiguousarray(np.r_[cam['center_mm'],np.ravel(cam['uvw']),cam['width_mm'],
                                    cam['d_mm'],cam['near_mm'],cam['far_mm']],dtype=np.float64)
    assert view.shape==(16,)
    p=np.zeros((n,n,5),dtype=np.float64)
    for i,(name,(v,normals,t)) in enumerate(objects.items(),1):
        assert k.project_triangles(len(v),v,normals,len(t),t,view,n,i,p)==0,name
    return p


def curvature(k,p,step_mm,radius):
    n=p.shape[0]
    assert p.shape==(n,n,5)
    stride=max(1,round(radius/step_mm))
    out=np.full((n,n),np.nan)
    k.bend(n,p,float(step_mm),stride,out)
    return out,stride*step_mm


def tests(k):
    from scipy.spatial import ConvexHull
    # Exact plane and two overlaid targets test sign, front-most object and metric.
    cam=dict(center_mm=[0.,0.,0.],uvw=np.eye(3),width_mm=80.,d_mm=1600.,
             near_mm=2.,far_mm=3000.,projection='ORTHO',shift=[0.,0.])
    v=np.array([[-45,-45,0],[45,-45,0],[45,45,0],[-45,45,0]],float)
    t=np.array([[0,1,2],[0,2,3]],np.int32)
    plane=support(k,v,t)
    p=project(k,{'far':plane,'near':support(k,v+[0,0,2],t)},cam,128)
    assert (p[:,:,0]==2).all() and np.allclose(p[:,:,1],1598.)
    assert np.allclose(p[:,:,2:],[0,0,1])
    h,_=curvature(k,p,80/128,2.4)
    assert np.nanmax(np.abs(h))==0.
    # Diagnostic sphere only. No primitive from this test is a study input.
    count=22000
    seq=np.arange(count)+.5
    z=2*seq/count-1
    theta=seq*np.pi*(3.-np.sqrt(5))
    rho=np.sqrt(1.-z*z)
    sph=30.*np.array([rho*np.cos(theta),rho*np.sin(theta),z]).T.copy()
    faces=ConvexHull(sph).simplices.copy()
    a,b,c=sph[faces].transpose(1,0,2)
    rev=(a*np.cross(b-a,c-a)).sum(1)<0
    faces[rev]=faces[rev,::-1]
    s=support(k,sph,faces)
    p=project(k,{'ball':s},cam,352)
    hs,r=curvature(k,p,80/352,2.4)
    measured=hs[np.isfinite(hs)]
    assert abs(np.median(measured)-1/30.)<.0006 and np.percentile(abs(measured-1/30.),95)<.0045
    # Occlusions between two otherwise coplanar IDs are excluded.
    p[:,:176,0]=2.
    h2,_=curvature(k,p,80/352,2.4)
    assert np.isnan(h2[:,175:177]).all()
    return dict(plane_abs_max_per_mm=float(np.nanmax(abs(h))),nearest_id=2,occlusion_seam_excluded=True,
                sphere_radius_mm=30.,half_span_mm=r,finite=len(measured),expected_per_mm=1/30.,
                median_per_mm=float(np.median(measured)),p95_abs_error_per_mm=float(np.percentile(abs(measured-1/30.),95)))


def paint(p,h,cap):
    valid=p[:,:,0]>0
    nmap=np.zeros((*h.shape,4),dtype=np.uint8)
    nmap[valid,:3]=np.rint((p[valid,2:]+1)*127.5).clip(0,255).astype(np.uint8)
    nmap[valid,3]=255
    # Blue concavity, off-white near-planar, copper convexity, distinct gray for unknown.
    heat=np.zeros_like(nmap)
    heat[valid]=[161,171,171,255]
    ok=np.isfinite(h)
    color=np.array([[20,77,129],[239,239,226],[181,58,15]])
    for i in range(3):
        heat[ok,i]=np.rint(np.interp(h[ok],[-cap,0,cap],color[:,i])).astype('uint8')
    return Image.fromarray(nmap),Image.fromarray(heat)


def run(src,dest,cache,size,lib):
    dest.mkdir(exist_ok=True,parents=True)
    meta=json.loads((src/'readback.json').read_text())
    cameras=json.loads((src/'cameras.json').read_text())
    assert meta['blend_sha256']==digest(src/'study.blend')
    assert meta['cameras_sha256']==digest(src/'cameras.json')
    settings=dict(person=meta['person'],revision=meta['revision'],study_sha256=meta['blend_sha256'],
                cameras_sha256=meta['cameras_sha256'],kernel_sha256=digest(CXX),
                scope='Visible samples on unmodified evaluated triangles, no inference on hidden faces.',
                normals='Area vector average, barycentric interpolation then normalization in camera U,V,W.',
                curvature='Signed mean bending proxy per mm, exterior convex positive. Gray = excluded.',
                exclusions='Different IDs, Nz below 0.36 (neighbour below 0.22), step above 3.5 px depth equivalent, normal over 60 deg or missing.',
                tests=tests(lib),images={})
    statistics=[]
    for frame,keys in [(1,PORTRAIT+BODY),(2,['shoulder_R'])]:
        meshes=load(lib,meta['frames'][str(frame)],cache)
        for key in keys:
            cam=cameras[key]
            assert frame in cam['frames']
            pref=f'{frame}-{key}'
            p=project(lib,meshes,cam,size)
            step=cam['width_mm']/size
            local=key in PORTRAIT or key.startswith(('hand','foot'))
            cap=.12 if local else .05
            h,span=curvature(lib,p,step,2. if local else 5.)
            maps=paint(p,h,cap)
            images={}
            for typ,image in zip(('normal','bend'),maps):
                path=dest/(pref+'-'+typ+'.png')
                image.save(path,compress_level=4)
                images[path.name]=digest(path)
            settings['images'][pref]=images
            valid=p[:,:,0]>0
            ok=np.isfinite(h)
            assert valid.sum()>500 and ok.sum()>100
            v=h[ok]
            statistics.append(dict(person=meta['person'],revision=meta['revision'],frame=frame,view=key,
                        n=size,mm_per_px=round(step,6),half_span_mm=round(span,6),cap_per_mm=cap,
                        visible=int(valid.sum()),estimated=int(len(v)),excluded=int(valid.sum()-len(v)),
                        fraction_used=round(len(v)/valid.sum(),5),
                        p05_per_mm=round(float(np.percentile(v,5)),6),median_per_mm=round(float(np.median(v)),6),
                        p95_per_mm=round(float(np.percentile(v,95)),6)))
            print('FIELD',pref,valid.sum(),len(v),flush=True)
        del meshes
    json_save(dest/'fields.json',settings)
    table(dest/'fields.csv',statistics)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('source',type=Path,nargs='?')
    parser.add_argument('cache',type=Path,nargs='?')
    parser.add_argument('--output',type=Path)
    parser.add_argument('--size',type=int,default=640)
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as d:
        k=compile_kernel(d)
        if not args.source:print(tests(k))
        else:run(args.source,args.output or args.source/'relief/field',args.cache,args.size,k)
