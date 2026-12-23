"""Body sections with observed line intervals in the page margins.
The four interval tracks per source are read from its 2D panels, not a reconstructed cross-section.
"""
from pathlib import Path
import argparse
import numpy as np
from PIL import Image,ImageDraw
from register import DV,VIEWS,Grid,model,reference,intervals,master
from checkpoint import text,PAPER,LIGHT,INK,QUIET
from compare import C0,C1,COL
from cut import bounds,table
from functools import lru_cache

@lru_cache(40)
def art(pid,series,idx):
    g=Grid(pid,series)
    return g,g.raster(reference(pid,series,idx))

def bars(d,center,f,r,out,idx,spans,color):
    ox,oy=center
    # +Y at top of page. Front observer is at page top (+Y), sees -X on the right.
    # Back, left and right intervals are reflected into the same display basis.
    for a,b in spans:
        if idx==0:p=[ox+a*f,oy-r-out,ox+b*f,oy-r-out]
        if idx==3:p=[ox-b*f,oy+r+out,ox-a*f,oy+r+out]
        if idx==1:p=[ox+r+out,oy+a*f,ox+r+out,oy+b*f]
        if idx==2:p=[ox-r-out,oy-b*f,ox-r-out,oy-a*f]
        d.line(p,fill=color,width=5)
        for x,y in (p[:2],p[2:]):
            d.line((x,y-4,x,y+4) if idx in (0,3) else (x-4,y,x+4,y),fill=color,width=3)

def section_data(pid,rev,k,head):
    pl,loops=master(pid,rev)['cuts'][k]
    dx,dy=0.,0.
    if head:
        dx=model(pid,rev,True,0)['shift']
        dy=model(pid,rev,True,2)['shift']
    return pl,[c*[-1,-1]-[dx,-dy] for c in loops]
def make(pid,out,versions,head,records):
    # stack of six diagnostic transverse planes in mm, common scale within a plate
    names=['H02','H04','H06','H07','H10','H12'] if head else ['T02','T05','T06','T08','T11','T13']
    refs=['H02'] if head else ['S01','R02','R03']
    W,H=2540,1950
    can=Image.new('RGB',(W,H),PAPER)
    d=ImageDraw.Draw(can)
    d.rectangle((0,0,W,13),fill=C1)
    text(d,60,47,'LIVS     /     DV01     /     '+pid+'     /     '+versions[-1].upper(),26,True,C1,lat=True)
    text(d,60,93,('頭部' if head else '体幹・腕')+'の実測断面と四面の占有区間',46,True)
    labels=[(C0,versions[0].upper()+' の実断面'),(C1,versions[-1].upper()+' の実断面')]
    labels+=[(COL[s],{'R03':'旧 R03','R02':'R02 全身','S01':'追加下着','H02':'R02 頭部'}[s]) for s in refs]
    for i,(co,lab) in enumerate(labels):
        x=1198+258*i
        d.line((x,115,x+47,115),fill=co,width=6);text(d,x+62,102,lab,24,True,co)
    d.line((60,177,W-60,177),fill=LIGHT,width=2)
    r=286;scale=r/(153 if head else 402)
    for i,k in enumerate(names):
        x,y=60+812*(i%3),210+767*(i//3)
        ox,oy=x+390,y+383
        c,dta=section_data(pid,versions[-1],k,head)
        z=c['center'][2]
        text(d,x+8,y,k+'   '+c['title'],28,True)
        text(d,x+786,y+2,f'z  {z:.1f} mm',24,False,QUIET,'rt',True)
        grid=25 if head else 50
        for tick in range(-8,9):
            v=tick*grid*scale
            if abs(v)>=r:continue
            for line in [(ox+v,oy-r,ox+v,oy+r),(ox-r,oy+v,ox+r,oy+v)]:
                d.line(line,fill='#b4c3bc' if tick==0 else '#e0e6e2',width=2 if tick==0 else 1)
        d.rectangle((ox-r,oy-r,ox+r,oy+r),outline=LIGHT,width=2)
        for j,source in enumerate(refs):
            for idx in range(4):
                g,m=art(pid,source,idx)
                spans=intervals(g,m,z)
                bars(d,(ox,oy),scale,r,11+12*j,idx,spans,COL[source])
        for j,rev in enumerate(versions):
            pl,loops=section_data(pid,rev,k,head)
            focus=pl['selected'];sample=loops[focus]
            w,dep,girth,area=bounds(sample)
            style=[C0,C1][j]
            for ix,curve in enumerate(loops):
                a=curve*scale+[ox,oy]
                d.line([tuple(r) for r in np.vstack([a,a[0]])],fill=style,width=4 if j else 3,joint='curve')
            records.append(dict(person=pid,revision=rev,plane=k,level_mm=round(pl['center'][2],5),
                width_mm=round(w,4),depth_mm=round(dep,4),perimeter_mm=round(girth,4),other_loops=len(loops)-1,
                source_rows_sampled_at_mm=round(z,5),head_origin='vault center at 45 mm from apex' if head else 'ankles'))
            text(d,x+15+j*395,y+734,f'{rev.upper()}   {w:.1f} × {dep:.1f}',25,True,style,'lb',True)
    y=1758
    d.line((60,y,W-60,y),fill=LIGHT,width=2)
    text(d,60,y+29,'上が前、紙面左が本人右。外側の線は各補完図で対応する高さの見える区間。上に正面、下に背面、左右は本人の各側面。',26,True)
    text(d,60,y+79,'内側は同一原本から再計測した体表のみ。幅 × 前後径は選択した主輪郭の値。耳、腕や胴が同じ輪郭でつながる高さも含む。',24,False,QUIET)
    text(d,60,y+125,'横の棒の長さを奥行に転用しない。旧版は同名の設計点高で重ね、補完図の読み取りは新版の z にそろえた。',24,False,QUIET)
    text(d,W-61,y+124,f'1目盛  {grid} mm',23,True,C1,'rt')
    can.save(out/(pid+'-sections-'+('head' if head else 'trunk')+'.jpg'),quality=95,subsampling=0)
    art.cache_clear();reference.cache_clear()
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('out',type=Path);ap.add_argument('version')
    ap.add_argument('--persons',nargs='+',default=['M01','F01'])
    args=ap.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    rr=[]
    for p in args.persons:
        for h in [True,False]:make(p,args.out,['r01',args.version],h,rr)
    table(args.out/'section-plates.csv',rr)
