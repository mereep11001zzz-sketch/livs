"""Offline comparison of registered DV01 face crops and first readings, with immutable PNGs."""
import argparse
import json
import sys
from pathlib import Path
from PIL import Image
from reader import DV, PUB, sha, load, rows, enc

sys.path.insert(0,str(DV/'shared'))
from optic import FACE_N, reg, SOURCE
from identity import digest

SRC=DV.parents[1]/'human-liv-baseline-r03'
EDITIONS=[f'r{i:02d}' for i in range(1,10)]


def png(path,expected,side):
    assert sha(path)==expected
    with Image.open(path) as image:
        image.load()
        assert image.size==side and image.format=='PNG'
    return 'data:image/png;base64,'+enc(path.read_bytes())


def collect(pid):
    path=SRC/('approved-'+pid+'-face-crop.png')
    w,h=load(DV/'inputs.json')['checks']['people'][pid]['wh']
    art=png(path,digest(path),(w,h))
    x0,y0=(185,1000) if pid=='M01' else (515,1030)
    detail=Image.open(SOURCE).crop((x0,y0,x0+w,y0+h))
    assert detail.convert('RGB').tobytes()==Image.open(path).convert('RGB').tobytes()
    camera=None
    centre=reg(pid)[0].tolist()
    obs=None
    records={}
    truth=[q for q in rows(DV/'views'/EDITIONS[-1]/'face-reading-widths.csv')
           if q['group']=='all' and q['person']==pid]
    for rev in EDITIONS:
        root=DV/pid/rev
        meta=load(root/'readback.json')
        assert meta['person']==pid and meta['revision']==rev
        assert sha(root/'cameras.json')==meta['cameras_sha256']
        cam=load(root/'cameras.json')['art_head']
        if camera is None:camera=cam
        assert camera==cam
        measured=load(root/'render-points.json')
        p=root/'renders/1-art_head.png'
        n=measured['n']
        assert n==1000
        src=png(p,measured['render_sha256'],(n,n))
        capture=next(q for q in rows(root/'renders.csv') if q['file']==p.name)
        assert capture['study_sha256']==meta['blend_sha256']
        assert capture['png_sha256']==measured['render_sha256']
        assert capture['samples']==('16' if rev=='r01' else '48')
        raw=rows(root/'comparison/face.csv')
        xy=[];anchors=[];seen=set()
        for row in raw:
            k=row['feature']
            assert k not in seen
            seen.add(k)
            cls='reference' if row['status']=='registration' else row['visibility']
            if row['status'] in ('occluded','unobserved'):
                anchors.append(dict(k=k,cls=cls,group=row['group']))
                xy.append(None)
                continue
            a,c,wid=[float(row[key]) for key in ['source_x','source_y','source_read_px']]
            anchors.append(dict(k=k,cls=cls,group=row['group'],xy=[a,c],radius=wid))
            vals=[float(row[key]) for key in ['render_u','render_v','render_read_px','du','dv']]
            u,v,r,du,dv=vals
            assert abs(u-a-du)<1e-6 and abs(v-c-dv)<1e-6
            assert all(abs(q-px-FACE_N/n*(s-(n-1)*.5))<.0001 for q,px,s in zip(
                [u,v],centre,measured['pixels'][k],strict=True))
            if cls!='reference':
                assert (max(abs(du),abs(dv))<=wid+r+1e-7)==(row['within_read_interval']=='True')
            xy.append(dict(xy=[u,v],radius=r,d=[du,dv],native=measured['pixels'][k]))
        if obs is None:obs=anchors
        assert obs==anchors and len(obs)==41
        subset=[(q,g) for q,g in zip(obs,xy) if q['cls'] in ('visible','estimate_visible')]
        for f in [0,.5,1]:
            chk=next(z for z in truth if z['revision']==rev and float(z['render_uncertainty_fraction'])==f)
            valid=sum(max(map(abs,g['d']))<=q['radius']+f*g['radius']+1e-7 for q,g in subset)
            assert valid==int(chk['within']) and len(subset)==int(chk['count'])
        records[rev]=dict(image=src,points=xy,samples=int(capture['samples']),study=meta['blend_sha256'],sha=measured['render_sha256'],
                          table=sha(root/'comparison/face.csv'))
    return dict(w=w,h=h,face=FACE_N,centre=centre,art=art,sha=digest(path),ref=obs,records=records)


def make(out):
    data={p:collect(p) for p in ['M01','F01']}
    file=(PUB/'portraits.html').read_text()
    js=(PUB/'portraits.js').read_text()
    css=(PUB/'portraits.css').read_text()
    assert '</script' not in js.lower()
    html=file.replace('/*CSS*/',css).replace('/*JS*/',js).replace(
        '/*DATA*/',json.dumps(data,separators=(',',':'),ensure_ascii=False).replace('</','<\\/'))
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(html,encoding='utf-8')
    print(out.name,out.stat().st_size,sha(out))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('output',type=Path)
    make(p.parse_args().output)
