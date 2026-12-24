"""Repeatable check of one *visible* ear-lobe edge. Never register on a hidden outer ear."""
from pathlib import Path
import sys
import argparse
import csv
import numpy as np
from PIL import Image,ImageDraw

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'shared'))
from checkpoint import DV,DESIGN,INK,QUIET,PAPER,BASE,LIGHT,ACCENT,HOT,place,text
from optic import reg, FACE_N, face_ref
from cut import table,json_save
from identity import digest,readj

PID='F01'
ROI=(216,163,279,232)
YROWS=[210,211,212,213,214,215,216,216.4,217,218,219,220]


def edge(profile,y,th,xrange):
    f=int(np.floor(y))
    row=(1-y+f)*profile[f]+(y-f)*profile[f+1]
    a,b=xrange
    crossings=np.flatnonzero((row[a:b]>=th)&(row[a+1:b+1]<th))
    if not len(crossings):return None
    k=a+int(crossings[-1])
    return k+(row[k]-th)/(row[k]-row[k+1])


def sample(im,original):
    n=im.width
    if original:
        transform=lambda u,v:(u,v)
        raw=np.asarray(im.convert('RGB'),dtype=float)[:,:,0]
        thresholds=[90,110,130]
        box=(251,273)
    else:
        scale=n/FACE_N
        ox,oy=reg(PID)[0]
        transform=lambda u,v:((u-ox)*scale+(n-1)/2,(v-oy)*scale+(n-1)/2)
        raw=np.asarray(im.convert('RGBA'),dtype=float)[:,:,3]/255.
        thresholds=[.25,.5,.75]
        box=(224,278)
    answers={}
    a,b=int(transform(box[0],0)[0]),int(transform(box[1],0)[0])
    for y in YROWS:
        yy=transform(0,y)[1]
        values=[edge(raw,yy,t,(a,b)) for t in thresholds]
        if not original:values=[(x-(n-1)*.5)/scale+ox if x is not None else None for x in values]
        answers[y]=values
    crop=tuple(round(x) for x in (*transform(*ROI[:2]),*transform(*ROI[2:])))
    return answers,im.crop(crop)


def run(dest,versions):
    dest.mkdir(parents=True,exist_ok=True)
    landmark=face_ref(PID)['ear_lobe_screen_right']
    assert landmark['visibility']=='visible' and landmark['x_px']=='257' and landmark['y_px']=='218'
    result=[];pictures={};log={}
    for rev in ['art']+versions:
        folder=DV/PID/rev
        path=DESIGN/'human-liv-baseline-r03/approved-F01-face-crop.png' if rev=='art' else folder/'renders/1-art_head.png'
        if rev!='art':
            assert digest(path)==readj(folder/'render-points.json')['render_sha256']
            assert readj(folder/'cameras.json')['art_head']==readj(DV/PID/'r01/cameras.json')['art_head']
        im=Image.open(path)
        rows,pictures[rev]=sample(im,rev=='art')
        log[rev]=dict(sha256=digest(path),x_thresholds_at_v218=rows[218])
        if rev=='art':reference=rows
        for y,values in rows.items():
            x=values[1]
            d=x-reference[y][1] if x is not None and reference[y][1] is not None else None
            result.append(dict(person=PID,revision=rev,v_px=y,field='R' if rev=='art' else 'alpha',
                       x_loose=values[0],x_standard=x,x_strict=values[2],dx_to_reference_edge_px=d))
    table(dest/'lobe-scan.csv',result)
    json_save(dest/'lobe-readback.json',dict(images=log,mark=[257,218],visible='ear_lobe_screen_right',
            original='Rightmost R crossing within x=251..273. Thresholds 90 / 110 / 130 from observed local red-channel contrast.',
            render='Rightmost coverage edge in x=224..278. Alpha 0.25 / 0.50 / 0.75, linearly interpolated in native pixel coordinates.',
            warning='Same-height silhouettes only. At lower rows the visible model contour includes jaw. This does not locate a point on the hidden helix.'))
    width=462*len(pictures)+108
    can=Image.new('RGB',(width,1060),PAPER);d=ImageDraw.Draw(can)
    d.rectangle((0,0,width,10),fill=ACCENT)
    text(d,58,43,'DV01    /    F01    /    EAR LOBE',25,True,ACCENT,lat=True)
    text(d,58,87,'同じ高さで読む耳たぶの下縁',43,True)
    text(d,width-58,100,'画面右・本人左　　原画座標 px',23,False,QUIET,'rt')
    d.line((58,157,width-58,157),fill=LIGHT,width=2)
    for j,(rev,img) in enumerate(pictures.items()):
        x=60+j*462
        text(d,x,186,'採用原画' if rev=='art' else '第'+str(int(rev[1:]))+'稿',29,True)
        place(can,img,x,239,420,460)
        for y in [214,218]:
            pos=239+(y-ROI[1]+.5)*460/(ROI[3]-ROI[1])
            q=next(r for r in result if r['revision']==rev and r['v_px']==y)
            u=q['x_standard']
            col=ACCENT if y==214 else HOT
            d.line((x+1,pos,x+419,pos),fill=col,width=2)
            if u is not None:
                cx=x+(u-ROI[0]+.5)*420/(ROI[2]-ROI[0])
                d.ellipse((cx-8,pos-8,cx+8,pos+8),fill=col,outline='white',width=2)
            text(d,x,736+46*(y==218),f'v {y}　外縁 u '+(f'{u:.1f}' if u is not None else '—'),26,True,col)
    d.line((58,860,width-58,860),fill=LIGHT,width=2)
    text(d,58,892,'原画は肌と髪の赤成分の差、実画は背景と輪郭の被覆率で外縁を読んだ。目印の座標は固定。',25,True)
    text(d,58,943,'下端では顎の輪郭に切り替わる。原画に見えない耳輪の最大外端は比較対象にしていない。',25,False,QUIET)
    text(d,58,994,'点の位置は画素中心を補間した目安。閾値を変えた結果は lobe-scan.csv に併記。',22,False,QUIET)
    can.save(dest/'F01-lobe.jpg',quality=95,subsampling=0)
    print(log)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('dest',type=Path)
    ap.add_argument('versions',nargs='+')
    a=ap.parse_args()
    run(a.dest,a.versions)
