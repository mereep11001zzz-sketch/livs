"""Preserve first readings and their repeatability against the matched native render.

Does not revise a point, adjust its allowed interval, or weight the two readings.
"""
from pathlib import Path
import argparse
import json
import sys

import numpy as np
from PIL import Image

DV=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(DV/'shared'))
from identity import readj,digest,face_ref
from cut import table,json_save
from optic import FACE_N


def read(pid, revision, scratch):
    root=DV/pid/revision
    ray=readj(root/'readback.json')
    assert ray['blend_sha256']==digest(root/'study.blend')
    assert ray['cameras_sha256']==digest(root/'cameras.json')
    raw=readj(root/'render-points.json')
    png=root/'renders/1-art_head.png'
    if not png.exists() and scratch is not None:
        png=scratch/revision/pid/'renders/1-art_head.png'
    assert raw['render_sha256']==digest(png)
    with Image.open(png) as image:
        assert image.mode=='RGBA' and image.size==(raw['n'],raw['n'])
        return raw,np.asarray(image,dtype=np.int16),ray


def pixel_stats(a):
    return dict(samples=int(a.size), max=int(a.max()), mean=round(float(a.mean()),6),
                count_changed=int(np.count_nonzero(a)), count_over_1=int(np.count_nonzero(a>1)),
                count_over_8=int(np.count_nonzero(a>8)))


def repeat(pid,before,after,out,scratch):
    a,im,ra=read(pid,before,scratch)
    b,other,rb=read(pid,after,scratch)
    assert ra['cameras_sha256']==rb['cameras_sha256'] and a['n']==b['n']==1000
    old,new=a['pixels'],b['pixels']
    assert set(old)==set(new)
    ref=face_ref(pid)
    delta=abs(im-other)
    d=np.max(delta[:,:,:3],axis=2)
    data=[]
    for key in old:
        x,y=old[key]
        u,v=new[key]
        da=a.get('read_uncertainty_px',{}).get(key,a['default_uncertainty_px'])
        db=b.get('read_uncertainty_px',{}).get(key,b['default_uncertainty_px'])
        # Union of ±12 pixel windows and the strip between readings.
        x0,x1=max(0,min(x,u)-12),min(a['n'],max(x,u)+13)
        y0,y1=max(0,min(y,v)-12),min(a['n'],max(y,v)+13)
        patch=d[y0:y1,x0:x1]
        data.append(dict(person=pid,before=before,after=after,feature=key,
                         visibility=ref[key]['visibility'],x=x,y=y,u=u,v=v,
                         dx_native=u-x,dy_native=v-y,
                         dx_art_px=round((u-x)*FACE_N/a['n'],3),dy_art_px=round((v-y)*FACE_N/a['n'],3),
                         sum_reading_width_native_px=da+db,
                         repeated_within_combined_width=max(abs(u-x),abs(v-y))<=da+db,
                         x_start=x0,x_excl=x1,y_start=y0,y_excl=y1,**pixel_stats(patch)))
    name=out/(pid+'-'+before+'-'+after)
    table(name.with_suffix('.csv'),data)
    report=dict(person=pid,before=before,after=after,mode='Native PNG, maximum absolute RGB difference per pixel, 8 bit',
                units='All windows include both readings and 12 px on each side. No threshold defines identity.',
                cameras_sha256=ra['cameras_sha256'],original_png_sha256=a['render_sha256'],
                new_png_sha256=b['render_sha256'],position_ratio=FACE_N/a['n'],
                changed_alpha_samples=int(np.count_nonzero(delta[:,:,3])),all_pixels=pixel_stats(d),
                strips={str(k)+'_to_'+str(j-1):pixel_stats(d[k:j])
                        for k,j in ((0,400),(400,450),(450,500),(500,550),(550,625),(625,1000))},
                reading_disagreements=[r['feature'] for r in data if not r['repeated_within_combined_width']],
                caveat='The same reader can choose different parts of a smooth feature. A pixel change may also reflect noise, indirect light or shadow. No point was substituted.',
                points_sha256=digest(name.with_suffix('.csv')))
    json_save(name.with_suffix('.json'),report)
    print(pid,report['reading_disagreements'],report['strips']['550_to_624'])


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('out',type=Path)
    ap.add_argument('before')
    ap.add_argument('after')
    ap.add_argument('persons',nargs='+')
    ap.add_argument('--work',type=Path)
    a=ap.parse_args()
    a.out.mkdir(exist_ok=True,parents=True)
    for p in a.persons:
        repeat(p,a.before,a.after,a.out,a.work)
