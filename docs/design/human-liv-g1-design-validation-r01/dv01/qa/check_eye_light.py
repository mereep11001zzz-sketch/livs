"""Read back the four eye-light conditions and locate the material at each pixel.
All differences are on 8-bit, display-referred PNGs, not in radiant energy.
"""
import argparse
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import minimum_filter,maximum_filter
from layer_replay import DV,meta,readj,digest
from verify_lighting import LAMPS
from cut import table,json_save
from checkpoint import PAPER,INK,QUIET,HOT,LIGHT,ACCENT,place,text

VIEWS=('art_head','head_q35','head_q-35')
CONDITIONS=('base','matte','swap','both')
SLOTS=('Pupil','Iris','Limbus','Sclera')


def verify(person,base):
    folder=base/person
    doc=readj(folder/'report.json')
    lamp='Fill' if base.name=='fill' else 'Key'
    assert doc['compare']=='specular level by '+lamp.lower()+' light X only'
    study=DV/person/'r09'
    current=meta(person,'r09')
    original=readj(study/'finish/finish.json')
    assert doc['base_sha256']==digest(study/'finish/finish.json')
    assert doc['study_sha256']==current['blend_sha256']==original['study_sha256']
    assert doc['cameras_sha256']==current['cameras_sha256']==original['cameras_sha256']
    assert doc['n']==704 and doc['samples']==24 and doc['seed']==421
    assert doc['geometry_material_indices_sha256']==original['geometry_material_indices_sha256']
    assert all(doc[k]==original[k] for k in ('person','revision','exposure','color_transform','look','lights'))
    assert doc['mask_order']==['Eye.'+s+'/'+q for s in ('R','L') for q in SLOTS]
    assert digest(folder/'pixels.npz')==doc['pixels_sha256']
    rows=[];stats=[];images={};masks={}
    for case in CONDITIONS:
        packet=doc['modes'][case]
        assert set(packet['specular'])==set(SLOTS) and len(packet['lights'])==4
        assert all(value==(.5 if case in ('base','swap') else 0.) for value in packet['specular'].values())
        for name,(x,y,z,p,d) in LAMPS.items():
            item=packet['lights'][name]
            if case in ('swap','both') and name==lamp:
                x=-x
            assert np.allclose(item['position_m'],[x,y,z],atol=1.e-6)
            assert item['watts']==p and item['diameter_m']==d
        for view in VIEWS:
            record=packet['views'][view]
            loc=study/'finish' if case=='base' else base.parent/person if lamp=='Fill' and case=='matte' else folder
            assert (record['source']=='prior')==(case=='matte' and lamp=='Fill')
            path=loc/record['file']
            assert record['sha256']==digest(path)
            if case=='base':
                assert record['sha256']==original['modes']['original']['views'][view]['sha256']
            with Image.open(path) as im:
                assert im.mode=='RGBA' and im.size==(704,704)
                images[case,view]=np.asarray(im.copy())
    with np.load(folder/'pixels.npz',allow_pickle=False) as archive:
        for view in VIEWS:
            a=masks[view]=archive[view]
            checks=doc['masks'][view]
            assert checks['round_trip_max_px']<.03
            assert np.array_equal(np.bincount(a.ravel(),minlength=9)[1:],checks['visible_pixels'])
            y={k:images[k,view][:,:,:3].astype(float)@[.2126,.7152,.0722] for k in CONDITIONS}
            delta=y['base']-y['matte']
            reversed_delta=y['swap']-y['both']
            correction=delta-reversed_delta
            a0=images['base',view][:,:,3].astype(int)
            for k in CONDITIONS:
                ak=images[k,view][:,:,3].astype(int)
                stats.append(dict(person=person,camera=view,case=k,alpha_delta_max=abs(ak-a0).max(),
                    mask_changes_128=((ak>=128)!=(a0>=128)).sum(),ray_return_max_px=checks['round_trip_max_px'],
                    checksum=doc['modes'][k]['views'][view]['sha256']))
            for region in (1,3,5):
                valid=minimum_filter(a,size=region)==maximum_filter(a,size=region)
                for code,label in enumerate(doc['mask_order'],1):
                    band=a==code
                    target=valid&band
                    side=label.split('/')[0][-1]
                    slot=label.split('/')[1]
                    record=dict(person=person,camera=view,side=side,slot=slot,neighborhood=region,
                                visible=int(band.sum()),samples=int(target.sum()))
                    for k,layer in {**y,'spec_orig':delta,'spec_'+('fill' if lamp=='Fill' else 'key'):reversed_delta,'interaction':correction}.items():
                        dat=layer[target]
                        for pr in (5,50,95):
                            record[k+'_p'+str(pr)]=round(float(np.percentile(dat,pr)),4) if dat.size else ''
                    rows.append(record)
                    if region==3 and slot in ('Pupil','Iris'):
                        assert record['samples']>0 and all((images[k,view][:,:,3][target]==255).all() for k in CONDITIONS)
    return rows,stats,images,masks


