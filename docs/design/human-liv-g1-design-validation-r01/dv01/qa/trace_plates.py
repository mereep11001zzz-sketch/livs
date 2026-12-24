"""Paired orthographic sections, with original mesh locations and transported surface normals.

A 3-D movement may leave a 2-D cut. Draw only true re-cuts for the continuous
curves. Report the off-plane component separately. Dimensions in millimetres.
"""
import argparse,csv
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw
from span_sections import DV,PLAN,readj,digest,unpack
from cut import table,json_save
from checkpoint import font,text,ACCENT,HOT,PAPER,INK,LIGHT,QUIET,place
from optic import project

BEFORE='#c78450'
AFTER='#006f69'
EYE='#6278b3'
CLOTH='#865695'
GRID='#e7eae6'
SHEET='#fffefb'
TITLES={'face':'眼窩と頬の奥行き','mouth':'鼻翼から顎・耳・首へ','arm':'肩から手首へ',
        'leg':'骨盤から足裏へ','core':'頭頂・顔の中央・顎の下','pose':'腕を開いた時の接続'}

# Name, caption, shift around section origin, world width, principal reference.
# A frame corresponds to the actual plane filed in *-plan.json. Cropping
# changes the displayed area only. Never resize only one of the two profiles.
PAGES={
'face':[
 ('brow_inner','H01/02  眉頭と鼻根',-3,1,62,'head_front'),
 ('inner_canthus','H02  目頭',7,2,54,'head_front'),
 ('pupil_sag','H02  眼球と上下の瞼',-11,6,61,'head_front'),
 ('outer_canthus','H02  目尻',-5,0,59,'head_front'),
 ('lower_lid','H02/03  下瞼と頬',-6,-8,61,'head_front'),
 ('malar','H03  頬骨から口元',-7,-17,82,'head_front')],
'mouth':[
 ('alar_sag','H04  鼻翼まわり',-8,-6,59,'head_front'),
 ('nose_wing','H03/04  鼻翼から頬',-8,-3,69,'head_front'),
 ('mouth_corner','H05  口角の支持面',-6,0,64,'head_front'),
 ('jaw_turn','H05  下顎角',-4,0,87,'head_front'),
 ('ear_lobe','H06  耳垂から付け根',-9,19,92,'head_front'),
 ('jaw_sag','H05/N01  下顎の下から首',13,-4,136,'head_front')],
'core':[
 ('middle','H01  頭頂と後頭部',-113,92,339,'head_right'),
 ('middle','H01/02  額と鼻根',-4,90,104,'head_right'),
 ('middle','H04  鼻背から人中',-1,34,93,'head_right'),
 ('middle','H05  上下の唇と顎先',-1,-10,69,'head_right'),
 ('middle','H05/N01  顎先から首',-37,-46,141,'head_right'),
 ('middle','H01/N01  後頭部からうなじ',-212,-8,166,'head_right')],
'arm':[
 ('shoulder','U01  肩峰まわり',-8,12,247,'body_front'),
 ('axilla','U01  脇を通る斜面',-7,-38,213,'body_front'),
 ('upper_arm','U02  上腕',-13,4,237,'body_front'),
 ('elbow','U02/03  肘',-3,-6,221,'body_front'),
 ('forearm','U03  前腕',-6,8,209,'body_front'),
 ('wrist','U03/04  手首',0,7,156,'body_front')],
'leg':[
 ('hip','骨盤と下着の縁',-4,0,339,'body_front'),
 ('thigh','大腿上部',-7,16,339,'body_front'),
 ('knee','膝と下腿',-1,0,295,'body_front'),
 ('shin','すね・ふくらはぎ',-4,0,299,'body_front'),
 ('ankle','足首と足背',7,-5,221,'body_front'),
 ('heel_sag','踵から足先',58,-34,333,'body_front')]}
PAGES['pose']=PAGES['arm'][:-1]+[('palm','U04  手首から掌',-4,3,149,'body_front')]
SCALE=2
WIDTH=531
HEIGHT=412


def field(pid,rev,frame,layer,pair):
    return PLAN/'-'.join(pair)/pid/rev/(str(frame)+'-'+layer+'-vertical.npz')


