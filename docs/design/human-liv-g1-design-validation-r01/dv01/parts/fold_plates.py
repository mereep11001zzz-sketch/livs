"""Draw R09 A/B plates from checked real renders and independently sectioned profiles."""
import argparse
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from eye_plates import (DV,DEFAULT,data,header,validate_sets,source,strip,face_crop,place,
                        eye_band,INK,QUIET,ACCENT,HOT,AZURE,AMBER,BASE,PAPER,LIGHT,
                        text,table,json_save,digest,readj)
from fold_control import VIEWS
from fold_profile import read_curve

VIOLET='#7c4282'
CASES=[('rest','中立',INK),('narrow','谷を下げる',AZURE),('broad','谷を上げる',AMBER),
       ('depth','谷を浅くする',VIOLET),('blend','下げて浅くする',ACCENT)]


def graph(can,d,x,y,side,summary):
    text(d,x,y,'本人'+('右' if side=='R' else '左')+'　／　上瞼の縁から最初の谷までの高さ',29,True)
    w=1017
    def pt(u,v):
        return (round(x+72+(u-20)*w/60),round(y+432-36*v))
    for v in range(0,11,2):
        d.line((pt(20,v),pt(80,v)),fill=LIGHT,width=2)
        text(d,x+47,pt(20,v)[1],str(v),21,False,QUIET,'rm',lat=True)
    text(d,x+30,y+48,'mm',19,False,QUIET,'mm',True)
    for u in range(20,81,5):
        selected=u in (20,50,80)
        d.line((pt(u,0),pt(u,10)),fill='#adbeba' if selected else '#e4e9e6',width=2 if selected else 1)
        if u%10==0:
            text(d,pt(u,0)[0],y+454,str(u)+'%',22,selected,ACCENT if selected else QUIET,'mt',True)
    for name,label,color in CASES:
        if name=='depth':
            continue
        raw=[r for r in summary if r['side']==side and r['case']==name]
        a=[pt(float(r['percent']),float(r['first_Z_mm'])) for r in raw]
        assert len(a)==13
        d.line(a,fill=color,width=4,joint='curve')
        for (xx,yy),r in zip(a,raw):
            d.ellipse([xx-5,yy-5,xx+5,yy+5],fill=color)
            if r['first_is_peak']=='False':
                d.ellipse([xx-10,yy-10,xx+10,yy+10],outline=HOT,width=3)


def geometry(can,d,folder,pid,summary):
    # Same world directions in both adult studies. Origin is the upper edge
    # at the central cut, not the centre of the eyeball.
    with np.load(folder/'profiles.npz',allow_pickle=False) as archive:
        for i,side in enumerate(['R','L']):
            x=52+i*1200
            y=1205
            graph(can,d,x,y,side,summary)
            point=25 if (pid,side) in [('M01','L'),('F01','R')] else 50
            if pid=='F01' and side=='L':
                point=80
            example='blend' if point==80 else 'rest'
            curve,features,peak=read_curve(archive[f'{example}_{side}_{point}'])
            origin=(x+150,2212)
            step=24
            def at(a,b):
                return round(origin[0]+a*step),round(origin[1]-b*step)
            d.rectangle((x,1735,x+448,2255),fill='#ffffff')
            for u in range(-6,13,2):
                d.line((at(u,0),at(u,18)),fill=LIGHT,width=2)
            for v in range(0,19,2):
                d.line((at(-6,v),at(12,v)),fill=LIGHT,width=2)
            assert (curve.min(0)>[-6.,-.8]).all() and (curve.max(0)<[12.,19.]).all()
            path=[at(*q) for q in curve]
            assert len(path)>5
            d.line(path,fill=INK,width=5,joint='curve')
            for k,color,size in [(peak[1],AMBER,14),(features[0][1],ACCENT,8)]:
                xx,yy=at(*curve[k])
                assert x+2<xx<x+440 and 1742<yy<2254
                d.ellipse([xx-size,yy-size,xx+size,yy+size],fill=color)
            text(d,x+208,2240,'前方 →　／　格子 2 mm',20,False,QUIET,'mm')
            row,=[r for r in summary if r['case']==example and r['side']==side and int(r['percent'])==point]
            xx=x+491
            text(d,xx,1764,'矢状断　'+str(point)+'%　／　'+dict((q,l) for q,l,c in CASES)[example],27,True)
            for j,(key,name,col) in enumerate([('first_Z_mm','最初の谷',ACCENT),('peak_Z_mm','起伏の大きな谷',AMBER)]):
                yy=1841+j*58
                text(d,xx,yy,name,25,True,col)
                text(d,xx+553,yy,'%.2f mm'%float(row[key]),28,True,col,'rt',True)
            text(d,xx,2000,'同じ谷を指す' if row['first_is_peak']=='True' else '同じ断面で拾う場所が変わる',27,True,
                 QUIET if row['first_is_peak']=='True' else HOT)
            if point==80:
                note=['浅くすると、奥行きの差が 0.1 mm 未満に。','別の凹みを拾って高さが飛ぶ。','谷の移動量としては使えない。']
            elif point==25:
                note=['縁のすぐ上に小さな凹凸がある。','その先まで追うと別の谷が現れる。','丸印は形状の判定点で、目視幅は未確定。']
            else:
                note=['2つの方法で同じ谷を選ぶ例。','画像でその谷が追えるかは別に調べる。','未観測の幅を 0 mm として扱わない。']
            for j,line in enumerate(note):
                text(d,xx,2069+45*j,line,23,False,QUIET)


