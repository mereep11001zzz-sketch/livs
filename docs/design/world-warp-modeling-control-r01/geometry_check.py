"""LIVS Warp CPU geometry reference test. Original synthetic shapes and untouched W142 R1 mesh."""
import os, json, hashlib, time, pathlib
import numpy as np
import warp as wp
ROOT=pathlib.Path(__file__).resolve().parent
wp.config.kernel_cache_dir=str(ROOT/'cache')
wp.init()
@wp.kernel
def ray_query(mesh:wp.uint64, origins:wp.array(dtype=wp.vec3), dirs:wp.array(dtype=wp.vec3), distances:wp.array(dtype=float), faces:wp.array(dtype=int)):
    i=wp.tid()
    q=wp.mesh_query_ray(mesh,origins[i],dirs[i],10.0)
    if q.result:
        distances[i]=q.t
        faces[i]=q.face
    else:
        distances[i]=-1.0
        faces[i]=-1

def warp_rays(vertices, triangles, origin, direction):
    v=np.ascontiguousarray(vertices,dtype=np.float32)
    f=np.ascontiguousarray(triangles,dtype=np.int32)
    m=wp.Mesh(points=wp.array(v,dtype=wp.vec3,device='cpu'),indices=wp.array(f.ravel(),dtype=wp.int32,device='cpu'))
    origins=wp.array(np.asarray(origin,dtype='f4'),dtype=wp.vec3,device='cpu')
    dirs=wp.array(np.asarray(direction,dtype='f4'),dtype=wp.vec3,device='cpu')
    d=wp.empty(len(origin),dtype=float,device='cpu')
    face=wp.empty(len(origin),dtype=int,device='cpu')
    wp.launch(ray_query,dim=len(origin),inputs=[m.id,origins,dirs,d,face],device='cpu')
    wp.synchronize_device('cpu')
    return d.numpy(),face.numpy()

def section_mesh(a,anterior,posterior,n=2048):
    angle=np.arange(n,dtype=float)*2*np.pi/n
    xy=np.stack([a*np.cos(angle),np.sin(angle)*np.where(np.sin(angle)>=0,posterior,anterior)],axis=1)
    v=np.vstack([np.c_[xy,np.full(n,-.05)],np.c_[xy,np.full(n,.05)],[[0,0,-.05],[0,0,.05]]])
    f=[]
    for i in range(n):
        j=(i+1)%n
        f.extend([[i,j,n+i],[j,n+j,n+i],[2*n,j,i],[2*n+1,n+i,n+j]])
    return v,np.array(f,dtype=np.int32)

def section_query(v,f,dx,offset):
    a=.08; xs=np.arange(-a+dx*offset,a,dx)
    n=len(xs)
    origins=np.r_[np.c_[xs,np.full(n,-.3),np.zeros(n)],np.c_[xs,np.full(n,.3),np.zeros(n)]]
    dirs=np.r_[np.tile([0,1,0],(n,1)),np.tile([0,-1,0],(n,1))]
    d,face=warp_rays(v,f,origins,dirs)
    good=(d[:n]>=0)&(d[n:]>=0)
    lo=-.3+d[:n][good].astype(float); hi=.3-d[n:][good].astype(float)
    area=np.sum(hi-lo)*dx
    centroid=np.sum((hi**2-lo**2)/2)*dx/area
    return {'rays':2*n,'hit_pairs':int(good.sum()),'area_mm2':float(area*1e6),'centroid_y_mm':float(centroid*1e3)}

def ray_oracle(v,f,origin,directions):
    # Independent double precision vectorized Moller-Trumbore; no Warp primitives.
    a=v[f[:,0]]; e1=v[f[:,1]]-a; e2=v[f[:,2]]-a
    ds=[]
    for p,d in zip(origin,directions):
        h=np.cross(d,e2); det=np.einsum('ij,ij->i',e1,h)
        good=np.abs(det)>1e-13
        inv=np.zeros_like(det); inv[good]=1/det[good]
        s=p-a; u=np.einsum('ij,ij->i',s,h)*inv
        q=np.cross(s,e1); vv=q@d*inv
        t=np.einsum('ij,ij->i',e2,q)*inv
        hit=good&(u>=0)&(vv>=0)&(u+vv<=1)&(t>=0)&(t<=10)
        ds.append(t[hit].min() if hit.any() else -1.0)
    return np.array(ds)

