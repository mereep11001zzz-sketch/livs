"""Fixed registered perspective sections through the FRONT surface of Body."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter1d

def generate(v,t,cam,a=np.arange(135.,215.01,.1),b=np.arange(196.,221.01,.5)):
    # Crop only outside the full extent required by all section rays.
    m=(np.abs(v[:,0])<45)&(v[:,1]>80)&(v[:,2]>1515)&(v[:,2]<1563)
    ids,ix=np.unique(t[m[t].any(axis=1)],return_inverse=True)
    p=v[ids]
    f=ix.reshape(-1,3)
    c=np.array(cam['center_mm'])
    d=cam['d_mm']
    u,w,n=np.asarray(cam['uvw'])
    depth=d-(p-c)@n
    scale=d*400./cam['width_mm']/depth
    X=174.5+(p-c)@u*scale
    Y=161.-(p-c)@w*scale
    TT=Y[f]
    low=TT.min(axis=1)
    high=TT.max(axis=1)
    arr=[]
    for y in b:
        tri=f[(low<=y)&(high>y)]
        # Intersect triangles with one horizontal projected line.
        t0=tri
        t1=np.roll(tri,-1,axis=1)
        use=(Y[t0]<=y)!=(Y[t1]<=y)
        i,j=t0[use],t1[use]
        k=(y-Y[i])/(Y[j]-Y[i])
        x=(X[i]*(1.-k)+X[j]*k).reshape(-1,2)
        inv=((1.-k)/depth[i]+k/depth[j]).reshape(-1,2)
        mask=(a[None,:]>=x.min(axis=1)[:,None]-1e-8)&(a[None,:]<=x.max(axis=1)[:,None]+1e-8)
        row,col=np.where(mask)
        blend=(a[col]-x[row,0])/(x[row,1]-x[row,0])
        z=inv[row,0]*(1.-blend)+inv[row,1]*blend
        nearest=np.zeros_like(a)
        np.maximum.at(nearest,col,z)
        if nearest.min()<=0:raise RuntimeError(y)
        eye_distance=1./nearest
        ucoord=(a-174.5)*cam['width_mm']/400.
        wcoord=-(y-161.)*cam['width_mm']/400.
        h=(c+(d-eye_distance[:,None])*n+(ucoord[:,None]*u+wcoord*w)*eye_distance[:,None]/d)
        arr.append(h)
    return np.stack(arr)

def write(folder,pos,a,b):
    vals=pos[:,:,1]
    filt=gaussian_filter1d(vals, .6/(a[1]-a[0]),axis=1)
    first=np.gradient(filt,a,axis=1)
    scale=np.maximum(.1,-np.gradient(pos[:,:,0],a,axis=1))
    tangent=np.arctan(first/scale)
    bend=np.gradient(tangent,a,axis=1)*np.cos(tangent)/scale
    np.savez_compressed(folder/'depth.npz',position=pos,u=a,v=b,tangent=tangent,curvature=bend)
    for y in (204.,206.,207.,208.,209.,210.,211.,212.):
        j=int(np.argmin(np.abs(y-b)))
        samples=np.arange(141,209,1.)
        yy=np.interp(samples,a,vals[j])
        angle=np.rad2deg(np.interp(samples,a,tangent[j]))
        if y==204.:
            print('   v  ',' '.join('%4d'%xx for xx in np.r_[samples[:24],samples[-24:]]))
        for mark,dd in [('Y ',yy),('θ ',angle)]:
            print(mark,'%3d'%y,' '.join('%4d'%xx for xx in np.rint(np.r_[dd[:24],dd[-24:]])))

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('mesh',type=Path)
    ap.add_argument('cameras',type=Path)
    ap.add_argument('folder',type=Path)
    ap.add_argument('--layer',type=Path)
    cfg=ap.parse_args()
    data=np.load(cfg.mesh,allow_pickle=False)
    if 'v' in data and 't' in data:
        v,t=data['v'],data['t']
    else:
        # Native source recipe before the Blender metre conversion.
        v=(data['Body']*.001).astype(np.float32).astype(np.float64)*1000.
        t=data['Body_T'].astype(np.int32)
    assert hashlib.sha256(v).hexdigest()=='e8b01a2f3df7f8cdcd6c7a63765e23c2445932af702258a24b053f710e72d3d9'
    assert hashlib.sha256(t).hexdigest()=='ebccaf1cb927e91ae72dda80d6d91b5acf8b78a3bca3b9b31c4b668a32a6a603'
    if cfg.layer:
        x=np.load(cfg.layer,allow_pickle=False)
        assert np.array_equal((x['base']*.001).astype(np.float32).astype(float)*1000.,v[x['ids']])
        v[x['ids']]=((x['base']+x['delta'])*.001).astype(np.float32).astype(float)*1000.
    cam=json.loads(cfg.cameras.read_text())['art_head']
    a=np.linspace(135.,215.,801)
    b=np.linspace(196.,221.,51)
    p=generate(v,t,cam,a,b)
    cfg.folder.mkdir(exist_ok=True)
    write(cfg.folder,p,a,b)