def page(root,pid):
    dest=root/'fold'
    folder=dest/pid
    report=readj(dest/'conventions.json')
    assert all(digest(dest/k)==v for k,v in report['files'].items())
    assert tuple(n for n,_,_ in CASES)==tuple(VIEWS)
    shots,records=validate_sets(root,pid,'r09',('fold',),15)
    summary=data(folder/'features.csv')
    main,d=header(pid,'上瞼の折れを動かす','目の開きは固定　／　見える幅は未判定',2454,2405,'r09')
    art=source(pid)
    rect=[63,119,230,186] if pid=='M01' else [92,123,251,190]
    for i,(name,title,color) in enumerate([('art','採用原画',INK)]+CASES):
        x=52+395*i
        text(d,x,198,title,30,True,color)
        if name=='art':
            place(main,art,x,252,380,432)
            place(main,strip(art,art.size,rect),x,699,380,158)
            for j,line in enumerate(['上　原画角','中　両目の拡大','下　単一材の反転光']):
                text(d,x,913+42*j,line,25,True,QUIET)
        else:
            place(main,face_crop(shots[name,'art_head'],pid),x,252,380,432)
            place(main,eye_band(shots[name,'eyes']),x,699,380,158)
            place(main,eye_band(shots[name,'eye_q'],'eye_q'),x,871,380,193)
    d.line((52,1093,2402,1093),fill=LIGHT,width=2)
    for i,(name,title,color) in enumerate(item for item in CASES if item[0]!='depth'):
        x=52+i*348
        d.line((x,1144,x+67,1144),fill=color,width=7)
        text(d,x+86,1128,title,25,True,color)
    d.ellipse([1534,1133,1557,1156],outline=HOT,width=4)
    text(d,1577,1128,'測り方によって谷が変わる位置　／　横軸は目頭からの割合',24,True,HOT)
    geometry(main,d,folder,pid,summary)
    d.line((52,2284,2402,2284),fill=LIGHT,width=2)
    text(d,52,2310,'線は 13 断面の高さを順に結んだもの。上瞼の縁から表面を 20 mm たどり、谷の前後にある山までの奥行差の小さい方を起伏とした。',25,True)
    text(d,52,2358,'同じ角度の各列で画角と光を共通化。実形の差は見える二重幅に換算していない。下の断面では線に沿った距離と高さを区別する。',23,False,QUIET)
    path=dest/(pid+'-fold.jpg')
    main.save(path,quality=95,subsampling=0)
    return path,records


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root',type=Path,default=DEFAULT)
    ap.add_argument('--people',nargs='+',choices=['M01','F01'],default=['M01','F01'])
    o=ap.parse_args()
    info={}
    captures=[]
    for p in o.people:
        f,records=page(o.root,p)
        info[f.name]=digest(f)
        captures.extend(records)
        print(p,f.name,len(records))
    if o.people==['M01','F01']:
        folder=o.root/'fold'
        table(folder/'captures.csv',captures)
        json_save(folder/'plates.json',dict(plates=info,photos=len(captures),captures=digest(folder/'captures.csv'),
            measured=digest(folder/'conventions.json'),checks=['actual geometry','no local crossings',
            'same neutral art and oblique RGBA as independent captures','same seed and AgX']))