def actual_check():
    p=pathlib.Path(os.environ.get('LIVS_W142_BODY_NPZ',str(ROOT.parent/'w142-body/coarse12-r1/candidate-E.npz')))
    sha=hashlib.sha256(p.read_bytes()).hexdigest()
    if sha!='dc4e7e66d4c113fee73bf25d826d3fb5b2fca042054408042dfc1488031e94bc':
        raise ValueError('W142 original hash mismatch')
    z=np.load(p); v=z['exterior_v'].astype('f4').astype('f8'); f=z['exterior_f']
    rng=np.random.default_rng(20261228)
    origins=[]; dirs=[]
    for axis in range(3):
        for sign in [-1,1]:
            for _ in range(40):
                o=rng.uniform(v.min(0)-.04,v.max(0)+.04); o[axis]=(v.min(0)[axis]-.15 if sign==1 else v.max(0)[axis]+.15)
                d=np.zeros(3);d[axis]=sign
                origins.append(o);dirs.append(d)
    origins=np.asarray(origins,dtype='f4').astype('f8');dirs=np.asarray(dirs)
    ref=ray_oracle(v,f,origins,dirs)
    measured,faces=warp_rays(v,f,origins,dirs)
    repeat,repeatfaces=warp_rays(v,f,origins,dirs)
    hits=ref>=0; disagreement=int(np.sum(hits!=(measured>=0)))
    err=float(np.max(np.abs(ref[hits]-measured[hits])))
    return {'source_npz_sha256':sha,'vertices':len(v),'faces':len(f),'rays':len(ref),'oracle_hits':int(hits.sum()),'oracle_misses':int((~hits).sum()),'hit_disagreement':disagreement,'max_distance_error_mm':err*1000,'repeat_equal':bool(np.array_equal(measured,repeat) and np.array_equal(faces,repeatfaces)), 'pass':bool(disagreement==0 and err<1e-5 and np.array_equal(measured,repeat) and np.array_equal(faces,repeatfaces))}

def main():
    A=section_mesh(.08,.07,.11);B=section_mesh(.08,.11,.07)
    # Analytic controls, size equal but signed A/P centroid opposite.
    analytic_area=np.pi*.08*(.07+.11)/2*1e6
    analytic_delta=2*(4/(3*np.pi))*(.11-.07)*1000
    sweeps=[]
    for dx in [.012,.006,.003,.0001]:
        for offset in [.125,.375,.625,.875]:
            a=section_query(*A,dx,offset);b=section_query(*B,dx,offset)
            sweeps.append({'dx_mm':dx*1000,'offset':offset,'A':a,'B':b,'delta_mm':a['centroid_y_mm']-b['centroid_y_mm'],'area_rel_error':max(abs(a['area_mm2']/analytic_area-1),abs(b['area_mm2']/analytic_area-1))})
    fine=[x for x in sweeps if x['dx_mm']==.1]
    # Same-shape negative (exact duplicate must not be differentiated)
    a=section_query(*A,.003,.375);duplicate=section_query(*A,.003,.375)
    result={'warp_version':wp.__version__,'devices':[str(i) for i in wp.get_devices()],'analytic_area_mm2':analytic_area,'analytic_centroid_gap_mm':analytic_delta,'sweeps':sweeps,'duplicate_control_equal':a==duplicate,'synthetic_pass':bool(all(x['delta_mm']>0 for x in sweeps) and max(abs(x['delta_mm']-analytic_delta) for x in fine)<.05 and max(x['area_rel_error'] for x in fine)<.001 and a==duplicate),'actual_W142_R1_rays':actual_check()}
    (ROOT/'geometry-result.json').write_text(json.dumps(result,indent=2))
    print(json.dumps({k:v for k,v in result.items() if k!='sweeps'},indent=2))
    print('fine',fine)
if __name__=='__main__':main()
