"""Reassemble the 20 preassigned trials from immutable original renders.
Never sort the A/B key by judgement, warp pixels, or normalize each delta separately.
"""
from pathlib import Path
import sys
from collections import Counter
from PIL import Image,ImageDraw
from layer_replay import DV,readj,digest
from checkpoint import PAPER,INK,LIGHT,QUIET,HOT,ACCENT,place,text,face_crop
from cut import json_save,table
sys.path.insert(0,str(DV/'views'))
from changes import compare
from facial import source

ROOT=DV/'qa'
OUT=ROOT/'support'
FIRST='fd59720e5d66fff5fa051625c83831980b8319f4ab2dc33112ff808fa64ecbf7'
EXPECTED={'M01':(9,0,2),'F01':(2,5,2)}
TAKE={
    'M01':('眉間から両眼窩へ','眉頭間の陰が下に移り、浅い弧が残る。','新しい弧と下の帯','目頭と鼻根の境','横の境が鼻へ寄る'),
    'F01':('上まぶたの弧と目頭','上縁の山は瞳に寄るが、目頭の下に新たな反り。','まぶたの山と白目','目頭下の反り','下縁の反りが残る')
}


def read_first():
    path=ROOT/'support-first.md'
    assert digest(path)==FIRST
    out={}
    for line in path.read_text().splitlines():
        if line.startswith('## '):
            pid=line.split()[1]
            assert pid in EXPECTED
        if line.startswith(('|gray-','|saved-','|mirror-')):
            _,name,choice,note,_=line.split('|')
            side=choice[0] if choice!='不明' else '-'
            assert side in ('A','B','-') and (pid+'/'+name) not in out
            out[pid+'/'+name]=side,choice,note
    return out


def origins(pid,tag):
    dose,camera=tag.split('-',1)
    saved=DV/pid/'r09'
    trial=DV/pid/'support-study'
    assert dose in ('gray','saved','mirror')
    p=saved/'renders'/('1-'+camera+'.png') if dose=='gray' else saved/'relief'/dose/(camera+'.png')
    t=(trial/'fan'/(tag.replace('gray-','regular-')+'.png') if pid=='M01'
       else trial/'result'/'views'/(tag+'.png'))
    return {'baseline':p,'trial':t}


def strip(im,x1,y1,x2,y2):
    assert im.width==im.height
    return im.crop(tuple(round(im.width*v) for v in [x1,y1,x2,y2]))


def panel(pid,photos,votes):
    title,verdict,eyes,saved,mirror=TAKE[pid]
    can=Image.new('RGB',(1872,1324),PAPER)
    d=ImageDraw.Draw(can)
    text(d,48,32,'LIVS   /   DV01    +    '+pid+'    /    R09',24,True,ACCENT,lat=True)
    text(d,48,76,title,46,True)
    text(d,1824,37,'第9稿を保持　／　試作は見送り',25,True,HOT,'rt')
    text(d,1824,86,verdict,30,True,INK,'rt')
    d.line((48,151,1824,151),fill=LIGHT,width=3)
    left=48
    step=448
    photos0=[source(pid)]+[face_crop(p,pid) for p in origins(pid,'gray-art_head').values()]
    # Crop the already computed difference at exactly the same pixel rectangle.
    ref=photos0[1]
    from optic import reg,FACE_N
    cx,cy=reg(pid)[0]
    im=photos['gray-art_head'][2]
    x,y=[round(im.width/2-(v+.5)*im.width/FACE_N) for v in (cx,cy)]
    photos0.append(im.crop((x,y,x+ref.width,y+ref.height)))
    for i,(label,im) in enumerate(zip(('採用原画　顔','第9稿','構造試作','試作 − 第9稿'),photos0)):
        c=left+i*step
        text(d,c+215,176,label,28,True,ACCENT if i==1 else INK,'mt')
        place(can,im,c,222,432,388)
    d.line((48,632,1824,632),fill=LIGHT,width=2)
    region=(.24,.31,.90,.713) if pid=='F01' else (.32,.31,.995,.713)
    for j,(key,caption,desc) in enumerate([('gray-eyes','両目・通常光',eyes),
                                         ('saved-eye_q','斜め・単一材',saved),('mirror-eye_q','同じ角度・反転光',mirror)]):
        y=653+j*194
        text(d,50,y+43,caption,28,True)
        text(d,50,y+96,desc,26,False,QUIET)
        for i,im in enumerate(photos[key],1):
            part=strip(im,.035,.28,.965,.68) if j==0 else strip(im,*region)
            place(can,part,left+i*step,y,432,179)
    d.line((48,1240,1824,1240),fill=LIGHT,width=2)
    a,b,u=votes
    text(d,48,1271,f'匿名の初読　　第9稿 {a}　／　試作の局所 {b}　／　保留 {u}',24,True,INK)
    text(d,1824,1271,'橙は明るく、青は暗く変化。表示差 ±32 で飽和。',23,False,QUIET,'rt')
    path=OUT/(pid+'-review.jpg')
    can.save(path,quality=94,subsampling=0)
    return digest(path)


def main():
    OUT.mkdir(exist_ok=True)
    first=read_first()
    assigned=readj(ROOT/'support-order.json')
    assert set(assigned)==set(first) and len(first)==20
    output=[]
    report=dict(key=digest(ROOT/'support-order.json'),first=FIRST,results={})
    for pid in EXPECTED:
        photos={}
        votes=Counter()
        for label,(side,choice,note) in first.items():
            person,tag=label.split('/')
            if person!=pid:
                continue
            entries=assigned[label]
            paths=origins(pid,tag)
            assert set(entries)=={'A','B'} and set(r['variant'] for r in entries.values())==set(paths)
            pair={}
            for ab,r in entries.items():
                name=r['variant']
                path=paths[name]
                assert digest(path)==r['sha256'],path
                with Image.open(path) as im:
                    assert im.mode=='RGBA' and im.width==im.height
                    pair[name]=im.copy()
            w='undecided' if side=='-' else entries[side]['variant']
            votes[w]+=1
            base,trial=[pair[k] for k in ('baseline','trial')]
            delta,values=compare(base,trial)
            if tag in ('gray-art_head','gray-eyes','saved-eye_q','mirror-eye_q'):
                photos[tag]=base,trial,delta
            output.append(dict(subject=pid,view=tag,first_choice=choice,read_as=w,observation=note,
                A=str(paths[entries['A']['variant']].relative_to(DV)),B=str(paths[entries['B']['variant']].relative_to(DV)),
                width_px=base.width,**values))
        result=tuple(votes[k] for k in ('baseline','trial','undecided'))
        assert result==EXPECTED[pid]
        report['results'][pid]=dict(counts=dict(votes),plate=panel(pid,photos,result))
    table(OUT/'pairs.csv',output)
    report['pairs']=digest(OUT/'pairs.csv')
    json_save(OUT/'checks.json',report)
    print(report['results'])


if __name__=='__main__':
    main()
