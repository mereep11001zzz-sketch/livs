"""Fixed, human-readable face comparisons using the same crop and camera, plus an optional occlusion key."""
from pathlib import Path
from functools import lru_cache
import argparse
import csv
import sys
import numpy as np
from PIL import Image,ImageDraw

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'shared'))
from checkpoint import DV, DESIGN, INK, QUIET, PAPER, LIGHT, HOT, ACCENT, BASE, text, place, face_crop
from identity import digest, readj
from optic import PUPILS


def source(pid):
    return Image.open(DESIGN/'human-liv-baseline-r03'/('approved-'+pid+'-face-crop.png')).convert('RGB')


def loadrows(path):
    with path.open(encoding='utf8') as f:return list(csv.DictReader(f))


def photo(p):
    raw=p/'renders/1-art_head.png'
    meta=readj(p/'readback.json')
    assert digest(raw)==readj(p/'render-points.json')['render_sha256']
    assert meta['blend_sha256']==readj(p/'measure/dimensions.json')['study_sha256']
    assert readj(p/'cameras.json')['art_head']==readj(p.parent/'r01/cameras.json')['art_head']
    return face_crop(raw,meta['person']).convert('RGBA')


def key(p,framed):
    # This is a schematic copy for comparing visible areas, always next to a full view.
    meta=readj(p/'visibility/read.json')
    assert meta['study_sha256']==readj(p/'readback.json')['blend_sha256']
    pid=meta['person']
    s=source(pid)
    matte=Image.new('L',(framed.width*2,framed.height*2),0)
    def draw_mask(poly):
        xy=[((x+.5)*matte.width/s.width-.5,(y+.5)*matte.height/s.height-.5) for x,y in poly]
        ImageDraw.Draw(matte).polygon(xy,fill=255)
    draw_mask(meta['border']+meta['close'])
    if meta['wisp']:draw_mask(meta['wisp'])
    bg=Image.new('RGBA',framed.size,'#d5e2dc')
    dd=ImageDraw.Draw(bg)
    for x in range(-bg.height,bg.width,15):dd.line((x,0,x+bg.height,bg.height),fill='#abbdba',width=2)
    return Image.composite(bg,framed,matte.resize(framed.size,Image.Resampling.LANCZOS))


def pts(p):
    data=loadrows(p/'comparison/face.csv')
    def count(k):
        q=[r['within_read_interval'] for r in data if r['visibility']==k and r['status']=='compared']
        return str(q.count('True'))+' / '+str(len(q))
    return '直接 '+count('visible')+'　推定 '+count('estimate_visible')


def strip(img,wh,rect):
    box=tuple(round(x*b/a) for x,b,a in zip(rect,img.size*2,wh*2))
    return img.crop(box)


def proof(pid,revs,out):
    W,H=2544,1540
    can=Image.new('RGB',(W,H),PAPER)
    d=ImageDraw.Draw(can)
    d.rectangle((0,0,W,12),fill=ACCENT)
    text(d,61,47,'LIVS    /    DV01    /    '+pid+'     +     '+revs[-1].upper(),27,True,ACCENT,lat=True)
    name='成人男性' if pid=='M01' else '成人女性'
    text(d,61,91,name+'　両瞳で固定した原画角',54,True)
    text(d,W-60,51,'自然立位　／　Cycles CPU　／　1000 px から同範囲を表示',25,False,QUIET,'rt')
    text(d,W-60,104,'同一性は未合格' if int(revs[-1][1:])>=6 else '外観は独立審査中',32,True,HOT,'rt')
    d.line((60,172,W-60,172),fill=LIGHT,width=2)
    paths=[DV/pid/r for r in revs]
    src=source(pid)
    last=photo(paths[-1])
    pics=[src]+[photo(p) for p in paths]+[key(paths[-1],last)]
    labels=['採用原画']+['第'+str(int(r[1:]))+'稿　髪なし' for r in revs]+['髪で隠れる範囲の目安']
    notes=['顔の原寸切り出し']+[pts(p) for p in paths]+['斜線は画面上の補助表示']
    assert len(pics)==5
    eyes,mouth=([[63,119,230,186],[76,186,217,280]] if pid=='M01' else
                [[92,123,251,190],[106,181,244,273]])
    for j,img in enumerate(pics):
        x=60+488*j
        text(d,x,203,labels[j],31,True,ACCENT if j==3 else INK)
        text(d,x,248,notes[j],23,False,QUIET)
        place(can,img,x,289,470,526)
        place(can,strip(img,src.size,eyes),x,843,470,190)
        place(can,strip(img,src.size,mouth),x,1054,470,312)
    d.line((60,1390,W-60,1390),fill=LIGHT,width=2)
    text(d,60,1415,'直接と推定の数は各軸の読取幅に収まる点数。登録した瞳、隠れた点、未観測点は除外。陰影や表情の一致は別に見る。',27,True)
    text(d,60,1470,'右端は原画の髪の境界をなぞり、最新稿の複製に重ねた参照用の図。生え際や髪の奥行き、毛根の位置は決めていない。',25,False,QUIET)
    out.mkdir(parents=True,exist_ok=True)
    can.save(out/(pid+'-facial.jpg'),quality=95,subsampling=0)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('out',type=Path)
    ap.add_argument('revisions',nargs=3)
    args=ap.parse_args()
    for pid in ('M01','F01'):
        proof(pid,args.revisions,args.out)
