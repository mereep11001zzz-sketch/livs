"""Compute, retain and hatch genuine section loops where a close-up camera starts inside a body.

Only the presentation copy is annotated. The unmodified beauty passes and mesh are the authority.
"""
from pathlib import Path
import argparse, json
import numpy as np
from PIL import Image, ImageDraw
from optic import project, vec
from cut import plane, json_save, bounds
from measure import loadmesh
from identity import digest, readj
def to_pixel(c,pl,q,off):
    xyz=pl.loc+pl.axis[2]*off+q@pl.axis[:2]
    xy,z=project(c,xyz,z=True)
    assert max(abs(z-c['near_mm']))<.003
    return xy
def extract(study,cache):
    md=readj(study/'readback.json')
    assert digest(study/'study.blend')==md['blend_sha256']
    cs=readj(study/'cameras.json')
    files={p.stem for p in (study/'renders').glob('*.png')}
    out=study/'window'
    out.mkdir(exist_ok=True)
    data={};info={}
    for f in [1,2]:
        body=loadmesh(cache,md['frames'][str(f)]['Body'])
        for k,s in cs.items():
            stem=f'{f}-{k}'
            if stem not in files or s['near_mm']<3000 or f not in s['frames']:continue
            n=vec(s['uvw'][2])
            o=vec(s['center_mm'])+(s['d_mm']-s['near_mm'])*n
            pl=plane(stem,k,'crop',o,n,note='near clip plane')
            loops,off=body.lines(pl)
            records=[]
            for idx,q in enumerate(loops):
                xy=to_pixel(s,pl,q,off)
                if np.all(xy.min(0)<s['n']) and np.all(xy.max(0)>=0):
                    tag=stem+'__'+str(idx)
                    data[tag]=xy.astype('<f4')
                    records.append(dict(id=tag,count=len(q),area_mm2=round(bounds(q)[3],4)))
            info[stem]=dict(body_geometry_sha256=md['frames'][str(f)]['Body']['geometry_sha256'],
                 center_mm=o.tolist(),normal=n.tolist(),perturbation_mm=off,loops=records)
    np.savez_compressed(out/'clip.npz',**data)
    json_save(out/'clip.json',dict(study_sha256=md['blend_sha256'],camera_sha256=md['cameras_sha256'],
             npz_sha256=digest(out/'clip.npz'),space='native camera pixels (centre 0,0), Body only',clips=info))
    print(md['person'],len(info),'cameras with near cut;',len(data),'visible loops')

def hatch(study,im,stem,expanded_mm=None):
    f=study/'window'/'clip.json'
    if not f.exists():return im
    records=readj(f)['clips'].get(stem,{}).get('loops',[])
    if not records:return im
    # A 2x vector hatch on the section, never a change to the 3D mesh or near-plane silhouette.
    w,h=im.size;mask=Image.new('1',(2*w,2*h),0);d=ImageDraw.Draw(mask)
    with np.load(f.with_suffix('.npz')) as dta:
        for rec in sorted(records,key=lambda x:-abs(x['area_mm2'])):
            native=dta[rec['id']]
            if expanded_mm is not None:
                cfg=readj(study/'cameras.json')[stem.split('-',1)[1]]
                assert cfg['projection']=='ORTHO' and cfg['shift']==[0,0] and w==h
                native=(native+.5-cfg['n']/2)*(cfg['width_mm']/cfg['n'])*(w/expanded_mm)+w/2-.5
            q=2*native+.5
            d.polygon(list(map(tuple,q)),fill=int(rec['area_mm2']>0))
    mask=mask.convert('L').resize((w,h),Image.Resampling.LANCZOS)
    swatch=Image.new('RGBA',(w,h),'#c3d4d2')
    dr=ImageDraw.Draw(swatch)
    for x in range(-h,w,11):
        dr.line([x,h,x+h,0],fill='#759d9b',width=2)
    return Image.composite(swatch,im.convert('RGBA'),mask)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('study',type=Path);ap.add_argument('cache',type=Path)
    a=ap.parse_args()
    extract(a.study,a.cache)
