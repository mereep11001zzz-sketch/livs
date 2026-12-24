"""Compare actual R08/R09 crops, fixed-plane sections and point transport.
The 12 sites were selected after diagnosis, not as a random sample.
"""
import argparse,csv
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from trace_plates import (plot,cached_image,BEFORE,AFTER,EYE,to_local,
                          text,ACCENT,HOT,PAPER,INK,LIGHT,QUIET,project)
from span_sections import PLAN,DV,readj,digest,SHIFT
from cut import table,json_save

MODES={'oblique':'斜め 45°','sagittal':'矢状','edge':'辺に垂直','lateral':'左右方向'}
PAIRS=('r08','r09')
CROPS={'eyes':81,'nose':91,'shoulder_R':244,'leg_R_back':329,'pelvis':357}


def crop(path,cam,view,point):
    im=cached_image(path)
    n=cam['n']
    assert im.size==(n,n) and cam['projection']=='ORTHO'
    uv=project(cam,point)
    radius=round(.5*CROPS[view]*n/cam['width_mm'])
    c=np.clip(np.rint(uv),radius,n-radius).astype(int)
    box=tuple(np.r_[c-radius,c+radius])
    area=im.crop(box)
    card=Image.new('RGB',(174,174),'#e8ece9')
    patch=area.resize(card.size,Image.Resampling.LANCZOS)
    card.paste(patch,(0,0),patch)
    a,b=(uv+.5-box[:2])*87/radius-.5
    assert 6<a<168 and 6<b<168
    d=ImageDraw.Draw(card)
    for r,k in ((7,PAPER),(6,HOT)):
        d.ellipse((a-r,b-r,a+r,b+r),outline=k,width=2)
    return card,box


