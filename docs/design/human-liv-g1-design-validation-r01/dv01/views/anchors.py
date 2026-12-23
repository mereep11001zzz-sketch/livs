"""Compare the frozen artwork projection to translations derived independently from two body bands."""
from pathlib import Path
import csv
import argparse
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'shared'))
from optic import DV, SOURCE
from checkpoint import INK, QUIET, PAPER, ACCENT, HOT, BASE, LIGHT, place, text, face_crop, DESIGN
from identity import ORIG, digest, readj, iou, trace_source, trace_render
from cut import table


def loadcsv(file):
    with file.open(encoding='utf8') as f:
        return list(csv.DictReader(f))


def marks(mask):
    return mask ^ ndimage.binary_erosion(mask)


def examine(pid, rev, artwork, bias, bands, zones, controls):
    root = DV / pid / rev / 'comparison'
    truth = np.asarray(Image.open(root/'reference-mask.png'), bool)
    clay = np.asarray(Image.open(root/'projected-mask.png'), bool)
    assert np.array_equal(truth, trace_source(pid))
    camera = readj(root/'silhouette.json')
    assert np.isclose(camera['bands']['reference_outfit']['iou'], iou(
        truth[slice(*camera['bands']['reference_outfit']['y_incl_excl'])],
        clay[slice(*camera['bands']['reference_outfit']['y_incl_excl'])]))
    if artwork:
        assert camera['render_sha256']==digest(artwork)
        assert np.array_equal(clay, trace_render(pid, artwork))
    rows = loadcsv(root/'silhouette-bands.csv')
    # The median endpoints are calculated for each silhouette run in the same source rows.
    for r in rows:
        if int(r['matched_rows']) == 0:
            continue
        r['center'] = (float(r['left_delta_px']) + float(r['right_delta_px'])) * .5
        bands.append(dict(person=pid, revision=rev, zone=r['zone'], side=r['side'],
                          midpoint_residual_px=r['center'], width_residual_px=r['width_delta_px'],
                          matched_rows=r['matched_rows'], eligible_rows=r['attempted']))
    criteria = {
        'frozen':0.,
        'shoulder':-np.mean([r['center'] for r in rows if r['zone']=='shoulder' and 'center' in r]),
        'ankle_pair':-np.mean([r['center'] for r in rows if r['zone']=='ankle' and 'center' in r])}
    # Do not optimize overlap, alter the artwork or adjust single limbs.
    result={}
    for k, raw in criteria.items():
        shift = int(np.round(raw))
        dst = ndimage.shift(clay, [0,shift], order=0, mode='constant', cval=0)
        result[k] = (dst, shift)
        for region, data in camera['bands'].items():
            ys = slice(*data['y_incl_excl'])
            ab = truth[ys]
            val = iou(ab, dst[ys])
            if k == 'frozen':
                assert abs(val-data['iou']) < 1e-7
            bias.append(dict(person=pid,revision=rev,registration=k,translation_estimate_px=round(raw,3),
                             applied_integer_px=shift,zone=region,iou=round(val,7),
                             change_percentage_points=round((val-data['iou'])*100,4)))
    for region in ['shoulder','elbow','waist','wrist','palms','thigh','knee','calf','ankle','foot']:
        rr=[r for r in rows if r['zone']==region and 'center' in r]
        if not rr:
            continue
        centre=np.mean([r['center'] for r in rr])
        zones.append(dict(person=pid,revision=rev,zone=region,sides=len(rr),centre_shift_px=round(centre,3),
                          after_ankle_registration_px=round(centre+result['ankle_pair'][1],3),
                          mean_width_difference_px=round(np.mean([float(r['width_delta_px']) for r in rr]),3)))
    data=loadcsv(root/'face.csv')
    q=[r for r in data if r['status']=='compared']
    for group in ['all','eye','nose','mouth','contour']:
        allq=[r for r in q if group=='all' or r['group']==group]
        for fraction in (0.,.5,1.):
            limits=np.asarray([float(r['source_read_px'])+fraction*float(r['render_read_px']) for r in allq])
            d=np.abs(np.array([[float(r['du']),float(r['dv'])] for r in allq]))
            ok=d.max(axis=1)<=limits
            controls.append(dict(person=pid,revision=rev,group=group,render_uncertainty_fraction=fraction,
                    count=len(allq),within=int(ok.sum()),outside='|'.join(r['feature'] for r,y in zip(allq,ok) if not y)))
    return truth,result


