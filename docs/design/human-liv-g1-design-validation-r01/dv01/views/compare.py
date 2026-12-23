"""Audit and depict pairs of ACTUAL Blender silhouettes above registered supplemental panels."""
import numpy as np
from PIL import Image, ImageDraw, ImageColor
from pathlib import Path
import argparse, csv, json
from scipy import ndimage as nd
from register import (VIEWS,WORDS,SERIES,DV,HERE,Grid,registered,reference,model,bands,iou,landmarks,intervals,cuts,master)
from intake import intake
from refresh import verify
from checkpoint import text,INK,PAPER,LIGHT,QUIET,BASE
from cut import json_save,table
C0='#bc4e22';C1='#006e70';CREF='#2f374c';TINT='#eef0ee'
COL={'R03':'#755694','R02':'#9b5e37','S01':'#4e6b9d','H02':'#725586'}
def color(name):
    return np.array(ImageColor.getrgb(name))
def stat(d,x,y,label,n=20,**kw):text(d,x,y,label,n,**kw)
def circle(d,p,r,fill,edge,width=2):
    u,v=p
    d.ellipse([u-r,v-r,u+r,v+r],outline=edge,fill=fill,width=width)
def base(g,r,rm):
    ix,_=g.image_indices(r)
    piece=r['rgb'][ix]
    face=(.78*piece+.22*color(PAPER)).astype('uint8')
    img=np.where(rm[:,:,None],face,color(TINT).astype('uint8'))
    # The drawing's unaltered pixel aspect and the model's calibrated pixel aspect
    # are sampled on the same grid. No fit to a silhouette or to a local landmark.
    edge=rm^nd.binary_erosion(rm)
    img[edge]=color(CREF)
    return img
