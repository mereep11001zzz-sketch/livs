import ctypes as C, numpy as np, json, importlib
from PIL import Image
r=importlib.import_module('render-review')
dll=C.CDLL('/tmp/w141-raster-d.so');fun=dll.raster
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
paths=sorted((r.WORK/'w141-body').glob('D-skin-preview.npz'))
r.origin=np.array([0.,0.,.89]);r.scale=460.
wide=[r.board('wide-'+p.stem,p)for p in paths]
r.origin=np.array([0.,0.,.99]);r.scale=850.
crop=[r.board('crop-'+p.stem,p)for p in paths]
r.views=[('後上斜め',(1,1,.4),(.65,.8,.65)),('後下斜め',(1,1,-.35),(.6,.85,.2)),('背面',(0,1,0),(-.55,.8,.7))]
r.origin=np.array([0.,0.,.91]);r.scale=620.
rear=[r.board('rear-'+p.stem,p)for p in paths]
(r.ROOT/'map.json').write_text(json.dumps({'wide':wide,'crop':crop,'rear':rear},indent=2))
