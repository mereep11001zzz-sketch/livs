"""Same-camera comparison of two saved independent DV01 revisions. No optical warping."""
from pathlib import Path
import argparse,sys
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw
from register import master
from facial import source,photo
from checkpoint import INK,QUIET,PAPER,LIGHT,HOT,ACCENT,BASE,text,place
from identity import digest,readj
from cut import table,json_save
from optic import DV,HEIGHT

COLD='#2969ac'
WARM='#c4522b'
COLUMNS=('正面','本人の右','背面','本人の左')
FACES=(('1-art_head','原画角'),('1-head_q35','本人右 35°'),('1-head_q-35','本人左 35°'))
CLOSE=(('1-eyes','両目と眉'),('1-eye_q','斜めからの瞼'),('1-nose_q','鼻翼と唇'),('1-jaw','下顎と首'))
SEAMS=(('1-shoulder_R','立位の右肩'),('2-shoulder_R','A の右肩'),('1-pelvis','骨盤と脚口'),('1-knee','膝とすね'))
RELIEF=(('art_head','原画角'),('eye_q','瞼の支持'),('nose_q','鼻翼と唇'),('ear_rear_R','右耳の裏'))
REGIONS={'face':FACES,'local':CLOSE,'joints':SEAMS,'saved':RELIEF,'mirror':RELIEF}
LABEL={'face':'原画角と左右の斜め','local':'眉・瞼・鼻口と下顎','joints':'肩と脇・骨盤・膝',
       'saved':'顔の面を読む　単一材・通常光','mirror':'顔の面を読む　単一材・反転光'}
ORDERS=('front','right','back','left')


@lru_cache(None)
def index(pid,rev):
    d=master(pid,rev)
    base=d['root']
    data=readj(base/'readback.json')
    assert data['cameras_sha256']==digest(base/'cameras.json')
    return d,data


def exposed(pid,rev,series,key):
    doc,meta=index(pid,rev)
    root=doc['root']
    receipt=dict(person=pid,revision=rev,study=doc['sha'],camera_sha256=meta['cameras_sha256'])
    lights={}
    if series in ('saved','mirror'):
        folder=root/'relief'/series
        data=readj(folder/'uniform.json')
        record=data['views'][key]
        path=folder/record['filename']
        assert data['study_sha256']==doc['sha'] and data['cameras_sha256']==receipt['camera_sha256']
        camera=key
        samples=data['samples']
        total=record['n']
        frame=record['frame']
        sha=record['sha256']
        lights={k:data[k] for k in ('material','lighting','lights','exposure')}
    else:
        path=root/'renders'/(key+'.png')
        record=doc['photos'][path.name]
        assert record['study_sha256']==doc['sha'] and record['camera_sha256']==receipt['camera_sha256']
        camera=record['view']
        frame=int(record['frame'])
        samples=int(record['samples'])
        total=int(record['n'])
        sha=record['png_sha256']
    assert digest(path)==sha
    assert frame in doc['cs'][camera]['frames']
    assert samples==(24 if lights else 48)
    with Image.open(path) as src:
        assert src.size==(total,total) and src.mode=='RGBA'
        im=src.copy()
    receipt.update(path=str(path.relative_to(DV)),sha=sha,view=camera,frame=frame,n=total,samples=samples)
    return im,receipt,lights


def compare(before,after):
    a,b=(np.asarray(i) for i in (before,after))
    assert a.shape==b.shape
    mask=(a[:,:,3]>=128)&(b[:,:,3]>=128)
    opaque=(a[:,:,3]==255)&(b[:,:,3]==255)
    def luma(p):
        return p[:,:,:3].astype(np.float32)@np.array([.2126,.7152,.0722],np.float32)
    delta=luma(b)-luma(a)
    pale=np.array([237,238,234])
    page=np.full((*a.shape[:2],3),[247,247,243],np.uint8)
    # Symmetric, fixed display domain. Near-zero sensor noise remains visible.
    frac=np.minimum(np.abs(delta[mask])/32.,1)[:,None]
    direction=np.where((delta[mask]>0)[:,None],np.array([198,79,34]),np.array([31,99,167]))
    page[mask]=np.rint(pale*(1.-frac)+direction*frac).astype(np.uint8)
    lost=(a[:,:,3]>=128)&(b[:,:,3]<128)
    gained=(a[:,:,3]<128)&(b[:,:,3]>=128)
    page[lost]=[95,58,130]
    page[gained]=[0,117,100]
    assert opaque.any()
    return Image.fromarray(page),dict(opaque_both=int(opaque.sum()),lost_mask_pixels=int(lost.sum()),
            gained_mask_pixels=int(gained.sum()),mean_abs_gray=float(np.mean(abs(delta[opaque]))),
            median_abs_gray=float(np.median(abs(delta[opaque]))),p95_abs_gray=float(np.percentile(abs(delta[opaque]),95.)),
            signed_mean_gray=float(delta[opaque].mean()))


