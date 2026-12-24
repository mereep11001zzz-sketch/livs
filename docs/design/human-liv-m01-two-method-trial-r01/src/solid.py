"""Checks of actual evaluated triangles, world units in mm. C ABI of mesh_check.cpp."""
from pathlib import Path
import ctypes as ct
from contextlib import contextmanager
import json
import numpy as np
import subprocess


def kernel(folder):
    folder=Path(folder)
    source=Path(__file__).with_name('mesh_check.cpp')
    so=folder/'mesh.so'
    if not so.is_file():
        subprocess.run(['g++','-std=c++17','-O3','-shared','-fPIC',str(source),'-o',str(so)],check=True)
    lib=ct.CDLL(str(so.resolve()))
    ptr,num=ct.c_void_p,ct.c_int
    for name,out,args in [('make_tree',ptr,[num,num,ptr,ptr]),('release_tree',None,[ptr]),
                          ('inspect_mesh',num,[ptr,ptr,ptr,ct.c_size_t]),
                          ('distances',num,[ptr,num,ptr,ptr,ptr])]:
        fun=getattr(lib,name)
        fun.restype,fun.argtypes=out,args
    return lib


class Surface:
    def __init__(self,lib,v,t):
        self.lib=lib
        self.v=np.ascontiguousarray(v,dtype=np.float64)
        self.t=np.ascontiguousarray(t,dtype=np.int32)
        assert self.t.min()>=0 and self.t.max()<len(self.v) and np.isfinite(self.v).all()
        assert self.v.shape[1]==self.t.shape[1]==3
        self.handle=lib.make_tree(len(v),len(t),self.v.ctypes.data,self.t.ctypes.data)
        assert self.handle

    def test(self,other=None):
        data=ct.create_string_buffer(100000)
        status=self.lib.inspect_mesh(self.handle,other.handle if other else None,data,len(data))
        assert status==0
        return json.loads(data.value)

    def dist(self,points):
        p=np.ascontiguousarray(points,np.float64).reshape(-1,3)
        d=np.empty(len(p),np.float64)
        tri=np.empty(len(p),np.int32)
        assert self.lib.distances(self.handle,len(p),p.ctypes.data,d.ctypes.data,tri.ctypes.data)==0
        return d,tri

    def __enter__(self):
        return self

    def __exit__(self,*exc):
        self.lib.release_tree(self.handle)


def summary(obj):
    t=obj.test()
    print('TOPO', {k:v for k,v in t.items() if not k.endswith('_examples') and v!=0})
    if t['dihedral_over_90_deg']:
        print('steep',np.round(obj.v[obj.t[t["dihedral_over_90_deg_examples"][:4]]].mean(1),2))
    for k,result in obj.test(obj).items():
        if isinstance(result,dict) and result['pairs']:
            print(k,result['pairs'],'bounds',np.round(result['aabb_overlap_extent_mm'],2))
            ids=result['sample_triangle_ids'][:4]
            print('pairs',ids)
            print(np.round(obj.v[obj.t[ids]].mean(2),2))
    for s in [1,-1]:
        p=obj.v-np.array([35.28*s,111.55,1691.])
        d=np.linalg.norm(p,axis=1)-22.45
        print('corneal margin',s,d.min(),obj.v[d.argmin()].round(2),np.sum(d<0))
