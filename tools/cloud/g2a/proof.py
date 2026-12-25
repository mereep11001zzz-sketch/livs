"""Make diagnostic plates from recorded Cycles pixels and actual section triangles."""
import argparse
import functools
from pathlib import Path
import secrets
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from common import require, save, load, file_sha, publish, digest, ROOT, DOCS
from study import readback

FONT='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
BG='#102435'
PANEL='#1c3445'
WHITE='#f5f7fa'
MUTED='#a8c2cf'
GREEN='#71dfc5'
INK='#162f46'
LAYERS=['#EDBC56','#428C91','#D06C5E','#89A6D2']
OFFSET=.00000013  # metres; avoid vertices exactly on the cutting plane


@functools.lru_cache(None)
def font(n):
    return ImageFont.truetype(FONT,n,index=0)


def label(im,x,y,text,n=23,color=WHITE,anchor='lm'):
    ImageDraw.Draw(im).text((x,y),text,fill=color,font=font(n),anchor=anchor)


def plate(w,h,code,title):
    im=Image.new('RGB',(w,h),BG)
    label(im,24,34,code,26,GREEN)
    label(im,w-24,34,title,21,WHITE,'rm')
    return im


def write(path,im):
    if path.suffix=='.jpg':
        publish(path,lambda f:im.save(f,format='JPEG',quality=94,subsampling=0,optimize=True))
    else:
        publish(path,lambda f:im.save(f,format='PNG',optimize=True))


