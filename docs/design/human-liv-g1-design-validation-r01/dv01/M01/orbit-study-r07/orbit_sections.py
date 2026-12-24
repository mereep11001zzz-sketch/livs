"""実測した第6稿と局所試写の眼裂周辺の幾何比較。正面は瞳高から下向き d。"""
from pathlib import Path
import json
import sys
import numpy as np


def read(folder):
    with np.load(folder/'orbit-rays.npz',allow_pickle=False) as data:
        return {k:data[k] for k in data.files}


def num(value):
    return round(float(value),5) if np.isfinite(value) else None


def band_summary(d,x,points,baseline):
    fi,y,nx,ny,nz,exit_y,ey=np.moveaxis(points,2,0)
    zfi,zy,_,_,_,zexit,zey=np.moveaxis(baseline,2,0)
    on_eye=np.isfinite(ey)
    eye=on_eye&(ey>y)
    same_eye=np.array_equal(ey,zey,equal_nan=True)
    prior=on_eye&(ey>zy)
    side={
        'grid_rays':int(fi.size),'body_hits':int((fi>=0.).sum()),'globe_hits':int(on_eye.sum()),
        'first_is_globe':int(eye.sum()),'first_hit_type_changed':int((prior!=eye).sum()),
        'same_eye_grid':same_eye,'eye_socket_exit_class_changes':int(np.count_nonzero(np.isnan(zexit)!=np.isnan(exit_y))),
        'max_depth_change_exit_mm':num(np.nanmax(abs(exit_y-zexit))),
        'changed_first_polygon_count':int((fi!=zfi).sum()),
    }
    if not same_eye or not np.array_equal(eye,prior):
        raise ValueError('Eye mask changed')
    if (fi<0).any():
        raise ValueError('Missing body ray')
    # 前方から 0.5 mm × 0.25 mm で調べた体表の最初の交点。
    # 2 mm の両側に計 17 点を使って、前後方向 Y の縦断の曲率を最小二乗近似。
    q=np.arange(-2.,2.01,.25)
    V=np.stack((q*q,q,np.ones_like(q)),axis=1)
    inv=np.linalg.pinv(V)
    windows=np.lib.stride_tricks.sliding_window_view(y,len(q),axis=0)
    a,b,_=np.einsum('li,jki->ljk',inv,windows)
    k=2.*a/(1.+b*b)**1.5
    c=d[8:-8]
    band=(c>=11.)&(c<=23.)
    xs=(x>=20.)&(x<=52.)
    kk=k[band][:,xs]
    # d 間隔 1 mm で隣接する割線の角度差を求める。
    rows=(d>=10.)&(d<=23.)&(np.mod(d,1)==0.)
    dg=np.diff(y[rows],axis=0)
    angles=np.degrees(np.arctan(dg))
    turns=np.abs(np.diff(angles,axis=0))
    secondary=(d[rows][1:-1]>=15.)
    # 差の絶対値は立ち上がりを含む。二段目の折り返しは符号を区別する。
    dropped=-np.diff(angles,axis=0)[secondary,:]
    width=y-exit_y
    lid=xs[None,:]&(d[:,None]>=9.)&(d[:,None]<=12.)
    tested=lid&np.isfinite(width)
    if not np.all(np.isfinite(width[~np.isnan(width)])) or np.nanmin(width)<=0.:
        raise ValueError('Inverted exit')
    side['lid_thickness_along_Y_d9_to_12_X20_52']={
        'total':int(lid.sum()),'measured':int(tested.sum()),'min_mm':num(width[tested].min()),
        'median_mm':num(np.median(width[tested])),'max_mm':num(width[tested].max()),
        'max_difference_from_r06_mm':num(np.nanmax(abs(width[tested]-(zy-zexit)[tested])))}
    side['patch_X20_52_d11_23']={
        'curve_min_per_mm':num(np.min(kk)),'curve_max_per_mm':num(np.max(kk)),
        'curve_95abs_per_mm':num(np.percentile(abs(kk),95)),
        'max_turn_deg':num(turns[:,xs].max()),'max_absolute_turn_deg_d15_22':num(turns[secondary][:,xs].max()),
        'max_slope_drop_deg_d15_22':num(dropped[:,xs].max()),
        'p95_slope_drop_deg_d15_22':num(np.percentile(dropped[:,xs],95)),
        'turn_95_deg':num(np.percentile(turns[:,xs],95)),'max_positive_slope':num(dg[:,xs].max()),
    }
    # 個々の断面を光の主観と分離して残す。
    side['profiles']={}
    station=np.arange(9.,26.01,1.)
    select=np.isin(d,station)
    for pos in [18.,22.,26.,30.,36.,40.,44.,48.,52.,56.]:
        j=np.flatnonzero(x==pos)[0]
        li=(d>=9.5)&(d<=17.)
        up=(d>=9.)&(d<=11.)
        small=np.argmin(y[li,j])
        highest=np.argmax(y[up,j])
        side['profiles']['X'+str(pos)]={
            'd_mm':station.tolist(),
            'front_Y_mm':[num(v) for v in y[select,j]],'exit_Y_mm':[num(v) for v in exit_y[select,j]],
            'thickness_mm':[num(v) for v in width[select,j]],'globe_mm':[num(v) for v in ey[select,j]],
            'trough_d_mm':num(d[li][small]),'lip_to_trough_Y_diff_mm':num(y[up,j][highest]-y[li,j][small]),
            'max_positive_slope':num(dg[:,j].max()),'max_turn_deg':num(turns[:,j].max()),
            'max_absolute_turn_deg_d15_22':num(turns[secondary,j].max()),
            'max_slope_drop_deg_d15_22':num(dropped[:,j].max()),
            'curve_min_per_mm':num(k[band,j].min()),'curve_max_per_mm':num(k[band,j].max())}
    return side


def main(root,*versions):
    folder=Path(root)
    ref=read(folder/'R06')
    for code in versions:
        current=read(folder/code)
        assert all(np.array_equal(ref[t],current[t]) for t in ('d','x'))
        values={k:band_summary(current['d'],current['x'],current[k],ref[k]) for k in ('R','L')}
        (folder/code/'sections.json').write_text(json.dumps(values,indent=2,allow_nan=False)+'\n')
        for k,v in values.items():
            print(code,k,{a:b for a,b in v.items() if a!='profiles'})
            if k=='R':
                for x,w in v['profiles'].items():
                    print(x,*(str(w[t]) for t in ('trough_d_mm','lip_to_trough_Y_diff_mm','max_positive_slope','max_turn_deg','max_absolute_turn_deg_d15_22','curve_max_per_mm')))


if __name__=='__main__':
    main(*sys.argv[1:])
