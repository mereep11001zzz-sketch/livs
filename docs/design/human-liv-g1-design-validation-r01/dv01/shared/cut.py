"""Plane sections of oriented triangle shells. All coordinates in millimetres.

No convexification, 2D thickness guess, raster tracing, inferred joints or shape fitting.
Each ordered chain is assembled by shared mesh edge ID. A single full cycle is required.
"""
from dataclasses import dataclass
from pathlib import Path
import csv, json, hashlib
import numpy as np

def unit(v):
    v=np.asarray(v,dtype=float)
    if np.linalg.norm(v)<1e-10:raise ValueError(v)
    return v/np.linalg.norm(v)
def inside(poly,p):
    a,b=poly,np.roll(poly,-1,axis=0)
    hit=(a[:,1]>p[1])!=(b[:,1]>p[1])
    a,b=a[hit],b[hit]
    return bool((a[:,0]+(p[1]-a[:,1])*(b[:,0]-a[:,0])/(b[:,1]-a[:,1])>p[0]).sum()%2)
def bounds(poly):
    change=np.roll(poly,-1,axis=0)
    dx,dy=np.ptp(poly,axis=0)
    ar=.5*(poly[:,0]@change[:,1]-poly[:,1]@change[:,0])
    return float(dx),float(dy),float(np.linalg.norm(change-poly,axis=1).sum()),float(ar)
def basis(n,right=(1,0,0)):
    n=unit(n)
    if abs(right@n)>.97:right=np.array([0,1,0])
    u=unit(right-n*(right@n))
    return np.array([u,np.cross(n,u),n])
def heft(v,t):
    area=volume=0.
    moment=np.zeros(3)
    for i in range(0,len(t),90000):
        seg=t[i:i+90000]
        a,b,c=[v[seg[:,j]] for j in range(3)]
        cross=np.cross(b-a,c-a)
        area+=.5*np.linalg.norm(cross,axis=1).sum()
        w=(cross*a).sum(1)/6
        moment+=(a+b+c).T@w*.25
        volume+=w.sum()
    return dict(area_cm2=area*.01,signed_volume_cm3=volume*.001,volume_centroid_mm=(moment/volume).tolist())