def pair(pid,revs,series,key,rows):
    a,x,light1=exposed(pid,revs[0],series,key)
    b,y,light2=exposed(pid,revs[1],series,key)
    assert light1==light2
    for k in ('person','view','frame','n','samples','camera_sha256'):
        assert x[k]==y[k]
    result,data=compare(a,b)
    rows.append(dict(plate=series,person=pid,first=revs[0],last=revs[1],camera=x['view'],frame=x['frame'],
        resolution=x['n'],samples=x['samples'],camera_sha256=x['camera_sha256'],
        before=x['path'],after=y['path'],before_sha256=x['sha'],after_sha256=y['sha'],
        before_study_sha256=x['study'],after_study_sha256=y['study'],**data))
    return a,b,result


def paper(pid,revs,title,w,h):
    can=Image.new('RGB',(w,h),PAPER)
    draw=ImageDraw.Draw(can)
    draw.rectangle((0,0,w,10),fill=ACCENT)
    text(draw,52,39,'LIVS   /   DV01    +    '+pid,25,True,ACCENT,lat=True)
    text(draw,w-52,37,f'{HEIGHT[pid]} mm　／　Cycles CPU　／　seed 421',25,False,QUIET,'rt')
    text(draw,50,82,title,44,True)
    text(draw,w-52,91,'同じカメラ　　'+revs[0].upper()+'   →   '+revs[1].upper(),28,True,INK,'rt')
    draw.line((50,155,w-50,155),fill=LIGHT,width=2)
    return can,draw


def legend(draw,w,h):
    y=h-118
    draw.line((51,y,w-51,y),fill=LIGHT,width=2)
    text(draw,51,y+22,'新稿で',21,True)
    for x,col,label in [(150,WARM,'明るく'),(310,COLD,'暗く'),(445,ACCENT,'輪郭の外へ'),(657,'#5f3a82','輪郭の内へ')]:
        draw.rectangle((x,y+23,x+27,y+44),fill=col)
        text(draw,x+37,y+22,label,21,True,col)
    text(draw,w-53,y+22,'表示輝度差 ±32 階調で飽和　　輪郭は α 128',21,False,QUIET,'rt')
    text(draw,51,y+69,'差分は形と陰影の変化を探す図。撮影ノイズを含む。体表の移動量・原画との差・合否は別に測る。',22,True,INK)


def save(canvas,out):
    canvas.save(out,quality=94,subsampling=0)


def resize_box(img,extent):
    n=img.width
    m=int(round(n*extent))
    a=(n-m)//2
    return img.crop((a,a,a+m,a+m))


def portraits(pid,revs,out,rows,k):
    records=REGIONS[k]
    size=541 if len(records)==3 else 476
    w=252+3*(size+22)
    h=268+len(records)*(size+18)+112
    can,d=paper(pid,revs,LABEL[k],w,h)
    for j,label in enumerate([revs[0].upper(),revs[1].upper(),'表示輝度と外形の差']):
        text(d,211+j*(size+22),182,label,29,True,ACCENT if j==1 else INK)
    for i,(key,label) in enumerate(records):
        imgs=pair(pid,revs,k,key,rows)
        y=239+i*(size+18)
        text(d,50,y+24,'%02d'%(i+1),21,True,ACCENT,lat=True)
        text(d,50,y+69,label,19,True)
        text(d,50,y+108,str(imgs[0].width)+' px',19,False,QUIET,lat=True)
        text(d,50,y+142,str(rows[-1]['samples'])+' spp',18,False,QUIET,lat=True)
        for j,im in enumerate(imgs):
            show=resize_box(im,.86) if k=='face' else im
            place(can,show,211+j*(size+22),y,size,size)
    legend(d,w,h)
    save(can,out/(pid+'-change-'+k+'.jpg'))


