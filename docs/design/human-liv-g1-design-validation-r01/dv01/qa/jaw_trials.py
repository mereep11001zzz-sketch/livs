"""Cut fixed oblique sections ahead of the jaw angle on M01. No alignment by new landmarks."""
from pathlib import Path
import argparse
import numpy as np
from PIL import Image,ImageDraw
from layer_replay import DV,meta,load,data_hash,readj,digest
from cut import plane,Mesh,table,json_save
from checkpoint import text,INK,QUIET,PAPER,ACCENT,HOT
from span_sections import SHIFT,pack,unpack
from arc_probe import sample

COLORS=('#494f57','#c5552e','#007865','#3d539c')
STATIONS=(0,10,20,30,40,60,80,100)


def trials(cache,folder,names):
    m=meta('M01','r07')
    v,t=load(cache,m,1)
    stamp=data_hash(v*.001,'<f4')
    yield 'R07',v,t,dict(metres_f32=stamp,source_sha256=m['source_sha256'])
    for tag in names:
        patch=folder/tag/'points.npz'
        edit=readj(folder/tag/'edit.json')
        rec=edit['keys']['Standing']
        assert edit['base']==m['source_sha256'] and rec['before']==stamp
        assert edit['design']==tag
        with np.load(patch,allow_pickle=False) as data:
            idx,xyz=data['i'],data['xyz']
        assert rec['index_sha256']==data_hash(idx,'<i4')
        assert len(idx)==rec['affected'] and np.all(idx[1:]>idx[:-1])
        w=v.copy()
        w[idx]=np.asarray(xyz*.001,dtype=np.float32).astype(float)*1000
        assert data_hash(w*.001,'<f4')==rec['evaluated']==rec['after']
        yield tag,w,t,dict(metres_f32=rec['after'],index_sha256=rec['index_sha256'],moved=len(idx))


def sections(plan,v,t):
    for side in ['R','L']:
        record=plan['frames']['1']['sections']['jaw_turn.'+side]
        mat=np.array([record[k] for k in ('u','v','n')])
        mesh=Mesh(np.ascontiguousarray(v@mat.T),t)
        for y in STATIONS:
            anchor=np.array(record['center'])+[0,y,0]
            loc=mat@anchor+[0,0,SHIFT]
            edges,off=mesh.lines(plane('jaw','jaw','jaw',loc))
            assert off==0 and edges
            yield f'{side}{y:02d}',edges,dict(center_mm=anchor.tolist(),uvw=mat.tolist(),shift_mm=SHIFT)
        del mesh


def geometry(paths,seq,side,station):
    # Locate the external jaw arc by nearest projected reference. Keep all other
    # loops in the chart. Record bending at 2 and 5 mm along the traced contour.
    poly=min(paths,key=lambda a:np.linalg.norm(a,axis=1).min())
    pp,h=sample(poly,.25,.5)
    mid=np.argmin(np.linalg.norm(pp,axis=1))
    for span in (2.,5.,10.):
        jump=round(span/h)
        a=pp-np.roll(pp,jump,axis=0)
        b=np.roll(pp,-jump,axis=0)-pp
        det=a[:,0]*b[:,1]-a[:,1]*b[:,0]
        angle=np.degrees(np.arctan2(det,np.sum(a*b,axis=1)))
        for i in range(-12,13):
            index=(mid+int(round(i*2.5/h)))%len(pp)
            u,w=pp[index]
            yield dict(stage=seq,side=side,forward_mm=station,point_about_anchor=i,
                       signed_arc_mm=round(round(i*2.5/h)*h,5),window_half_mm=round(jump*h,5),
                       u_mm=round(u,5),v_mm=round(w,5),turn_deg=round(angle[index],4))


def image(archive,tags,dest,start=0):
    im=Image.new('RGB',(2220,1130),PAPER)
    draw=ImageDraw.Draw(im)
    draw.rectangle((0,0,2220,10),fill=ACCENT)
    text(draw,50,36,'M01    /    H05   +   N01        顎角から前へ追う 45° の縦断面',40,True)
    for i,tag in enumerate(tags):
        x=1350+192*i
        draw.line((x,64,x+52,64),COLORS[i],6)
        text(draw,x+64,48,tag,29,True,COLORS[i])
    text(draw,50,104,'第7稿の顎角を通る基準面から距離を取る。図の右が前外側、上が頭頂。各格子 10 mm。',25,False,QUIET)
    for col,fwd in enumerate(STATIONS[start:start+4]):
        x=102+col*526
        text(draw,x+211,182,f'前方  +{fwd} mm' if fwd else '顎角の基点',27,True,INK,'mm')
        for row,side in enumerate(('R','L')):
            y=208+row*405
            if col==0:text(draw,46,y+176,side,34,True,ACCENT,'mm')
            w,h=500,370
            scale=5.
            chart=Image.new('RGB',(2*w,2*h),'#f7f8f6')
            g=ImageDraw.Draw(chart)
            for i in range(0,w+1,50):
                g.line((i*2,0,i*2,2*h),'#b5c0bf' if i==350 else '#dce1dc',3 if i==350 else 2)
            for i in range(0,h+1,50):
                g.line((0,i*2,2*w,i*2),'#b5c0bf' if i==100 else '#dce1dc',3 if i==100 else 2)
            for layer,tag in enumerate(tags):
                for q in unpack(archive,f'{tag}_{side}{fwd:02d}'):
                    path=np.vstack([q,q[:1]])*[2*scale,-2*scale]+[700,200]
                    g.line([tuple(z) for z in path],COLORS[layer],max(4,10-2*layer),joint='curve')
            g.ellipse((693,193,707,207),fill='#8f7632')
            im.paste(chart.resize((w,h),Image.Resampling.LANCZOS),(x,y))
    text(draw,50,1040,'点は切断面の基点。左右を本人基準で表し、比較のため左側も外向きを図の右にそろえた。',24,True)
    text(draw,50,1080,'各面の全交線を同じ倍率で窓内に表示。別の周が隣接する場合がある。顎裏の奥行きは補完であり、原画からは決められない。',22,False,QUIET)
    im.save(dest/('anterior.png' if start else 'jaw.png'))


def run(cache,folder,dest,names):
    dest.mkdir(parents=True,exist_ok=True)
    src=DV/'qa/surface/M01-plan.json'
    plan=readj(src)
    data={};angles=[];poses={};sects={}
    for tag,v,t,info in trials(cache,folder,names):
        poses[tag]=info
        for code,edges,record in sections(plan,v,t):
            assert sects.setdefault(code,record)==record
            data[tag+'_'+code]=pack(edges)
            angles.extend(geometry(edges,tag,code[0],int(code[1:])))
        print(tag,info,flush=True)
    np.savez_compressed(dest/'jaw.npz',**data)
    table(dest/'turning.csv',angles)
    image(data,list(poses),dest)
    image(data,list(poses),dest,4)
    json_save(dest/'jaw.json',dict(poses=poses,sections=sects,plan_sha256=digest(src),
        files={name:digest(dest/name) for name in ['jaw.npz','turning.csv','jaw.png','anterior.png']},
        measurement='Each curve sampled every <=0.25 mm by arc. Closest sample to the fixed origin of any loop as reference. Positive arc follows loop winding. Deflection between chords before/after the sample, in degrees.',
        caution='References may slide across editions. No signed correspondence across samples or approval from angles. Compare raw curves.'))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    p.add_argument('folder',type=Path)
    p.add_argument('dest',type=Path)
    p.add_argument('names',nargs='+')
    a=p.parse_args()
    run(a.cache,a.folder,a.dest,a.names)