@lru_cache(None)
def arrays(path):
    with np.load(path,allow_pickle=False) as src:
        return {k:src[k] for k in src}


def to_local(pl,uv):
    return np.asarray(pl['center'])+uv[0]*np.asarray(pl['u'])+uv[1]*np.asarray(pl['v'])+.00073*np.asarray(pl['n'])


def plot(pid,frame,name,pl,center,width,links,pair,track,*,focus=None):
    ortho=width/WIDTH
    center=np.asarray(center)
    half=np.array([WIDTH,HEIGHT])/2
    def screen(p):
        return ((p-center)*[1/ortho,-1/ortho]+half)*SCALE
    def pt(p):
        return tuple(np.rint(screen(p)).astype(int))
    def inside(p):
        return (np.abs(p-center)<half*ortho).all(1)
    canvas=Image.new('RGB',(WIDTH*SCALE,HEIGHT*SCALE),SHEET)
    d=ImageDraw.Draw(canvas)
    unit=5 if width<100 else 10 if width<170 else 25
    if focus is not None and width<28:
        unit=.5 if width<=6 else 1 if width<=12 else 2
    for k in range(2):
        j=1-k
        x0,x1=center[k]+np.array([-1.,1.])*half[k]*ortho
        for x in np.arange(np.ceil(x0/unit),np.floor(x1/unit)+1)*unit:
            a,b=center.copy(),center.copy()
            a[k]=b[k]=x
            a[j]-=width
            b[j]+=width
            d.line([pt(a),pt(b)],fill=LIGHT if x==0 else GRID,width=3 if x==0 else 1)

    def line(palette,thickness,chains):
        shown=0
        for path in chains:
            points=np.rint(screen(np.vstack([path,path[0]]))).astype(int)
            if (np.max(points,0)<0).any() or (np.min(points,0)>=np.array(canvas.size)).any():
                continue
            d.line([tuple(u) for u in points],fill=palette,width=thickness,joint='curve')
            shown+=int(inside(path).sum())
        return shown

    def load(rev,layer):
        if focus is not None:
            return {name:focus[rev,layer]}
        path=field(pid,rev,frame,layer,pair)
        links.add(path)
        return arrays(path)

    if focus is None:
        subject='Body'
        tr=track/pid/'transport.npz'
        links.add(tr)
        transfer=arrays(tr)[str(frame)+'_Body_'+name]
    else:
        subject=pl['layer']
        transfer=focus['transport']
    ref=load(pair[0],subject)
    target=load(pair[1],subject)
    uv=ref[name]
    valid=inside(uv)
    assert np.array_equal(np.isnan(uv[:,0]),np.isnan(transfer[:,0]))
    delta=transfer[:,:3]
    old=transfer[:,3:6];new=transfer[:,6:9]
    n_turn=np.degrees(np.arccos(np.sum(old*new,1).clip(-1,1)))
    located=np.flatnonzero(valid)
    # Transported 3-D normals projected to the drawing plane. One sample per
    # screen neighbourhood, chosen deterministically, with no interpolation.
    used=set()
    normals=[]
    for i in located:
        cell=tuple((screen(uv[i])//(36*SCALE)).astype(int))
        if cell in used:
            continue
        used.add(cell)
        normals.append(i)
        for anchor,n,color in ((uv[i],old[i],BEFORE),(uv[i]+delta[i,:2],new[i],AFTER)):
            tip=anchor+19*ortho*n[:2]
            d.line([pt(anchor),pt(tip)],fill=color,width=3)
    seen={}
    extra=(['Eye.R','Eye.L'] if frame==1 else [])+(['Trunks'] if pid=='M01' else ['Briefs','Bra'])
    for layer in (extra if focus is None else pl['neighbors']):
        f=field(pid,pair[1],frame,layer,pair)
        if focus is None and not f.exists():
            continue
        v=load(pair[1],layer)
        if name in v:
            shown=line(EYE if layer.startswith('Eye') else QUIET if layer=='Body' else CLOTH,4,unpack(v,name))
            if shown:seen[layer]=shown
    line(BEFORE,8,unpack(ref,name))
    after_pts=line(AFTER,5,unpack(target,name))
    rec=dict(old_points=len(located),new_points=after_pts,normals=len(normals),
             visible_aux=' '.join(seen),grid_mm=unit,width_mm=width,
             crop_u_mm=center[0],crop_z_mm=center[1])
    if located.size:
        disp=np.linalg.norm(delta[located],axis=1)
        off=abs(delta[located,2])
        peak=located[np.argmax(disp)]
        rec.update(peak_displacement_mm=disp.max(),median_displacement_mm=np.median(disp),
            peak_off_plane_mm=off.max(),peak_normal_angle_deg=n_turn[located].max(),
            p95_normal_angle_deg=np.percentile(n_turn[located],95.),peak_u_mm=uv[peak,0],peak_z_mm=uv[peak,1])
        if disp.max()>1.e-6:
            a,b=pt(uv[peak])
            d.ellipse((a-12,b-12,a+12,b+12),outline=HOT,width=4)
    else:
        rec.update({k:'' for k in ('peak_displacement_mm','median_displacement_mm','peak_off_plane_mm',
            'peak_normal_angle_deg','p95_normal_angle_deg','peak_u_mm','peak_z_mm')})
    d.rectangle((0,0,WIDTH*SCALE-1,HEIGHT*SCALE-1),outline=LIGHT,width=2)
    return canvas.resize((WIDTH,HEIGHT),Image.Resampling.LANCZOS),rec


@lru_cache(None)
def cached_image(path):
    with Image.open(path) as im:
        return im.convert('RGBA')


def index_image(path,cam,pl,point,width,kind):
    # Localise each window on a real Blender image via its actual camera.
    # A projected indicator is not a visibility test of a 3-D point.
    src=cached_image(path)
    n=src.width
    assert n==cam['n'] and cam['projection']=='ORTHO' and src.width==src.height
    u,v=project(cam,point)
    span=(220 if kind=='core' else 172) if kind in ('core','face','mouth') else 535
    r=int(round(.5*n*span/cam['width_mm']))
    cx,cy=[int(np.clip(round(q),r,n-r)) for q in (u,v)]
    box=(cx-r,cy-r,cx+r,cy+r)
    card=Image.new('RGB',(208,208),'#e8ece9')
    patch=src.crop(box).resize(card.size,Image.Resampling.LANCZOS)
    card.paste(patch,(0,0),patch)
    d=ImageDraw.Draw(card)
    def at(x):
        return tuple((project(cam,x)+.5-box[:2])*104/r-.5)
    a,b=at(point)
    if 0<a<208 and 0<b<208:
        w=.5*width*HEIGHT/WIDTH
        p=at(point+[0,0,w]);q=at(point-[0,0,w])
        d.line([p,q],fill='#fffefa',width=4)
        d.line([p,q],fill=HOT,width=2)
        d.ellipse((a-6,b-6,a+6,b+6),outline='#fffefa',width=2,fill=HOT)
    return card


def page(pid,kind,side,frame,source,dest,rows,links,pair,track):
    w,h=1800,1890
    image=Image.new('RGB',(w,h),PAPER)
    d=ImageDraw.Draw(image)
    d.rectangle((0,0,w,11),fill=ACCENT)
    title=side and ('本人の右' if side=='R' else '本人の左') or '中央'
    title+='　／　'+('立位' if frame==1 else 'Aポーズ')
    path=dest/(pid+'-'+kind+('-'+side if side else '')+'.png')
    planfile=PLAN/(pid+'-plan.json')
    cams=DV/pid/pair[1]/'cameras.json'
    plns=readj(planfile)['frames'][str(frame)]['sections']
    camera=readj(cams)
    links.update([planfile,cams])
    old,new=[int(x[1:]) for x in pair]
    text(d,49,38,f'LIVS    /    DV01     +     {pid}      /      R{old:02}   –   R{new:02}',24,True,ACCENT,lat=True)
    text(d,1754,40,'実断面と表面の追跡　　'+title,24,True,QUIET,'rt')
    text(d,47,83,TITLES[kind],46,True)
    for x,color,label in [(867,BEFORE,f'第{old}稿'),(1064,AFTER,f'第{new}稿'),(1266,EYE,f'眼球 {new}'),(1466,CLOTH,f'下着 {new}')]:
        d.line((x,120,x+55,120),fill=color,width=5)
        text(d,x+67,107,label,23,True,color)
    d.line((45,160,w-45,160),fill=LIGHT,width=2)
    for i,(prefix,label,u,v,width,view) in enumerate(PAGES[kind]):
        name=prefix+('.'+side if side else '')
        pl=plns[name]
        shot=str(frame)+'-'+view+'.png'
        loc=(source/pid if source else DV/pid/pair[1])/'renders'/shot
        assert loc.is_file(),loc
        center=to_local(pl,(u,v))
        plotimg,data=plot(pid,frame,name,pl,(float(u),float(v)),width,links,pair,track)
        a,b=46+864*(i%2),197+514*(i//2)
        text(d,a,b,f'{i+1:02}',22,True,ACCENT,lat=True)
        text(d,a+44,b-3,label,27,True)
        oblique=pl['u'][0]!=0
        text(d,a+808,b,('斜 45°   ' if oblique else '矢状   ')+name,19,False,QUIET,'rt')
        image.paste(plotimg,(a,b+44))
        thumb=index_image(loc,camera[view],pl,center,width,kind)
        x=a+570
        image.paste(thumb,(x,b+44))
        text(d,x,b+269,'格子   %g mm'%data['grid_mm'],20,True,QUIET)
        for j,(field,short,fmt) in enumerate([
            ('peak_displacement_mm','移動 最大','%.2f mm'),
            ('peak_off_plane_mm','面外 最大','%.2f mm'),
            ('p95_normal_angle_deg','法線 95%%','%.1f°'),
            ('peak_normal_angle_deg','法線 最大','%.1f°')]):
            top=b+311+j*37
            val=data[field]
            text(d,x,top,short.replace('%%','%'),19,False,QUIET)
            text(d,a+807,top,'—' if val=='' else fmt%val,21,True,INK,'rt',lat=True)
        rows.append(dict(person=pid,plate=path.name,item=i+1,frame=frame,section=name,reference=shot,
                         render_sha256=digest(loc),world_X=center[0],world_Y=center[1],world_Z=center[2],**data))
        d.line((a,b+481,a+815,b+481),fill=LIGHT,width=1)
    text(d,48,1759,f'線は同じ平面での切り直し。短い針は第{old}稿の辺上の点と、第{new}稿で追った位置の表面法線を投影したもの。',23,True)
    text(d,48,1803,'赤丸は窓内の最大移動点。数値は旧断面の点を3Dで追跡。法線は向きの変化で、曲率や良し悪しを表す値ではない。',21,False,QUIET)
    text(d,48,1842,'小図の赤点と線は表示窓の中心・高さを投影。背面や衣服の下では、手前の面に重なる。上は頭側、右は前または外前方。',21,False,QUIET)
    image.save(path,compress_level=4)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('dest',type=Path)
    p.add_argument('--renders',type=Path)
    p.add_argument('--kinds',nargs='+',choices=list(PAGES),default=list(PAGES))
    p.add_argument('--people',nargs='+',default=['M01','F01'])
    p.add_argument('--sides',nargs='+',default=['R','L'])
    p.add_argument('--pair',choices=('r07-r08','r08-r09'),default='r07-r08')
    a=p.parse_args()
    a.dest.mkdir(parents=True,exist_ok=True)
    rows=[];links=set()
    pair=a.pair.split('-')
    track=PLAN/('track' if pair[1]=='r08' else 'track-'+pair[1])
    for pid in a.people:
        meta=track/pid/'verification.json'
        r=readj(meta)
        assert r['person']==pid and r['revisions']==pair
        if pair[1]!='r08':
            links.add(meta)
        for kind in a.kinds:
            for side in ([''] if kind=='core' else a.sides):
                page(pid,kind,side,2 if kind=='pose' else 1,
                     a.renders,a.dest,rows,links,pair,track)
        print(pid,'windows',len(rows),'empty',sum(r['old_points']==0 for r in rows),flush=True)
    table(a.dest/'index.csv',rows)
    json_save(a.dest/'sources.json',dict(files={str(p.relative_to(DV)):digest(p) for p in sorted(links)},
            index_sha256=digest(a.dest/'index.csv'),panels=len(rows),
            figures={p:digest(a.dest/p) for p in sorted({r['plate'] for r in rows})}))


if __name__=='__main__':
    main()