def bodies(pid,revs,out,rows,frame):
    w=1910
    step=428
    height=813 if frame==1 else 580
    h=242+(height+18)*3+139
    title='全身四面　' + ('自然立位' if frame==1 else '腕を開いた姿勢')
    can,d=paper(pid,revs,title,w,h)
    for j,label in enumerate((revs[0].upper(),revs[1].upper(),'差分')):
        y=241+j*(height+18)
        text(d,54,y+25,label,32,True,ACCENT if j==1 else INK)
        text(d,54,y+80,'正投影',21,False,QUIET)
        text(d,54,y+122,'48 spp',19,False,QUIET,lat=True)
    for i,name in enumerate(ORDERS):
        x=177+i*step
        text(d,x+(step-18)/2,186,COLUMNS[i],28,True,INK,'mt')
        items=pair(pid,revs,'body'+str(frame),str(frame)+'-body_'+name,rows)
        # A common world scale across all four directions and both revisions.
        crop=.46 if frame==1 else .70
        m=items[0].width
        a=int(m*(1.-crop)*.5)
        for j,im in enumerate(items):
            panel=im.crop((a,0,m-a,m))
            if j<2:
                # No visible body pixels may be lost in this crop.
                bounds=im.getchannel('A').getbbox()
                assert bounds[0]>=a and bounds[2]<=m-a,(pid,name,bounds,a)
            place(can,panel,x,241+j*(height+18),step-18,height)
    legend(d,w,h)
    save(can,out/(pid+'-change-body'+str(frame)+'.jpg'))


def art(pid,revs,out):
    latest=DV/pid/revs[-1]
    src=source(pid)
    main=photo(latest)
    flanks=[exposed(pid,revs[-1],'face',key)[0] for key,_ in FACES[1:]]
    w,h=2260,1016
    can=Image.new('RGB',(w,h),PAPER)
    d=ImageDraw.Draw(can)
    d.rectangle((0,0,w,11),fill=ACCENT)
    text(d,53,43,'LIVS    /    DV01    /    '+pid+'    +    '+revs[-1].upper(),25,True,ACCENT,lat=True)
    text(d,52,92,('男性' if pid=='M01' else '女性')+'　本人らしさを見比べる',47,True)
    text(d,w-53,48,'成人　／　髪なし　／　灰色　／　同一の編集原本',26,False,QUIET,'rt')
    text(d,w-53,103,'外観未合格',31,True,HOT,'rt')
    d.line((53,163,w-53,163),fill=LIGHT,width=2)
    for col,(label,pic) in enumerate(zip(('採用原画 B','原画角・両瞳で登録','本人の右前 35°','本人の左前 35°'),[src,main,*flanks])):
        x=53+542*col
        text(d,x,199,label,29,True,ACCENT if col==1 else INK)
        if col>1:
            pic=resize_box(pic,.823)
        place(can,pic,x,254,526,584)
    d.line((53,868,w-53,868),fill=LIGHT,width=2)
    text(d,53,901,'左の2枚は同じ原画範囲。左右斜めは同じ正投影幅。顔の前後、耳の奥、後頭部は補完案。',29,True)
    text(d,53,956,'同じ人物に見えるか、目印の位置が合うかを別々に確認する。灰色の濃淡は肌・眉・目・唇の区別を含む。',25,False,QUIET)
    save(can,out/(pid+'-portraits.jpg'))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('dest',type=Path)
    p.add_argument('revs',nargs=2)
    p.add_argument('--people',nargs='+',default=['M01','F01'])
    p.add_argument('--series',nargs='+',default=['art','body1','body2',*REGIONS])
    a=p.parse_args()
    a.dest.mkdir(parents=True,exist_ok=True)
    for pid in a.people:
        rows=[]
        for k in a.series:
            if k=='art':
                art(pid,a.revs,a.dest)
            elif k.startswith('body'):
                bodies(pid,a.revs,a.dest,rows,int(k[-1]))
            else:
                portraits(pid,a.revs,a.dest,rows,k)
            print(pid,k,len(rows),flush=True)
        if rows:
            table(a.dest/(pid+'-changes.csv'),rows)
        json_save(a.dest/(pid+'-changes.json'),dict(person=pid,revisions=a.revs,plates=a.series,
            images={p.name:digest(p) for p in sorted(a.dest.glob(pid+'-*.jpg')) if '-change-' in p.name or '-portraits' in p.name},
            legend='Luma change from the output PNG at each original pixel. Clipped at 32 levels only for display. '
                   'Red brighter, blue darker, green gains and purple losses in masks at alpha 128. Noise is included. '
                   'Numerical luma comparisons use common, fully opaque pixels before cropping/resizing.'))


if __name__=='__main__':
    main()