def plate(dest,pid,rev,allm,zones,bias):
    x0,x1,y0=ORIG[pid]
    box=(x0-8,y0-5,x1+8,984)
    w,h=2260,1490
    can=Image.new('RGB',(w,h),PAPER); d=ImageDraw.Draw(can)
    d.rectangle((0,0,w,13),fill=ACCENT)
    text(d,54,43,'LIVS    /    G1      +     DV01    /    '+pid+'    /    '+rev.upper(),25,True,ACCENT,lat=True)
    text(d,54,94,'原画の立位と左右の位置ずれ',48,True)
    text(d,w-54,109,'同じ投影を横だけに移動した場合の比較',27,False,QUIET,'rt')
    d.line((52,170,w-52,170),fill=LIGHT,width=2)
    truth, shifted=allm[rev]
    picture=Image.open(SOURCE).convert('RGB')
    for col,(name,label) in enumerate([('frozen','固定した位置'),('ankle_pair','両足首で横位置を合わせた例')]):
        x=55+col*507
        im=picture.crop(box).convert('RGB')
        zoom=3
        im=im.resize((im.width*zoom,im.height*zoom),Image.Resampling.LANCZOS)
        a,dx=shifted[name]
        def mask(ar):
            return np.asarray(Image.fromarray(ar).crop(box).resize(im.size,Image.Resampling.NEAREST))
        mm=marks(mask(a))
        if name=='frozen':
            initial=marks(mask(allm['r01'][1]['frozen'][0]))
            yy,xx=np.where(ndimage.binary_dilation(initial,iterations=2))
            points=np.zeros(mm.shape,bool)
            ok=((yy+xx//2)//17)%2==0
            points[yy[ok],xx[ok]]=True
            im.paste(HOT, mask=Image.fromarray(points))
        im.paste(ACCENT, mask=Image.fromarray(ndimage.binary_dilation(mm,iterations=2)))
        text(d,x,203,label,29,True)
        place(can,im,x,263,482,1014)
        text(d,x,1303,'横移動 '+str(dx)+' px',24,True,ACCENT)
        if col==0:
            text(d,x+185,1303,'破線は初版',22,True,HOT)
    x=1112
    text(d,x,204,'部位中心の差',29,True)
    text(d,w-66,209,'原画上の px　　＋は画面右',23,False,QUIET,'rt')
    vals=[r for r in zones if r['person']==pid and r['revision']==rev]
    names=['肩','肘','腰','手首','掌','大腿','膝','下腿','足首','足']
    centre=x+565
    step=416/max(12,max(max(abs(q['centre_shift_px']),abs(q['after_ankle_registration_px'])) for q in vals))
    for j in [-10,-5,0,5,10]:
        at=centre+j*step
        d.line((at,297,at,896),fill=LIGHT if j else QUIET,width=2)
        text(d,at,264,str(j),21,False,QUIET,'mt',True)
    for n,r in enumerate(vals):
        y=327+n*57
        text(d,x,y,names[n],25,True,INK,'lm')
        xa=centre+r['centre_shift_px']*step
        xb=centre+r['after_ankle_registration_px']*step
        d.line((xa,y,xb,y),fill='#b9c9c4',width=4)
        d.ellipse((xa-9,y-9,xa+9,y+9),fill=ACCENT)
        d.ellipse((xb-8,y-8,xb+8,y+8),fill=PAPER,outline=HOT,width=4)
        text(d,w-67,y,f"{r['centre_shift_px']:+.2f}",24,True,ACCENT,'rm',True)
    text(d,x,920,'●  固定した位置での差',24,True,ACCENT)
    text(d,x+406,920,'○  足首を合わせた場合の差',24,True,HOT)
    d.line((x,975,w-55,975),fill=LIGHT,width=2)
    text(d,x,1000,'輪郭の重なり',28,True)
    text(d,x+760,1003,'固定',24,True,ACCENT,'rt')
    text(d,w-65,1003,'足首基準',24,True,HOT,'rt')
    for j,(k,title) in enumerate([('reference_outfit','肩から足まで'),('arm_waist_band','腕・腰'),('hands_pelvis','手・骨盤'),('exposed_lower_legs_and_feet','下腿と足を含む下部')]):
        y=1066+j*61
        text(d,x,y,title,25,False)
        for mode,at in [('frozen',x+760),('ankle_pair',w-65)]:
            v=next(r['iou'] for r in bias if r['person']==pid and r['zone']==k and r['registration']==mode and r['revision']==rev)
            text(d,at,y,f"{v*100:.2f}%",26,True,ACCENT if mode=='frozen' else HOT,'rt',True)
    d.line((54,1360,w-54,1360),fill=LIGHT,width=2)
    text(d,54,1387,'緑の線は灰色原本の実投影。原画の衣服・髪と、原本の下着・髪なしの違いを残した。横移動を形状修正に使わない。',24,True)
    text(d,54,1431,'左右がある部位では左右の幅の中点を平均。輪郭の重なりは各帯の共通面積 ÷ 和集合。原画そのものと固定カメラは変更していない。',21,False,QUIET)
    can.save(dest/(pid+'-anchors.jpg'),quality=94,subsampling=0,optimize=True)


def main(out,revs):
    out.mkdir(exist_ok=True,parents=True)
    rows=[[],[],[],[]]
    for p in ('M01','F01'):
        allm={}
        for rev in revs:
            raw=DV/p/rev/'renders/1-art_body.png'
            allm[rev]=examine(p,rev,raw if raw.exists() else None,*rows)
        plate(out,p,revs[-1],allm,rows[2],rows[0])
    for q,name in zip(rows,['registration-tests','endpoint-residuals','centre-shifts','face-reading-widths']):
        table(out/(name+'.csv'),q)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('out',type=Path)
    ap.add_argument('revs',nargs='+')
    a=ap.parse_args()
    main(a.out,a.revs)