def draw(pid,base,rows,images,masks):
    lamp='補助光' if base.name=='fill' else '主光'
    can=Image.new('RGB',(1960,1620),PAPER)
    d=ImageDraw.Draw(can)
    text(d,50,40,'LIVS    /    DV01    +    R09      /      '+pid,25,True,ACCENT,lat=True)
    text(d,1910,37,'灰色　／　形状・眼球位置・虹彩区分を固定',24,True,QUIET,'rt')
    text(d,48,85,'斜めから見た瞳の明るさと、'+lamp+'の位置',47,True)
    d.line((50,162,1910,162),fill=LIGHT,width=2)
    for i,k in enumerate(('保存光','保存光　眼の反射 0',lamp+'のみ左右反転',lamp+'反転　眼の反射 0')):
        text(d,279+409*i,198,k,25,True,ACCENT if i%2==0 else QUIET)
    for i,(view,title) in enumerate(zip(VIEWS,['原画角','右前 35°','左前 35°'])):
        a=masks[view]
        # Identical crop across all four conditions on a given camera.
        sy,sx=np.where(a>0)
        x=round((sx.min()+sx.max())/2)
        y=round((sy.min()+sy.max())/2)
        rect=(x-169,y-84,x+169,y+84)
        assert rect[0]>0 and rect[2]<704 and all(0<k<704 for k in rect)
        top=250+361*i
        text(d,49,top+23,title,32,True)
        text(d,49,top+82,'視点は本人側',22,False,QUIET)
        text(d,49,top+246,'右の瞳孔',23,True)
        text(d,49,top+296,'左の瞳孔',23,True)
        for j,k in enumerate(CONDITIONS):
            x=279+409*j
            im=Image.fromarray(images[k,view])
            place(can,im.crop(rect),x,top,395,196)
            for m,side in enumerate(('R','L')):
                record=next(r for r in rows if r['camera']==view and r['slot']=='Pupil'
                            and r['side']==side and r['neighborhood']==3)
                text(d,x,top+244+50*m,'%5.1f'%record[k+'_p50'],29,True,INK,lat=True)
                text(d,x+380,top+251+50*m,'5–95%%   %g – %g'%(round(record[k+'_p5'],1),round(record[k+'_p95'],1)),
                     19,False,QUIET,'rt',lat=True)
        d.line((49,top+342,1910,top+342),fill=LIGHT,width=1)
    text(d,48,1362,'数字は各瞳孔の表示明度の中央値と 5–95% 点。光線の最初の交点で区分し、3×3 画素が同じ瞳孔となる点だけを集計。',25,True)
    text(d,48,1420,'反射 0 は眼球の材質だけで Specular IOR Level を 0 に設定。'+lamp+'の X だけを反転し、残る3灯は動かしていない。',23,False,QUIET)
    text(d,48,1470,'画像は両眼を含む同じ大きさの範囲。明るさによる見え方の検査であり、形の修正、実際の眼の光学、本人らしさの合否には使わない。',23,False,QUIET)
    text(d,48,1554,'Cycles CPU    /    704 × 704   ·   24 samples   ·   seed 421   ·   AgX   ·   -0.68 EV',21,True,ACCENT,lat=True)
    text(d,1910,1552,'同じ中立の編集原本を保持',21,True,HOT,'rt')
    path=base/(pid+'-light.jpg')
    can.save(path,quality=96,subsampling=0)
    return path


