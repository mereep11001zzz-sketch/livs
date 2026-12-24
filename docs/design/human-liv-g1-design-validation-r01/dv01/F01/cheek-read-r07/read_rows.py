"""Fixed portrait rows in F01. No reliance on landmark positions or alpha."""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import numpy as np

CAMERA='564b509a2aecfeaed857afe42ac81cfe6f274b1127b12e709193a03b2c628198'
BODIES={'06':'ec5d8d4bf6b49fc95a4603ed25fe4a3ecaadc1b8c2384bbe64fa9fc9b39f26a0',
        '07':'cdc9e87088cfb753dae210bd779769ebbf2569cf6014838555dcbc21a6718d93'}
TOPOLOGY='ebccaf1cb927e91ae72dda80d6d91b5acf8b78a3bca3b9b31c4b668a32a6a603'


def digest(a):return sha256(np.ascontiguousarray(a)).hexdigest()


def mesh(path,rev):
    m=path if isinstance(path,dict) else np.load(path,allow_pickle=False)
    if 'Body' in m:
        v=(m['Body']*.001).astype(np.float32).astype(float)*1000.
        t=m['Body_T'].astype(np.int32)
    else:
        v,t=m['v'],m['t']
    if digest((v*.001).astype(np.float32))!=BODIES[rev] or digest(t)!=TOPOLOGY:
        raise ValueError('Unknown F01 pose or topology')
    return v,t


def project(v,t,cam):
    fglobal=np.flatnonzero((v[:,2]>1450.)[t].any(axis=1))
    ids,idx=np.unique(t[fglobal],return_inverse=True)
    f=idx.reshape(-1,3)
    u,w,n=np.asarray(cam['uvw'])
    p=v[ids]
    c=np.array(cam['center_mm'])
    d=cam['d_mm']
    z=d-(p-c)@n
    factor=d*400./cam['width_mm']/z
    X=(p-c)@u*factor
    V=161.-(p-c)@w*factor
    lo=V[f].min(axis=1)
    hi=V[f].max(axis=1)
    return fglobal,f,X,V,lo,hi,z,c[1]+d


def intersect(data,y,rays):
    fglobal,f,X,V,lo,hi,z,eye=data
    fi=np.flatnonzero((lo<=y)&(hi>y))
    a=f[fi]
    b=np.roll(a,-1,axis=1)
    inclusions=(V[a]<=y)!=(V[b]<=y)
    i=a[inclusions]
    j=b[inclusions]
    h=(y-V[i])/(V[j]-V[i])
    u=(X[i]*(1.-h)+X[j]*h).reshape(-1,2)
    reciprocal=((1.-h)/z[i]+h/z[j]).reshape(-1,2)
    # Half-open spans avoid double-counting shared triangle edges.
    starts=np.searchsorted(rays,u.min(axis=1),'left')
    ends=np.searchsorted(rays,u.max(axis=1),'left')
    count=ends-starts
    line=np.repeat(np.arange(len(a)),count)
    pix=np.arange(count.sum())+np.repeat(starts-np.cumsum(count)+count,count)
    h=(rays[pix]-u[line,0])/(u[line,1]-u[line,0])
    inv=reciprocal[line,0]+h*(reciprocal[line,1]-reciprocal[line,0])
    order=np.lexsort((-inv,pix))
    pix=pix[order]
    ycoord=eye-1./inv[order]
    faces=fglobal[fi[line[order]]]
    hits=np.bincount(pix,minlength=len(rays))
    index=np.arange(len(pix))-np.repeat(hits.cumsum()-hits,hits)
    Ys=np.full((len(rays),4),np.nan)
    F=np.full((len(rays),4),-1,np.int32)
    inside=index<4
    Ys[pix[inside],index[inside]]=ycoord[inside]
    F[pix[inside],index[inside]]=faces[inside]
    if np.any(hits%2):raise ValueError('Open or tangential row '+str(y))
    return Ys,F,hits.astype(np.uint8)


def extract(meshpath,camfile,rev,out):
    if sha256(camfile.read_bytes()).hexdigest()!=CAMERA:raise ValueError('Camera hash')
    cam=json.loads(camfile.read_text())['art_head']
    v,t=mesh(meshpath,rev)
    data=project(v,t,cam)
    radius=np.arange(0,80.0001,.05)
    a=np.r_[-radius[:0:-1],radius]
    rows=np.unique(np.r_[np.arange(178.,225.001,.5),189.2,216.4])
    lines=[intersect(data,y,a) for y in rows]
    Y,F,count=[np.array(q) for q in zip(*lines)]
    e=(cam['center_mm'][1]+cam['d_mm']-Y[:,:,0])*(cam['width_mm']/400./cam['d_mm'])
    X=cam['center_mm'][0]-a[None,:]*e
    Z=cam['center_mm'][2]-(rows[:,None]-161.)*e
    with out.open('xb') as io:
        np.savez_compressed(io,version=rev,R=a,V=rows,X=X,Z=Z,Y=Y,F=F,count=count)
    for side in [-1,1]:
        order=np.flatnonzero((side*a>47)&(side*a<79))[::side]
        for y in [189.2,192.,195.,198.,205.,211.,216.4]:
            j=int(np.where(rows==y)[0][0])
            d=Y[j,order,0]
            k=np.nanargmin(np.diff(d))
            print(rev,side,y,'max drop',round(float(d[k]-d[k+1]),2),'U',round(float(a[order[k]]+174.5),2),'Y',np.round(Y[j,order[k]],2),'to',np.round(Y[j,order[k+1]],2),'counts',count[j,order[k:k+2]])
            print('Y, R 49..78',np.round(d[39::20],1))


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('mesh',type=Path)
    ap.add_argument('camera',type=Path)
    ap.add_argument('revision',choices=['06','07'])
    ap.add_argument('output',type=Path)
    cfg=ap.parse_args()
    extract(cfg.mesh,cfg.camera,cfg.revision,cfg.output)