def panel(g,r,m,a,b,idx,versions,w,h):
    img=base(g,r,a)
    for j,rev in reversed(list(enumerate(versions))):
        e=b[rev]^nd.binary_erosion(b[rev])
        e=nd.binary_dilation(e,iterations=1 if g.head else 2)
        if j==0:
            yy,xx=np.nonzero(e)
            e[yy[((yy+xx//3)//(9 if g.head else 15))%2==0],xx[((yy+xx//3)//(9 if g.head else 15))%2==0]]=False
        img[e]=color(C0 if j==0 else C1)
    im=Image.fromarray(img)
    d=ImageDraw.Draw(im,'RGBA')
    # Put the ruler at the same world heights, never lock a shoulder or chin separately.
    for z in (range(g.H-250,g.H+1,50) if g.head else range(0,g.H+1,200)):
        y=g.row(z)
        d.line((0,y,im.width,y),fill=(38,57,64,46),width=1)
        if idx==0:
            text(d,7,y+4,str(z),13 if g.head else 22,False,QUIET,lat=True)
    points=r['points']
    for k,item in points.items():
        if idx in (1,2) and (k.startswith('ear_rim_outer') or k.startswith('pupil')):continue
        if not g.head and ('palm' in k):continue
        q=g.pixel(g.coords(r,item['pixel']))
        for i,rev in enumerate(versions):
            t=g.pixel(g.coords(m[rev],m[rev]['points'][k]))
            col=C1 if i else C0
            d.line((*q,*t),fill=col,width=2)
            radius=(3.6 if g.head else 6.8) if i else (4.6 if g.head else 8.3)
            circle(d,t,radius,col,'white',width=1 if g.head else 2)
        circle(d,q,4 if g.head else 7,None,CREF,width=2 if g.head else 3)
    focus=['H04','H07','H10','H12'] if g.head else ['T02','T05','T08','T11']
    tag=versions[-1]
    previous=-100
    for row in cuts(g,m[tag],tag,idx,b[tag],a):
        if row['plane'] not in focus:continue
        u,v=g.pixel([row['main_cut_end_mm'],row['z_mm']])
        x=im.width-13
        yy=max(v,previous+(24 if g.head else 32));previous=yy
        end=x-(44 if g.head else 57)
        d.line((u,v,end-15,v,end,yy),fill=(27,68,65,160),width=1 if g.head else 2)
        d.line((u,v-4,u,v+4),fill=CREF,width=2)
        text(d,x,yy,row['plane'],15 if g.head else 22,True,CREF,'rm',True)
    return im.resize((w,h),Image.Resampling.LANCZOS)

def compare(out,pid,series,versions,rows,calib):
    g=Grid(pid,series)
    w=574 if g.head else 510
    h=round(w*len(g.z)/len(g.x))
    W=2520;H=h+532
    can=Image.new('RGB',(W,H),PAPER);d=ImageDraw.Draw(can)
    d.rectangle((0,0,W,13),fill=C1)
    text(d,58,42,'LIVS     /     G1     /     DV01      +      '+pid+'     /     '+series,23,True,C1,lat=True)
    text(d,58,91,('旧着衣の照合　' if series=='R03' else '')+SERIES[series]+'と実投影の重ね合わせ',42,True)
    x0=1427
    for i,(lab,col) in enumerate(zip(['補完図']+[r.upper()+'  灰色原本' for r in versions],[CREF,C0,C1])):
        x=x0+[0,274,650][i]
        if i==0:
            circle(d,(x+15,104),10,None,col,3)
        elif i==1:
            for n in range(3):d.line((x+n*17,105,x+n*17+9,105),fill=col,width=4)
            circle(d,(x+22,105),7,col,None)
        else:
            d.line((x,105,x+48,105),fill=col,width=4)
            circle(d,(x+22,105),7,col,None)
        text(d,x+64,90,lab,27,True,col)
    d.line((58,161,W-58,161),fill=LIGHT,width=2)
    ds={}
    for idx,v in enumerate(VIEWS):
        g,r,m,a,b=registered(pid,series,idx,versions)
        ds[v]=dict(art=a,**b)
        cell=608
        x=44+idx*cell+(cell-w)//2
        y=228
        text(d,x,185,WORDS[idx],27,True)
        text(d,x+w,188,v.upper(),21,False,QUIET,'rt',True)
        can.paste(panel(g,r,m,a,b,idx,versions,w,h),(x,y))
        all_regs=dict(art=r,**m)
        calib.extend([dict(person=pid,set=series,view=v,revision=rev,path=t['source'],
             crop_xyxy=list(t['crop']),mm_per_px=t['mm_px'],uv_origin_at_crown_px=t['uv'],
             drawing_shift_excluded_mm=t.get('shift'),study_sha256=t.get('study'))
             for rev,t in all_regs.items()])
        masks=[g.raster(reference(pid,series,idx,h0)) for h0 in [-1,1]]
        for order,rev in enumerate(versions):
            rec=dict(person=pid,set=series,view=v,revision=rev)
            region=bands(g,a,b[rev])
            refs=[bands(g,q,b[rev])[0]['iou'] for q in masks]
            whole=region[0]
            rows['silhouettes'] += [{**rec,**reg} for reg in region]
            rows['sensitivity'].append({**rec,'low':refs[0],'nominal':whole['iou'],'high':refs[1]})
            rows['points'] += [{**rec,**q} for q in landmarks(g,r,m[rev],idx)]
            rows['sections'] += [{**rec,**q} for q in cuts(g,m[rev],rev,idx,b[rev],a)]
            yy=y+h+20+order*46
            co=[C0,C1][order]
            text(d,x,yy,rev.upper(),24,True,co,lat=True)
            text(d,x+100,yy,f"{whole['iou']*100:.2f}%",25,True,co,lat=True)
            text(d,x+w,yy,f"端差 {whole['median_abs_edge_mm']:.1f} mm",23,False,QUIET,'rt')
    for a,b in [('front','back'),('left','right')]:
        for rev in ds[a]:
            _,lo,hi=g.region()[0]
            use=(g.z>=lo)&(g.z<hi)
            one,two=ds[a][rev][use],ds[b][rev][use,::-1]
            rows['opposing'].append(dict(person=pid,set=series,pair=a+'-'+b,revision=rev,
               direct_iou=round(iou(one,two),7),difference_cells=int((one!=two).sum()),grid_mm=g.step))
    y=H-168
    d.line((58,y,W-58,y),fill=LIGHT,width=2)
    text(d,58,y+24,'頭頂と頭頂下45 mmの頭蓋中央で整列。原本間の前後移動は全身図で比較。' if g.head else
         '身長と足首位置で整列。手首・指先・肘・肩・股・膝は位置の目安。服と姿勢の差を残した。',25,True)
    text(d,W-58,y+25,'目盛は床からの高さ  mm',24,False,QUIET,'rt')
    text(d,58,y+75,'重なりは輪郭マスクの共通面積 ÷ 和集合。端差は各高さの左右外端の絶対差の中央値。補完図に仮の縮尺を与えた比較で、実際の寸法や外観の採点には使わない。',23,False,QUIET)
    text(d,58,y+117,'丸は補完上の読取点、色点は設計点の実投影。断面番号の引出線は '+versions[-1].upper()+' で選んだ体表断面の端を示す。',22,False,QUIET)
    can.save(out/(pid+'-'+series+'.jpg'),quality=94,subsampling=0)

def run(folder,versions):
    intake();verify()
    folder.mkdir(exist_ok=True,parents=True)
    rows={k:[] for k in ('silhouettes','sensitivity','opposing','points','sections')};calib=[]
    for pid in ['M01','F01']:
        for s in SERIES:
            compare(folder,pid,s,versions,rows,calib)
            print(pid,s,'complete',flush=True)
            reference.cache_clear()
    for k,r in rows.items():
        table(folder/(k+'.csv'),r)
    json_save(folder/'registration.json',dict(units='mm',u='right in each image',z='above floor',
        registration='head at crown−45 mm. Bodies at ankle midpoint. Fixed scale, no local fitting.',records=calib))
    print({k:len(r) for k,r in rows.items()})
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('out',type=Path)
    ap.add_argument('revision',nargs='?',default='r02')
    a=ap.parse_args()
    run(a.out,['r01'] if a.revision=='r01' else ['r01',a.revision])
