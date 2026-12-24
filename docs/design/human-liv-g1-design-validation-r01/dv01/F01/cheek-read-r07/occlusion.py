"""Identify each *interior* first-hit disappearance, excluding empty background.

The head is a single continuous closed surface. Its visible fold is an
occluding contour. It need not be an anatomical junction.
"""
import argparse
import csv
from pathlib import Path
import json
from hashlib import sha256
import numpy as np
from read_rows import CAMERA,mesh,project


def sections(data,y):
    fglobal,f,X,V,lo,hi,z,eye=data
    fi=np.flatnonzero((lo<=y)&(hi>y))
    a=f[fi]
    b=np.roll(a,-1,axis=1)
    k=(V[a]<=y)!=(V[b]<=y)
    i,j=a[k],b[k]
    h=(y-V[i])/(V[j]-V[i])
    u=(X[i]*(1.-h)+X[j]*h).reshape(-1,2)
    inv=((1.-h)/z[i]+h/z[j]).reshape(-1,2)
    return u,inv,fglobal[fi],eye


def visible_edges(data,t,cam,y,side):
    x,inv,index,eye=sections(data,y)
    x*=side
    low,high=x.min(axis=1),x.max(axis=1)
    def hits(q):
        c=np.flatnonzero((low<q)&(high>q))
        return c[np.argsort(-depth(c,q))]
    def depth(i,q):
        a=(q-x[i,0])/(x[i,1]-x[i,0])
        return eye-1./(inv[i,0]*(1.-a)+inv[i,1]*a)
    def xyz(q,front):
        scale=(eye-front)*cam['width_mm']/400./cam['d_mm']
        c=cam['center_mm']
        return [c[0]-side*q*scale,front,c[2]-(y-161.)*scale]
    # Both projections terminating at the same mesh edge identify a fold.
    # No assumption about its position within the lateral half-profile.
    ends=np.sort(high[(high>=40.)&(high<=80.)])
    centers=(ends[1:]+ends[:-1])*.5
    centers=centers[np.diff(ends)<1e-9]
    edges=[]
    for end in centers:
        distances=np.abs(x.ravel()-end)
        eps=min(.00001,float(np.min(distances[distances>1e-9]))*.25)
        left=hits(end-eps)
        right=hits(end+eps)
        if len(right)==0 or len(left)<4:continue
        if not np.all(np.abs(high[left[:2]]-end)<1.e-9):continue
        a,b=depth(left[:2],end)
        if abs(a-b)>.0001:continue
        if len(left)!=len(right)+2:raise ValueError('Simultaneous fold')
        f,g,h=map(int,index[[left[0],left[1],right[0]]])
        shared=sorted(set(t[f].tolist()).intersection(t[g]))
        if len(shared)!=2:raise ValueError('Nonadjacent tangent faces')
        exposed=float(depth(right[0],end))
        if abs(depth(left[2],end)-exposed)>.0001:raise ValueError('Lost inner branch')
        front=(a+b)*.5
        if front<=exposed:raise ValueError('Inverted branch')
        r=174.5+side*end
        edges.append(dict(V=y,screen='left' if side<0 else 'right',sequence=len(edges)+1,
            U=r,pixel_x=500.+(r-174.5)*2.5,pixel_y=500.+(y-161.)*2.5,
            hits_before=len(left),hits_after=len(right),tangent_X=xyz(end,front)[0],
            tangent_Y=front,tangent_Z=xyz(end,front)[2],revealed_X=xyz(end,exposed)[0],
            revealed_Y=exposed,revealed_Z=xyz(end,exposed)[2],jump_Y=front-exposed,
            near_face=f,back_face=g,revealed_face=h,edge_vertex_0=shared[0],edge_vertex_1=shared[1]))
    return edges


def run(path,camfile,rev,dense,out):
    if sha256(camfile.read_bytes()).hexdigest()!=CAMERA:raise ValueError('Camera hash')
    cam=json.loads(camfile.read_text())['art_head']
    p,t=mesh(path,rev)
    data=project(p,t,cam)
    v=np.load(dense,allow_pickle=False)['V']
    result=[]
    for y in v:
        for side in (-1,1):
            events=visible_edges(data,t,cam,y,side)
            if y in (189.2,192.,195.,198.,205.,211.,216.4) or len(events)!=1:
                print(float(y),side,[(round(float(a['U']),5),a['hits_before'],a['hits_after'],round(float(a['jump_Y']),3)) for a in events])
            result.extend(events)
    with out.open('x') as s:
        w=csv.DictWriter(s,list(result[0]),lineterminator='\n')
        w.writeheader()
        for row in result:
            w.writerow({k:(f'{val:.8f}' if isinstance(val,(float,np.floating)) else val) for k,val in row.items()})


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('mesh',type=Path)
    ap.add_argument('camera',type=Path)
    ap.add_argument('revision',choices=['06','07'])
    ap.add_argument('dense',type=Path)
    ap.add_argument('csv',type=Path)
    cfg=ap.parse_args()
    run(cfg.mesh,cfg.camera,cfg.revision,cfg.dense,cfg.csv)
