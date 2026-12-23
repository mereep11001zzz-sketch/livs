"""Paired observations. Use current supplementary close-ups only. No mirroring of toes or hands."""
from pathlib import Path
from functools import lru_cache
import sys, argparse, csv
import numpy as np
from PIL import Image, ImageDraw, ImageChops
from register import master
from refresh import board
from checkpoint import INK,PAPER,QUIET,LIGHT,BASE,ACCENT,HOT,text,place
from clips import hatch
from identity import digest,readj
from cut import table

@lru_cache(8)
def extra(pid,rev):
    data=master(pid,rev)
    root=data['root']
    out={}
    for group,name in [('window','window'),('window','clip'),('underside','lighting')]:
        p=root/group/(name+'.json')
        md=readj(p)
        assert md['study_sha256']==data['sha']
        assert (md.get('cameras_sha256') or md.get('camera_sha256'))==digest(root/'cameras.json')
        if name=='clip':assert digest(p.with_suffix('.npz'))==md['npz_sha256']
        out[name]=md
    return out
def render(pid,rev,k,pose=1,aux=False,hatching=True):
    m=master(pid,rev)
    root=m['root']
    name=str(pose)+'-'+k+'.png'
    if aux:
        rec=extra(pid,rev)['lighting']['renders'][name]
        path=root/'underside'/name;sha=rec['sha256']
    else:
        rec=m['photos'][name];path=root/'renders'/name;sha=rec['png_sha256']
        assert rec['study_sha256']==m['sha']
    assert digest(path)==sha
    im=Image.open(path).convert('RGBA')
    if k in ('head_high','head_low'):
        f=root/'window'/(k+'.png')
        assert digest(f)==extra(pid,rev)['window']['masks'][k]['mask_sha256']
        im.putalpha(ImageChops.darker(im.getchannel('A'),Image.open(f).convert('L')))
    if hatching and (root/'window/clip.json').exists():im=hatch(root,im,path.stem)
    return im
def longer_arm(pid,rev,k):
    m=master(pid,rev)
    root=m['root']
    photo=root/'arms'/('2-'+k+'.png')
    if not photo.exists():return render(pid,rev,k,pose=2)
    meta=readj(root/'arms/margins.json')
    rec=meta['measurements'][k]
    assert meta['study_sha256']==m['sha'] and meta['cameras_sha256']==digest(root/'cameras.json')
    assert digest(photo)==rec['png_sha256'] and not rec['wider']['out_of_frame_vertices']
    image=Image.open(photo).convert('RGBA')
    return hatch(root,image,photo.stem,rec['wider']['width_mm'])
def clip(im,box):
    return im.crop(tuple(round(i*(im.width if j%2==0 else im.height)) for j,i in enumerate(box)))
def stages(pid,rev,kind):
    if kind=='head':
        k=pid+'-head-close-r02.jpg'
        gold=board(k)
        for j,(view,title) in enumerate(zip(['head_front','head_q-35','head_q35','head_high','head_low','head_q135'],
                          ['正面','本人左前','本人右前','斜め上から','斜め下から','右後方から'])):
            y,x=divmod(j,3)
            piece=clip(gold,(x/3,(0,.469)[y],(x+1)/3,(.469,1)[y]))
            im=render(pid,rev,view)
            # Equal square-millimetre window in all orthographic views. Do not estimate the 2D lens.
            f=318/millimetres(pid,rev,view)
            im=clip(im,((1-f)*.5,(1-f)*.5,(1+f)*.5,(1+f)*.5))
            yield k,j,title,piece,im,view,False
    else:
        ishand=kind=='hand'
        k=kind+'-angles.jpg'
        gold=board(k);y=0 if pid=='M01' else 1
        if ishand:
            names=['手背側','掌側','親指側・前','自然に下ろした手']
            views=['hand_R_right','hand_R_left','hand_R_front','hand_R_q']
        else:
            names=['斜め上','本人の左から','本人の右から','足裏・補助光']
            views=['foot_R_q','foot_R_left','foot_R_right','foot_R_bottom']
        for j,(view,title) in enumerate(zip(views,names)):
            piece=clip(gold,(j/4,y/2,(j+1)/4,(y+1)/2))
            aux=view.endswith('_bottom')
            im=render(pid,rev,view,aux=aux)
            if ishand:
                im=clip(im,(.126,.015,.874,.985))
            yield k,j+4*y,title,piece,im,view,aux
