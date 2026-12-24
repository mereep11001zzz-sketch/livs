"""Read the material probe separately from the qualification plates. Run in dv01."""
from pathlib import Path
import argparse
import sys
import numpy as np
from PIL import Image,ImageDraw
from layer_replay import DV,meta,readj,digest
from verify_lighting import check,LAMPS
from cut import table
from checkpoint import face_crop,place,text,INK,PAPER,HOT,ACCENT,QUIET,LIGHT
sys.path.insert(0,str(DV/'views'))
from facial import source

MODES=('original','tonal','warm')
VIEWS=('art_head','head_q35','head_q-35')
LABELS=('原本の灰色','仮の明度のみ','仮の色と明度')
N=704


def check_data(pid,revision):
    root=DV/pid/revision
    folder=root/'finish'
    master=meta(pid,revision)
    packet=readj(folder/'finish.json')
    assert (packet['person'],packet['revision'])==(pid,revision)
    assert (packet['study_sha256'],packet['cameras_sha256'])==(master['blend_sha256'],master['cameras_sha256'])
    assert packet['cameras_sha256']==digest(DV/pid/'r02/cameras.json')
    first=readj(DV/pid/'r01/cameras.json')
    current=readj(root/'cameras.json')
    assert all(first[view]==current[view] for view in VIEWS)
    assert packet['blender']==master['blender'] and packet['n']==N and packet['samples']==24
    assert packet['color_transform']=='AgX' and packet['look']=='AgX - Medium High Contrast'
    assert abs(packet['exposure']+.68)<1e-6 and packet['seed']==421
    assert set(packet['lights'])==set(LAMPS)
    for name,target in LAMPS.items():
        l=packet['lights'][name]
        assert np.allclose(l['position_m']+[l['watts'],l['diameter_m']],target,atol=1e-6,rtol=0)
    assert set(packet['geometry_material_indices_sha256'])=={'Eye.R','Eye.L','Body'}
    assert list(packet['modes'])==list(MODES)
    assert not packet['modes']['original']['materials']
    a,b=[packet['modes'][x]['materials'] for x in MODES[1:]]
    assert a.keys()==b.keys()
    for name,v in a.items():
        if 'color' in v:
            y=np.dot([.2126,.7152,.0722],b[name]['color'][:3])
            assert np.allclose(v['color'],[y,y,y,1],rtol=1e-6,atol=1e-7)
        else:
            assert v['attribute']==b[name]['attribute']=='TemporaryFinish'
            assert v['rgba_sha256']!=b[name]['rgba_sha256']
    seen=set()
    records=[]
    for view in VIEWS:
        prev=None
        for mode in MODES:
            assert set(packet['modes'][mode]['views'])==set(VIEWS)
            rec=packet['modes'][mode]['views'][view]
            file=folder/(mode+'-'+view+'.png')
            assert file.name==rec['file'] and digest(file)==rec['sha256']
            seen.add(file)
            with Image.open(file) as im:
                assert im.mode=='RGBA' and im.format=='PNG' and im.size==(N,N)
                rgba=np.asarray(im,dtype=np.int16)
            a=rgba[...,3]
            assert a.max()==255 and a.min()==0
            alpha=a>=128
            rgb=rgba[:,:,:3]
            chroma=np.ptp(rgb,axis=2)
            assert np.std(rgb[a==255])>3
            row=dict(person=pid,revision=revision,camera=view,mode=mode,
                     sha256=rec['sha256'],opaque_pixels=int((a==255).sum()),
                     mean_opaque_chroma=float(chroma[a==255].mean()),
                     mask_diff_from_original='',alpha_max_delta='',rgb_abs_mean_opaque='',
                     luma_abs_mean_opaque='',compared_to='')
            if prev is None:
                baseline=a
            else:
                shared=(a==255)&(prev[:,:,3]==255)
                check(shared.any(),str(file))
                diff=rgb[shared]-prev[shared,:3]
                row.update(mask_diff_from_original=int(((baseline>=128)!=alpha).sum()),
                           alpha_max_delta=int(np.max(abs(a-baseline))),
                           rgb_abs_mean_opaque=float(np.mean(abs(diff))),
                           luma_abs_mean_opaque=float(np.mean(abs(diff@np.array([.2126,.7152,.0722])))),
                           compared_to=prev_name)
            prev=rgba
            prev_name=mode
            records.append(row)
    assert seen==set(folder.glob('*.png'))
    return folder,records


def plate(folder,pid,rev):
    # All columns in a row have the same crop. No original-art pixels are altered in the project.
    dst=DV/'views'/rev
    dst.mkdir(exist_ok=True,parents=True)
    unit=495
    out=Image.new('RGB',(2104,1808),PAPER)
    d=ImageDraw.Draw(out)
    text(d,46,36,'LIVS   /   DV01     '+rev.upper()+'    '+pid,24,True,ACCENT,lat=True)
    text(d,46,90,'色と明度を切り分けて、顔の面を読む',49,True)
    text(d,2060,105,'補助試験　形の判定は灰色で行う',28,True,HOT,anchor='rt')
    d.line((46,170,2060,170),fill=LIGHT,width=3)
    for i,label in enumerate(('採用原画',)+LABELS):
        text(d,46+507*i,196,label,28,True)
    place(out,source(pid),46,247,unit,482)
    for row,view in enumerate(VIEWS):
        top=247+row*493
        if row>0:
            text(d,46,top+69,'本人の'+('右' if row==1 else '左')+'から 35°',34,True)
            text(d,46,top+146,'原画で見えない奥行きは',25,False,QUIET)
            text(d,46,top+187,'立体からの補完案。',25,False,QUIET)
            if row==1:
                note=['3列とも同じ立体、光源、画角。','中央は仮色の線形輝度から','各点の灰色を作ったもの。']
            else:
                note=['眉・まぶた・唇は原本の区分を使用。','肌の照合や色の採用には使わない。','髪・眉毛の追加やレタッチはなし。']
            for i,line in enumerate(note):
                text(d,46,top+294+i*39,line,23,False,QUIET)
        for index,mode in enumerate(MODES):
            raw=folder/(mode+'-'+view+'.png')
            img=face_crop(raw,pid) if not row else Image.open(raw)
            place(out,img,46+507*(index+1),top,unit,482)
    text(d,46,1744,'Cycles CPU    /    704 × 704    /    24 samples    /    seed 421    /    AgX    /    4 lights',21,False,QUIET,lat=True)
    text(d,2058,1744,'上段は瞳を基準に原画枠に合わせた表示',21,False,QUIET,anchor='rt')
    out.save(dst/(pid+'-finish.jpg'),quality=94,subsampling=0)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('revisions',nargs='+')
    args=parser.parse_args()
    for rev in args.revisions:
        rows=[]
        for pid in ('M01','F01'):
            folder,data=check_data(pid,rev)
            plate(folder,pid,rev)
            rows.extend(data)
        table(DV/'qa'/('finish-'+rev+'.csv'),rows)
        print(rev,len(rows),max(r['mask_diff_from_original'] or 0 for r in rows),
              max(r['alpha_max_delta'] or 0 for r in rows))