def page(pid,root,out,override,links,rows):
    src=root/pid
    plan=readj(src/'plan.json')
    assert plan['revisions']==list(PAIRS) and plan['origin_shift_on_n_mm']==SHIFT
    assert plan['shapes']==digest(src/'sections.npz') and plan['motion']==digest(src/'motion.csv')
    links.update(src/k for k in ('plan.json','sections.npz','motion.csv'))
    for rev,h in zip(PAIRS,plan['study']):
        cams=DV/pid/rev/'cameras.json'
        assert digest(cams)==plan['cameras']
        assert digest(DV/pid/rev/'study.blend')==h
        links.update([cams,DV/pid/rev/'study.blend'])
    camera=readj(cams)
    with open(src/'motion.csv') as fp:
        stats={r['section']:r for r in csv.DictReader(fp)}
    path=out/(pid+'-focus.png')
    w,h=1980,1890
    image=Image.new('RGB',(w,h),PAPER)
    d=ImageDraw.Draw(image)
    d.rectangle((0,0,w,11),fill=ACCENT)
    text(d,48,37,'LIVS   /   DV01    +    '+pid+'    /    R08  –  R09',24,True,ACCENT,lat=True)
    text(d,w-45,39,'診断後に選んだ断面　　原点は第8稿で固定',24,True,QUIET,'rt')
    text(d,45,82,'目頭・鼻・顎と脇の厚み' if pid=='M01' else '眉と目尻・顎・下着の脚口',46,True)
    for x,color,label in [(1100,BEFORE,'第8稿'),(1297,AFTER,'第9稿'),(1499,EYE,'眼球 9'),(1690,QUIET,'肌 9')]:
        d.line((x,119,x+54,119),fill=color,width=5)
        text(d,x+68,106,label,23,True,color)
    d.line((45,160,w-45,160),fill=LIGHT,width=2)
    with np.load(src/'sections.npz',allow_pickle=False) as arrays:
        for i,(name,pl) in enumerate(plan['planes'].items()):
            layer,view,frame=pl['layer'],pl['view'],pl['frame']
            packet={(r,layer):arrays[name+'_'+r+'_'+layer] for r in PAIRS}
            packet['transport']=arrays[name+'_transfer']
            for k in pl['neighbors']:
                packet['r09',k]=arrays[name+'_r09_'+k]
            plotimg,data=plot(pid,frame,name,pl,(0.,0.),pl['span'],links,PAIRS,None,focus=packet)
            row=stats[name]
            assert data['old_points']==int(row['samples']) and data['new_points']>0
            for x,y in [('peak_displacement_mm','max_mm'),('peak_normal_angle_deg','max_deg'),
                        ('median_displacement_mm','median_mm'),('p95_normal_angle_deg','p95_deg')]:
                assert np.isclose(data[x],float(row[y])),(pid,name,x,data[x],row[y])
            a,b=46+961*(i%2),197+514*(i//2)
            text(d,a,b,f'{i+1:02}',22,True,ACCENT,lat=True)
            text(d,a+44,b-3,pl['label'],27,True)
            text(d,a+908,b,MODES[pl['mode']]+'    '+layer,19,False,QUIET,'rt')
            image.paste(plotimg,(a,b+44))
            shot=str(frame)+'-'+view+'.png'
            center=to_local(pl,(0.,0.))
            refs={}
            x=a+553
            for j,(rev,color) in enumerate(zip(PAIRS,(BEFORE,AFTER))):
                loc=(override/pid if override and j else DV/pid/rev)/'renders'/shot
                card,box=crop(loc,camera[view],view,center)
                if j:assert box==old_box
                old_box=box
                refs[rev+'_sha256']=digest(loc)
                image.paste(card,(x+182*j,b+44))
                text(d,x+182*j+87,b+225,rev.upper(),19,True,color,'mt',lat=True)
            text(d,x,b+263,'格子  %g mm'%data['grid_mm'],20,True,QUIET)
            text(d,x+355,b+263,'%d 点を追跡'%data['old_points'],20,True,QUIET,'rt')
            for j,(key,label,fmt) in enumerate([
                ('peak_displacement_mm','移動の最大値','%.3f mm'),
                ('peak_off_plane_mm','面外成分の最大値','%.3f mm'),
                ('p95_normal_angle_deg','法線の回転 95%点','%.1f°'),
                ('peak_normal_angle_deg','法線の回転 最大','%.1f°')]):
                y=b+311+37*j
                text(d,x,y,label,19,False,QUIET)
                text(d,x+355,y,fmt%data[key],21,True,INK,'rt',lat=True)
            rows.append(dict(person=pid,plate=path.name,item=i+1,frame=frame,section=name,layer=layer,
                mode=pl['mode'],reference=shot,crop_xyxy_px=' '.join(map(str,box)),**refs,**data))
            d.line((a,b+481,a+911,b+481),fill=LIGHT,width=1)
    text(d,48,1759,'太線は同じ平面で切り直した形。細い針は第8稿の断面の点と、第9稿で追った位置の法線を投影したもの。',23,True)
    text(d,48,1803,'断面の赤丸は窓内で最も動いた旧断面の点。写真の丸は断面中心の投影。奥や衣服の下にある点も手前に描く。',21,False,QUIET)
    text(d,48,1842,'図の右は前方か外側。辺に垂直な断面の上下は身体の上下とずれる。法線の回転は新旧差で、隣接する面の折れ角とは別の量。',21,False,QUIET)
    image.save(path,compress_level=4)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=PLAN/'focus')
    p.add_argument('--render-root',type=Path)
    args=p.parse_args()
    out=args.root/'plates'
    out.mkdir(exist_ok=True)
    rows=[];links=set()
    for pid in ('M01','F01'):
        page(pid,args.root,out,args.render_root,links,rows)
    table(out/'index.csv',rows)
    json_save(out/'sources.json',dict(panels=len(rows),index_sha256=digest(out/'index.csv'),
              files={str(k.relative_to(DV)):digest(k) for k in sorted(links)},
              plates={k:digest(out/k) for k in sorted({r['plate'] for r in rows})}))
    print('Measured and drawn',len(rows),'windows',sum(r['old_points'] for r in rows),'samples')


if __name__=='__main__':
    main()