def main(base):
    allrows=[];stats=[];figures={}
    for p in ('M01','F01'):
        r,c,images,masks=verify(p,base)
        photo=draw(p,base,r,images,masks)
        figures[photo.name]=digest(photo)
        allrows.extend(r);stats.extend(c)
        for q in r:
            if q['neighborhood']==3 and q['slot']=='Pupil':
                print(p,q['camera'],q['side'],q['samples'],*[round(q[k+'_p50'],1) for k in
                      (*CONDITIONS,'spec_orig','spec_fill' if base.name=='fill' else 'spec_key','interaction')])
    table(base/'measurements.csv',allrows)
    table(base/'frames.csv',stats)
    json_save(base/'checks.json',dict(panels=figures,captures=len(stats),profiles=len(allrows),
        files={str(p.relative_to(base)):digest(p) for p in [base/'frames.csv',base/'measurements.csv',
                base/'F01/report.json',base/'M01/report.json']},
        max_alpha_delta=int(max(r['alpha_delta_max'] for r in stats)),
        max_changed_mask_pixels=int(max(r['mask_changes_128'] for r in stats)),
        max_reproject_px=max(r['ray_return_max_px'] for r in stats)))


def paired(base):
    """Preserve all three neighborhoods. Compare only identical samples."""
    import csv
    def sheets(folder):
        with (folder/'measurements.csv').open() as f:
            return {(p['person'],p['camera'],p['side'],p['slot'],int(p['neighborhood'])):p
                    for p in csv.DictReader(f)}
    def matched(pid):
        with np.load(base/pid/'pixels.npz') as a,np.load(base/'fill'/pid/'pixels.npz') as b:
            assert set(a)==set(b)==set(VIEWS)
            assert all(np.array_equal(a[k],b[k]) for k in VIEWS)
        k,f=[readj(folder/pid/'report.json') for folder in (base,base/'fill')]
        for mode in ('base','matte'):
            for view in VIEWS:
                assert k['modes'][mode]['views'][view]['sha256']==f['modes'][mode]['views'][view]['sha256']
    for p in ('M01','F01'):
        matched(p)
    key,fill=sheets(base),sheets(base/'fill')
    assert key.keys()==fill.keys() and len(key)==144
    results=[]
    for idx,d in key.items():
        pid,view,side,slot,n=idx
        if slot not in ('Pupil','Iris'):
            continue
        f=fill[idx]
        assert all(d[k]==f[k] for k in d if k.startswith(('base_','matte_','spec_orig_')) or k in ('visible','samples'))
        results.append(dict(person=pid,camera=view,side=side,slot=slot,n=n,visible=d['visible'],samples=d['samples'],
                            saved_paired=d['spec_orig_p50'],key_x_paired=d['spec_key_p50'],fill_x_paired=f['spec_fill_p50'],
                            saved_minus_key=d['interaction_p50'],saved_minus_fill=f['interaction_p50']))
    table(base/'summary.csv',results)


if __name__=='__main__':
    command=argparse.ArgumentParser(description=__doc__)
    command.add_argument('--root',type=Path,default=DV/'qa/eye-light')
    command.add_argument('--compare',action='store_true',help='join Key and Fill runs, report same-pixel medians')
    args=command.parse_args()
    if args.compare:
        paired(args.root)
    else:
        main(args.root)