def tile(im,path,x,y,w,h,title):
    with Image.open(path) as raw:
        require(raw.mode=='RGBA','expected unflattened source')
        scale=min(w/raw.width,h/raw.height)
        pix=raw.resize((round(raw.width*scale),round(raw.height*scale)), Image.Resampling.LANCZOS)
    box=Image.new('RGB',(w,h),PANEL)
    box.paste(pix,((w-pix.width)//2,(h-pix.height)//2),pix)
    im.paste(box,(x,y))
    label(im,x+2,y+h+20,title,20)


def main_views(folder,code):
    im=plate(1274,1454,'G2a   /   '+code+'     01','正投影    ・    体幹と脚の連結試験    /    頭頸・腕・手は代理')
    rows=[('front','正面  +Y'),('right','右  +X'),('back','背面  −Y'),('left','左  −X'),
          ('oblique','右前上'),('reserve','左後上')]
    for i,(key,name) in enumerate(rows):
        tile(im,folder/(key+'.png'),20+i%4*310,66+i//4*690,302,643,name)
    for i,(key,name) in enumerate([('top','上  +Z'),('sole','下  −Z')]):
        tile(im,folder/(key+'.png'),640,756+i*328,612,285,name)
    label(im,1250,1418,'前後左右と斜めは等倍率    /    上下は拡大',17,MUTED,'rm')
    return im


def close_views(folder,code):
    im=plate(1398,958,'G2a   /   '+code+'     02','同条件の拡大    ・    無彩色    /    斜め下と背面は別照明')
    for i,(key,name) in enumerate([('fork','分岐・正面'),('fork_alt','下方斜め・別光'),
                                   ('back_alt','背面斜め・別光'),('knee','膝'),
                                   ('ankle','足首と支持板'),('shoulder','上腕代理と胸郭')]):
        tile(im,folder/(key+'.png'),19+i%3*456,67+i//3*438,448,384,name)
    return im


def cuts(v,f,axis,value):
    """Triangular plane contours; connect by the source edge IDs, never by proximity."""
    t=v[:,axis]-value
    if t.min()>0 or t.max()<0:
        return
    require(not np.any(t==0),'ambiguous section vertex')
    s=t[f]>0
    rows=f[s.any(axis=1)&~s.all(axis=1)]
    links={}
    for a,b,c in rows.tolist():
        edges=[(min(i,j),max(i,j)) for i,j in ((a,b),(b,c),(c,a))
               if (t[i]>0)!=(t[j]>0)]
        p,q=edges
        links.setdefault(p,[]).append(q)
        links.setdefault(q,[]).append(p)
    require(all(len(row)==2 for row in links.values()),'open section')
    while links:
        start=key=next(iter(links))
        path=[]
        while True:
            prev=path[-1] if path else None
            path.append(key)
            a,b=links.pop(key)
            key=b if prev==a else a
            if key==start:
                break
        i,j=np.asarray(path).T
        yield v[i]+(v[j]-v[i])*(t[i]/(t[i]-t[j]))[:,None]


def cut_view(a,size,axes,level,center,zoom,parts):
    # centre/level and nominal scale use mm and pixels/mm
    factor=3
    im=Image.new('RGB',tuple(x*factor for x in size),'#e8eff3')
    draw=ImageDraw.Draw(im)
    axis=3-sum(axes)
    origin=np.array(size)/2
    def point(points):
        return ((origin+(points-center)*[zoom,-zoom])*factor).round().astype(int)
    for key in parts:
        for i in (3,2,1,0):
            prefix=f'{key}_{i}_'
            v=a[prefix+'v']
            if not v[:,axis].min()<level/1000+OFFSET<v[:,axis].max():
                continue
            f=np.vstack([a[prefix+'f'],a[prefix+'cap']])
            for row in cuts(v,f,axis,level/1000+OFFSET):
                xy=list(map(tuple,point(row[:,axes]*1000)))
                draw.polygon(xy,LAYERS[i],INK,width=2)
    # True scale in this panel
    x,y=6*factor,(size[1]-7)*factor
    draw.line((x,y,x+round(50*zoom*factor),y),fill=INK,width=3*factor)
    return im.resize(size,Image.Resampling.LANCZOS)


def section_views(a,code):
    im=plate(1630,1320,'G2a   /   '+code+'     03','実メッシュ断面    /    mm    ・    各図の線は 50 mm')
    central=[k for k in a['parts'] if k.split('.')[0] in ('thorax','waist','pelvis','thigh','shank','foot')]
    for i,(name,col) in enumerate(zip(['骨','その他','筋','脂肪'],LAYERS)):
        x=24+i*146
        ImageDraw.Draw(im).rectangle((x,78,x+24,100),fill=col)
        label(im,x+34,89,name,19)
    label(im,1610,89,'縦断と横断    /    横断は +X 右・+Y 上、代理を除く',19,MUTED,'rm')
    for x,axes,level,c,w,title in [(20,[0,2],0,(0,740),338,'前額断  Y = 0'),
                                    (368,[1,2],100,(32,740),234,'矢状断  X = 100')]:
        im.paste(cut_view(a,(w,1100),axes,level,c,.666,central),(x,128))
        label(im,x,1256,title,19)
    # Longitudinal inset at the actual split.
    im.paste(cut_view(a,(324,235),[0,2],0,(0,999),.702,central),(616,128))
    label(im,616,384,'分岐拡大   Y = 0',19)
    for i,(z,name) in enumerate([(1170,'腹腰'),(1015,'骨盤'),(979,'分岐'),(960,'分岐'),
                                  (951,'股直上'),(949,'股直下'),(735,'大腿'),(520,'膝'),
                                  (305,'下腿'),(90,'足首'),(9,'支持板')],start=1):
        x=616+(i%3)*334
        y=128+(i//3)*286
        tile=cut_view(a,(324,235),[0,1],z,(0,60 if z==9 else 0),
                      .74 if z==9 else .675,central)
        im.paste(tile,(x,y))
        label(im,x,y+256,f'{name}   Z = {z}',19)
    label(im,20,1292,'表示断面は頂点一致を避け法線軸に +0.00013 mm 平行移動。部位の閉面を切り、外側から順に描画。',16,MUTED)
    return im


def controls(folders,key):
    im=plate(944,1834,'G2a   /   CTL','独立対照    ・    各段で左右を比較')
    for i,group in enumerate(key['controls']):
        for j,(method,image) in enumerate(group):
            path=(DOCS/'stage1/initial'/(method+'-shoulder.png') if image=='initial'
                  else folders[method]/'renders'/(image+'.png'))
            tile(im,path,18+j*459,66+i*440,448,384,f'{i+1}  /  {"AB"[j]}')
    return im


def run(folders,dest,keyfile,replay=False):
    if replay:
        key=load(keyfile)
    else:
        rng=secrets.SystemRandom()
        order=list(folders)
        rng.shuffle(order)
        key={'names':dict(zip(('K','V'),order)),'controls':[]}
        for options in [('fork','notch'),('shoulder','initial')]:
            order=list(folders)
            rng.shuffle(order)
            for method in order:
                group=[[method,image] for image in options]
                rng.shuffle(group)
                key['controls'].append(group)
    dest.mkdir(parents=True,exist_ok=False)
    shapes={}
    for code,method in key['names'].items():
        folder=folders[method]
        _,g,_,a=readback(folder)
        shapes[code]=g['geometry_sha']
        shots=load(folder/'images.json')
        require(shots['shape']==shapes[code],'source identity')
        raw=folder/'renders'
        for name,h in shots['images'].items():
            require(file_sha(raw/name)==h,'unverified source pixels')
        write(dest/(code+'-views.jpg'),main_views(raw,code))
        write(dest/(code+'-local.jpg'),close_views(raw,code))
        write(dest/(code+'-cuts.png'),section_views(a,code))
    write(dest/'controls.jpg',controls(folders,key))
    result=dict(shapes=shapes,plates={p.name:file_sha(p) for p in sorted(dest.iterdir())})
    if not replay:
        save(keyfile,dict(**key,**result))
    else:
        print('same normalized geometry',result['shapes']==key['shapes'],
              'same display files',result['plates']==key['plates'])


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ('direct','field','output','keyfile'):
        cli.add_argument(name,type=Path)
    cli.add_argument('--replay',action='store_true')
    args=cli.parse_args()
    run({'direct':args.direct,'field':args.field},args.output,args.keyfile,args.replay)