def roundvec(x):return [round(float(i),6) for i in x]
def json_save(path,data):
    path=Path(path)
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
def table(path,rows):
    assert rows,path
    with open(path,'w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)

@dataclass
class Plane:
    name:str
    title:str
    group:str
    loc:np.ndarray
    axis:np.ndarray
    note:str
    anchor:np.ndarray
    is_local:bool=False
    def record(self,off):
        u,v,n=self.axis
        return dict(id=self.name,title=self.title,region=self.group,definition=self.note,
                    center=roundvec(self.loc+n*off),u=roundvec(u),v=roundvec(v),normal=roundvec(n),
                    perturbation_mm=off,anchor=roundvec(self.anchor),local=self.is_local)
    def pick(self,polys):
        if not polys or self.is_local:return None,False
        anchor=self.axis[:2]@(self.anchor-self.loc)
        hits=[i for i,q in enumerate(polys) if inside(q,anchor)]
        if hits:return hits[0],True
        return int(np.argmin([np.linalg.norm(poly-anchor,axis=1).min() for poly in polys])),False
def plane(name,title,group,pos,normal=(0.,0.,1.),note='',anchor=None,local=False):
    return Plane(name,title,group,np.array(pos,float),basis(normal),note,np.array(anchor if anchor is not None else pos,float),local)

class Mesh:
    def __init__(self,v,t):
        self.v=np.asarray(v,dtype=np.float64)
        self.t=t
        self.limits={}
        assert t.ndim==2 and t.shape[1]==3 and v.shape[1]==3
    def common(self,index):
        if index not in self.limits:
            q=self.v[:,index][self.t]
            self.limits[index]=(np.min(q,axis=1),np.max(q,axis=1))
        return self.limits[index]
    def lines(self,pl):
        n=pl.axis[2]
        axis=int(np.argmax(abs(n)))
        off=0.
        k=float(pl.loc@n)
        for i in range(4):
            if abs(n[axis]-1)<1e-14 and np.count_nonzero(n)==1:
                lo,hi=self.common(axis)
                t=self.t[(lo<=k)&(hi>=k)]
                val=self.v[t,axis]-k
            else:
                d=self.v@n-k
                tri=d[self.t]
                keep=(tri.min(1)<=0)&(tri.max(1)>=0)
                t=self.t[keep];val=tri[keep]
            if not len(t):return [],off
            if abs(val).min()>1e-9:break
            off+=[.00073,.00037,.00011][min(i,2)];k=float(pl.loc@n)+off
        else:raise ValueError(('cut on vertex',pl.name))
        sign=val>0
        # For a CCW segment the edge with signed distance increasing crosses second.
        nxt=np.array([1,2,0])
        ids1=np.argmax(sign&~sign[:,nxt],axis=1)
        ids2=np.argmax(~sign&sign[:,nxt],axis=1)
        ar=np.arange(len(t))
        segments=[]
        for ix in [ids1,ids2]:
            a,b=t[ar,ix],t[ar,nxt[ix]]
            segments.append(np.minimum(a,b).astype(np.int64)*len(self.v)+np.maximum(a,b))
        ids,inverse,counts=np.unique(np.concatenate(segments),return_inverse=True,return_counts=True)
        if len(ids)!=len(t) or np.any(counts!=2):
            raise ValueError(('open/nonmanifold cut',pl.name,len(t),len(ids),np.unique(counts,return_counts=True)))
        a,b=self.v[ids//len(self.v)],self.v[ids%len(self.v)]
        rat=(k-a@n)/((b-a)@n)
        coords=(a+(b-a)*rat[:,None]-pl.loc)@pl.axis[:2].T
        first,last=inverse.reshape(2,-1)
        if np.any(np.bincount(first,minlength=len(t))!=1):
            raise ValueError(('inconsistent winding',pl.name))
        # Descending edge to ascending edge. Verify positive area on an outward-oriented cube.
        neighbors=np.empty(len(t),dtype=np.int32)
        neighbors[first]=last
        nxt=neighbors.tolist();used=bytearray(len(t));pieces=[]
        for e in range(len(nxt)):
            if used[e]:continue
            i=e;cycle=[]
            while not used[i]:
                used[i]=1;cycle.append(i)
                i=nxt[i]
            if i!=e or len(cycle)<3:raise ValueError(('bad loop',pl.name,len(cycle)))
            poly=coords[cycle]
            pieces.append(poly)
        return sorted(pieces,key=lambda p:-abs(bounds(p)[-1])),off
    def horizontal_volume(self,step=5.0):
        lo,hi=self.v[:,2].min(),self.v[:,2].max()
        vs=0.;npolys=0
        for start in np.arange(lo,hi,step):
            dh=min(hi-start,step)
            pl=plane('Z','volume','Z',(0,0,start+dh/2))
            loops,off=self.lines(pl)
            vs+=sum(bounds(q)[3] for q in loops)*dh
            npolys+=len(loops)
        return dict(step_mm=step,sections=int(np.ceil((hi-lo)/step)),loops=npolys,volume_cm3=vs*.001)

def test():
    v=np.array([[x,y,z] for x in [-3.,3.] for y in [-5.,5.] for z in [-10.,10.]])
    from scipy.spatial import ConvexHull
    t=ConvexHull(v).simplices.copy()
    for a in t:
        x,y,z=v[a]
        if np.cross(y-x,z-x)@x<0:a[1],a[2]=a[2],a[1]
    m=Mesh(v,t)
    pp=plane('cube','cube','box',(0,0,0))
    poly=m.lines(pp)[0][0]
    print('cube',bounds(poly),heft(v,t),m.horizontal_volume(1))
    np.testing.assert_allclose(bounds(poly),[6,10,32,60])
    np.testing.assert_allclose(heft(v,t)['signed_volume_cm3'],1.2)
    np.testing.assert_allclose(m.horizontal_volume(1)['volume_cm3'],1.2)
    a=plane('angle','angle','box',(0,0,0),normal=(0,.6,.8))
    np.testing.assert_allclose(bounds(m.lines(a)[0][0]),[6,12.5,37,75])
    v2=np.vstack([v+[10,0,0],v-[10,0,0],.7*v+[10,0,0]])
    t2=np.vstack([t,t+8,t[:,::-1]+16])
    q=Mesh(v2,t2).lines(pp)[0]
    np.testing.assert_allclose(sum(bounds(i)[3] for i in q),60+60-60*.7**2)
    assert len(q)==3
    fail=False
    try:Mesh(v,t[~np.any(t==0,axis=1)]).lines(pp)
    except ValueError:fail=True
    assert fail
    print('PASS cube / oblique / two components + cavity / missing faces')
if __name__=='__main__':test()
