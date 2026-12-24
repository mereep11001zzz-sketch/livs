"""Check that the maps, Cycles photographs, single-material and light changes refer
to the same projective support. Never compare gray levels across exposures here."""
import argparse
import csv
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import maximum_filter

DV=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(DV/'shared'))
from cut import table,json_save
from identity import readj,digest


def mask(file,sha,side,n=640):
    assert digest(file)==sha,file
    with Image.open(file) as im:
        assert im.mode=='RGBA' and im.size==(side,side),file
        band=im.getchannel('A')
        return np.asarray(band.resize((n,n),Image.Resampling.BOX))>=128


def pair(a,b):
    size=np.count_nonzero(a|b)
    assert size>0
    def far(x,y,r):
        return int((x&~maximum_filter(y,size=r*2+1,mode='constant',cval=False)).sum())
    return dict(grid=a.shape[0],area_a_px=int(a.sum()),area_b_px=int(b.sum()),different_px=int((a!=b).sum()),
                iou=round(float((a&b).sum()/size),9),outside_one_px=far(a,b,1)+far(b,a,1),
                outside_two_px=far(a,b,2)+far(b,a,2),
                boundary_testable=bool((~a).any() or (~b).any()))


def exposure(root,mode,base):
    source=root/'relief'/mode
    rec=readj(source/'uniform.json')
    assert rec['person']==base['person'] and rec['revision']==base['revision']
    assert rec['study_sha256']==base['blend_sha256'] and rec['cameras_sha256']==base['cameras_sha256']
    assert rec['samples']==24 and rec['lighting']==('As saved in study' if mode=='saved' else 'Mirror X')
    assert rec['material']==('Study materials incl. underwear' if mode=='clothed' else
                             'All slots use linear RGB 0.44, roughness 0.72, IOR 1.40')
    return rec


def verify(root,with_lighting):
    meta=readj(root/'readback.json')
    assert digest(root/'study.blend')==meta['blend_sha256']
    assert digest(root/'cameras.json')==meta['cameras_sha256']
    field=root/'relief'/'field'
    rec=readj(field/'fields.json')
    assert rec['study_sha256']==meta['blend_sha256'] and rec['cameras_sha256']==meta['cameras_sha256']
    assert digest(DV/'shared'/'normal_field.cpp')==rec['kernel_sha256']
    with (root/'renders.csv').open() as f:
        raw={Path(r['file']).stem:r for r in csv.DictReader(f)}
    data={}
    def add(key,src,file,sha,n):
        data.setdefault(key,{})[src]=mask(file,sha,n)
    for key,imgs in rec['images'].items():
        for tag in ('normal','bend'):
            fn=f'{key}-{tag}.png'
            add(key,tag,field/fn,imgs[fn],640)
        assert np.array_equal(*data[key].values()),key
    if with_lighting:
        light={}
        for mode,count in [('saved',6),('mirror',6),('clothed',4)]:
            g=exposure(root,mode,meta)
            assert len(g['views'])==count
            light[mode]=g
            for info in g['views'].values():
                key=f"{info['frame']}-{info['camera']}"
                assert info['n']==704
                add(key,mode,root/'relief'/mode/info['filename'],info['sha256'],info['n'])
        assert set(light['mirror']['views'])==set(light['saved']['views'])
        assert light['mirror']['lights']==light['clothed']['lights']
        assert len(light['saved']['lights'])==4 and len({m['exposure'] for m in light.values()})==1
        for key,v in light['saved']['lights'].items():
            expected={**v,'position_m':[-v['position_m'][0],*v['position_m'][1:]]}
            assert light['mirror']['lights'][key]==expected,key
    result=[]
    for key,bands in data.items():
        if key in raw:
            r=raw[key]
            assert r['study_sha256']==meta['blend_sha256'] and r['camera_sha256']==meta['cameras_sha256']
            assert int(r['samples'])==48
            add(key,'cycles',root/'renders'/r['file'],r['png_sha256'],int(r['n']))
        a=next(k for k in ('cycles','normal','saved','clothed') if k in bands)
        others=[k for k in bands if k!=a and k!='bend']
        for b in others or ['unpaired']:
            record=dict(person=meta['person'],revision=meta['revision'],view=key,a=a,b=b)
            v=pair(bands[a],bands[b]) if others else {k:'' for k in pair(bands[a],bands[a])}
            result.append(dict(**record,**v))
    return result


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('dest',type=Path)
    ap.add_argument('revisions',nargs='+')
    ap.add_argument('--with-lighting',action='store_true')
    a=ap.parse_args()
    out=[]
    for rev in a.revisions:
        for pid in ('M01','F01'):
            out.extend(verify(DV/pid/rev,a.with_lighting))
    a.dest.mkdir(parents=True,exist_ok=True)
    table(a.dest/'register.csv',out)
    checked=[r for r in out if r['boundary_testable'] is True]
    skipped=[r for r in out if r['b']=='unpaired']
    stats=dict(revisions=a.revisions,lighting=a.with_lighting,
        test='Alpha at least 128 after BOX downsampling to 640 square. Joint field masks first checked for equality.',
        grid='Different pixels beyond a square radius of 1 or 2 pixels from the other mask, both directions.',
        limit='No registration claim for fully covered frames, no silhouette claim for unpaired shots. This test does not measure identity.',
        rows=len(out),with_boundary=len(checked),fully_covered=len(out)-len(checked)-len(skipped),
        unpaired=len(skipped),min_iou=min(r['iou'] for r in checked),
        outside_one_px=sum(r['outside_one_px'] for r in checked),
        outside_two_px=sum(r['outside_two_px'] for r in checked))
    json_save(a.dest/'register.json',stats)
    print(stats)


if __name__=='__main__':
    main()