def millimetres(pid,rev,k):return master(pid,rev)['cs'][k]['width_mm']
def rowindex(pid,rev,k,n,source,pose=1,aux=False):
    data=master(pid,rev);root=data['root']
    image=str(pose)+'-'+k+'.png'
    c=data['cs'][k]
    f=root/('underside' if aux else 'renders')/image
    return dict(person=pid,revision=rev,board=source,board_cell=n+1,study_sha256=data['sha'],view=k,
            projection=c['projection'],full_frame_width_mm=c['width_mm'],pose=pose,
            material='neutral',lights='standard + lower fill' if aux else 'standard',
            view_basis=' '.join(map(str,np.round(c['uvw'][2],5))),sha256=digest(f))
def header(W,H,sig,title,note):
    img=Image.new('RGB',(W,H),PAPER)
    d=ImageDraw.Draw(img)
    d.rectangle([0,0,W,13],fill=ACCENT)
    text(d,57,45,'LIVS   /   G1     +     DV01     /     '+sig,23,True,ACCENT,lat=True)
    text(d,57,90,title,45,True)
    text(d,W-58,109,note,24,False,QUIET,'rt')
    d.line((58,169,W-58,169),fill=LIGHT,width=2)
    return img,d
def plate(out,pid,rev,kind,rows):
    head=kind=='head'
    W,H=(2550,1274) if head else (2470,1504)
    title={'head':'頭部の斜め上下と耳の付け根','hand':'掌・指の付け根と自然立位の手','foot':'足背・土踏まず・足裏'}[kind]
    can,d=header(W,H,pid+'    /    '+rev.upper(),title,
                 '各組の左は補完図、右は灰色原本の実レンダー' if head else '上は補完図、下は同じ原本の右'+('手' if kind=='hand' else '足'))
    for s,j,lab,src,im,view,aux in stages(pid,rev,kind):
        rows.append(rowindex(pid,rev,view,j,s,aux=aux))
        if head:
            x=61+(j%3)*814;y=198+(j//3)*457
            text(d,x,y,lab,26,True)
            text(d,x+790,y+6,'DV.'+view,21,False,QUIET,'rt',True)
            place(can,src,x,y+46,387,381,'#e0dfe4')
            place(can,im,x+393,y+46,397,381)
        else:
            x=66+588*(j%4)
            text(d,x,208,lab,28,True)
            text(d,x+560,214,'DV.'+view,20,False,QUIET,'rt',True)
            place(can,src,x,262,566,512,'#dfdbe2')
            place(can,im,x,784,566,531)
    y=H-143
    d.line((57,y,W-57,y),fill=LIGHT,width=2)
    if head:
        text(d,57,y+24,'補完図は画角が未校正。灰色原本は正投影の同じ318 mm枠。斜め上下は首の一定高より上に写るサンプルだけを表示。',25,True)
        text(d,57,y+76,'眉・顎の強さ、眼の開き・唇は採用原画を優先。見えない奥行と耳根は構造の提案。',23,False,QUIET)
    elif kind=='hand':
        text(d,57,y+24,'補完図は指を開いた手と曲げた手。実物は4枚とも自然立位で、母指の向きと他の指の重なりを保った。',25,True)
        text(d,57,y+76,'親指側は正面からの近似。補完図の手の左右、伸展、母指対立、接触、握りの可動範囲は確定しない。',23,False,QUIET)
    else:
        text(d,57,y+24,'補完の両側面は同じ方向を向く。実物は右足に対して真横の左右から撮影し、画像を反転していない。',25,True)
        text(d,57,y+76,'足裏のみ標準照明に下からの拡散光を追加。趾の順序・踵・土踏まずを検討する。足圧や荷重変形は未検証。',23,False,QUIET)
    text(d,W-58,y+76,'Ref  eac30abf   /   Blender 4.3.2',22,False,QUIET,'rt',True)
    can.save(out/(pid+'-detail-'+kind+'.jpg'),quality=95,subsampling=0)
if __name__=='__main__':
    arg=argparse.ArgumentParser();arg.add_argument('out',type=Path);arg.add_argument('revision')
    arg.add_argument('--persons',nargs='+',default=['M01','F01'])
    args=arg.parse_args();args.out.mkdir(exist_ok=True,parents=True);rows=[]
    for p in args.persons:
        for k in ['head','hand','foot']:
            plate(args.out,p,args.revision,k,rows)
    table(args.out/'detail-views.csv',rows)
