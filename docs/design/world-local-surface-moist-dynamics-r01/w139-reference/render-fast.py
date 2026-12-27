import ctypes as C, numpy as np, json, importlib
from PIL import Image
r=importlib.import_module('render-review')
dll=C.CDLL('/tmp/w139-raster.so');fun=dll.raster
fun.argtypes=[C.c_void_p]*3+[C.c_long,C.c_int,C.c_int,C.c_void_p,C.c_void_p]
def render(v,f,camera,light):
    eye=r.unit(camera); right=r.unit(np.cross([0.,0.,1.],eye)); up=np.cross(eye,right)
    q=v-r.origin; p=np.ascontiguousarray(np.stack([r.W/2+q@right*r.scale,r.H/2-q@up*r.scale,q@eye],axis=1),dtype=np.float64)
    fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
    n=np.zeros_like(v)
    for i in range(3): np.add.at(n,f[:,i],fn)
    n/=np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-15)
    s=np.ascontiguousarray(.36+.64*np.clip(n@r.unit(light),0.,1.),dtype=np.float64)
    f=np.ascontiguousarray(f,dtype=np.int64); zz=np.full((r.H,r.W),-1e9);out=np.broadcast_to(r.BG,(r.H,r.W,3)).astype(np.uint8).copy()
    fun(p.ctypes.data,f.ctypes.data,s.ctypes.data,len(f),r.W,r.H,zz.ctypes.data,out.ctypes.data)
    return Image.fromarray(out)
r.render=render
s=r.src/'stage1__field-local__geometry.npz';files=sorted((r.WORK/'w139-body').glob('candidate-*.npz'),key=r.sha)
digital=r.board('fast-M',s);a=np.asarray(Image.open(r.ROOT/'fast-M.png'));b=np.asarray(Image.open(r.WORK/'w133-visual/M-old.png'))
d=np.abs(a[37:437].astype(int)-b[37:437].astype(int)); print('old same pixels',np.count_nonzero(d==0),d.size,'max',d.max(),flush=True)
rows=[r.board('fast-X'+str(i+1),p) for i,p in enumerate(files)]
r.origin=np.array([0.,0.,.89]);r.scale=460.
wide=[r.board('fast-wide-M',r.WORK/'w138-body/candidate-M.npz'),r.board('fast-wide-O',r.WORK/'w138-body/candidate-O.npz'),r.board('fast-wide-Q',r.WORK/'w138-body/candidate-Q.npz')]+[r.board('fast-wide-X'+str(i+1),p) for i,p in enumerate(files)]
(r.ROOT/'fast-map.json').write_text(json.dumps({'validation':{'old_render_sha':digital,'pixel_values_equal':int(np.count_nonzero(d==0)),'pixel_values_count':int(d.size),'max_diff':int(d.max())},'views':r.views,'crop':rows,'wide':wide},indent=2,ensure_ascii=False)+'\n')
