"""Compose version plates exclusively from verified Blender outputs, the original and exact cuts."""
from pathlib import Path
import argparse, csv, hashlib, json, shutil
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from optic import DV,DESIGN,reg,FACE_N
from identity import digest,readj
from cut import json_save, bounds, table

INK='#202827';QUIET='#525e5c';PAPER='#fbfaf6';BASE='#e9ebe7';ACCENT='#116b62';HOT='#aa482e';LIGHT='#cbd3cd'
@lru_cache(None)
def font(n,b=False,lat=False):
    if lat:return ImageFont.truetype('DejaVuSans'+('-Bold' if b else '')+'.ttf',n)
    return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',n,index=0)
def text(d,x,y,s,n=22,b=False,color=INK,anchor='lt',lat=False):
    d.text((x,y),str(s),font=font(n,b,lat),fill=color,anchor=anchor)
def place(can,im,x,y,w,h,bg=BASE):
    dest=Image.new('RGB',(w,h),bg)
    if not isinstance(im,Image.Image):im=Image.open(im)
    img=im.convert('RGBA')
    v=min(w/img.width,h/img.height)
    img=img.resize((round(img.width*v),round(img.height*v)),Image.Resampling.LANCZOS)
    dest.paste(img,((w-img.width)//2,(h-img.height)//2),img)
    can.paste(dest,(x,y))
def cropbody(path,width=.44):
    im=Image.open(path)
    dx=round(im.width*(1-width)*.5)
    return im.crop((dx,0,im.width-dx,im.height))
def face_crop(path,pid):
    im=Image.open(path)
    cx,cy=reg(pid)[0]
    w,h=readj(DV/'inputs.json')['checks']['people'][pid]['wh']
    f=im.width/FACE_N
    ax=(im.width/2)-(cx+.5)*f
    ay=(im.height/2)-(cy+.5)*f
    return im.crop(tuple(map(round,[ax,ay,ax+w*f,ay+h*f])))
def profiles(dst,frame=1):
    loc=dst/'measure'/('sections-'+str(frame))
    with np.load(loc.with_suffix('.npz')) as d:
        idx=readj(loc.with_suffix('.json'))['planes']
        return {p['id']:(p,[d[p['id']+'__'+str(i)].astype(float) for i in range(p['loops'])]) for p in idx}
def photo_index(dst,src,copy=False):
    reports=[]
    sha=readj(dst/'readback.json')['blend_sha256']
    assert sha==digest(dst/'study.blend')
    dest=dst/'renders'
    if copy:dest.mkdir(exist_ok=True)
    for fn in sorted(src.glob('*.png')):
        r=readj(fn.with_suffix('.json'))
        assert r['study_sha256']==sha and r['png_sha256']==digest(fn)
        im=Image.open(fn)
        im.load()
        assert im.mode=='RGBA' and im.getbbox() and im.width==im.height==r['n']
        reports.append({'file':fn.name,**r})
        if copy and fn.resolve()!=(dest/fn.name).resolve():shutil.copyfile(fn,dest/fn.name)
    assert len(reports)>=28
    table(dst/'renders.csv',reports)
    return reports
def plate(dst,src):
    audit=readj(dst/'audit.json')
    data=readj(dst/'readback.json')
    pid=data['person'];rev=data['revision']
    dims=readj(dst/'measure/dimensions.json')
    m=readj(dst/'comparison/face-summary.json')['groups']['all']
    shade=readj(dst/'comparison/silhouette.json')['bands']['reference_outfit']
    stat=readj(dst/'calibration/summary.json')
    cuts=profiles(dst)
    h=round(dims['frames']['1']['bands']['full']['z_mm'])
    W=2400;H=1620
    can=Image.new('RGB',(W,H),PAPER);d=ImageDraw.Draw(can)
    d.rectangle((0,0,W,13),fill=ACCENT)
    text(d,66,51,'LIVS     /     G1      +      DV01     /     '+rev.upper(),25,True,ACCENT,lat=True)
    text(d,66,97,('成人男性' if pid=='M01' else '成人女性')+'  '+pid+'　原画と同一原本の照合',52,True)
    text(d,2334,56,'Blender 4.3.2   /   Cycles CPU   /   '+str(h)+' mm',25,False,QUIET,'rt',True)
    text(d,2334,113,'技術検査で要修正' if audit['issues']['failures'] else '技術検査と造形の判定は別',30,True,HOT,'rt')
    d.line((67,180,2333,180),fill=LIGHT,width=2)
    labels=['採用原画の切り出し','原画角の試作','本人右から35°','本人右の真横','背面']
    items=[DESIGN/('human-liv-baseline-r03/approved-'+pid+'-face-crop.png'),
           face_crop(src/'1-art_head.png',pid),src/'1-head_q35.png',src/'1-head_right.png',src/'1-head_back.png']
    for i,(lab,im) in enumerate(zip(labels,items)):
        x=68+456*i
        place(can,im,x,205,440,471)
        text(d,x+220,697,lab,25,True,INK,'mt')
    # Retain a common projection scale; no individual resize to silhouette.
    for i,(lab,k) in enumerate([('正面','front'),('本人左','left'),('本人右','right'),('背面','back')]):
        x=68+268*i
        place(can,cropbody(src/f'1-body_{k}.png',.405),x,766,263,653)
        text(d,x+132,1441,lab,23,False,QUIET,'mt')
    place(can,cropbody(src/'2-body_front.png',.723),1141,766,470,653)
    text(d,1376,1441,'同じ体表のAポーズ',23,False,QUIET,'mt')
    text(d,1668,775,'実測断面',30,True)
    text(d,2330,781,'幅 × 前後径　／　周径  mm',22,False,QUIET,'rt')
    for i,k in enumerate(['H06','T08','TH2_R']):
        y=845+i*188
        d.line((1668,y-15,2332,y-15),fill=LIGHT,width=2)
        pl,sects=cuts[k]
        p=sects[pl['selected']]
        dx,dy,g,ar=bounds(p)
        scale=min(277/dx,151/dy)
        mid=(p.min(0)+p.max(0))*.5
        xy=(p-mid)*[-scale,-scale]+[1812,y+78]
        d.polygon([tuple(r) for r in xy],fill='#d2e4dc',outline=ACCENT,width=3)
        text(d,1999,y+20,k+'  '+pl['title'],23,True,ACCENT)
        text(d,1999,y+71,f'{dx:.1f} × {dy:.1f}',30,True,INK,lat=True)
        text(d,1999,y+119,f'周径 {g:.1f} mm',22,False,QUIET)
    text(d,1668,1420,'上が前。部位ごとに表示倍率が異なる。',21,False,QUIET)
    d.line((67,1494,2333,1494),fill=LIGHT,width=2)
    text(d,68,1520,f"顔の観測差中央値 {m['median_px']:.1f} px　　立位の輪郭重なり {100*shade['iou']:.1f}%　　目印 {stat['markers']} 点の最大投影差 {stat['max_error_px']:.2f} px",25,True,INK)
    text(d,68,1568,'顔は瞳を除いた原画上の点、全身は肩から足までの着衣差を含む。見えない面と奥行は補完案。',21,False,QUIET)
    text(d,2333,1568,'SHA-256   '+data['blend_sha256'][:16],20,False,QUIET,'rt',True)
    can.save(dst/'review.jpg',quality=94,subsampling=0,optimize=True)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('study',type=Path);ap.add_argument('renders',type=Path)
    ap.add_argument('--archive',action='store_true')
    args=ap.parse_args()
    print(len(photo_index(args.study,args.renders,args.archive)),'verified renders')
    plate(args.study,args.renders)
